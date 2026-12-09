import base64
import json
import logging
import os
import urllib.error
import urllib.request
from datetime import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

logger=logging.getLogger(__name__)


class DarajaError(ValueError):
    def __init__(self, message, uncertain=False):
        super().__init__(message)
        self.uncertain=uncertain


def _request(url, method='GET', payload=None, token=None, basic=None):
    body=None if payload is None else json.dumps(payload).encode()
    headers={'Accept':'application/json'}
    if body is not None: headers['Content-Type']='application/json'
    if token: headers['Authorization']=f'Bearer {token}'
    if basic: headers['Authorization']=f'Basic {basic}'
    req=urllib.request.Request(url,data=body,headers=headers,method=method)
    try:
        with urllib.request.urlopen(req,timeout=20) as response: return json.loads(response.read())
    except urllib.error.HTTPError as error:
        try:
            response_data=json.loads(error.read())
            detail=(response_data.get('errorMessage') or response_data.get('ResponseDescription') or response_data.get('fault',{}).get('faultstring'))
        except (ValueError,AttributeError,TypeError):
            response_data={};detail=''
        logger.warning('Daraja API returned HTTP %s: %s',error.code,detail or 'no provider detail')
        raise DarajaError(detail or f'M-Pesa rejected the request (HTTP {error.code}). Check that the Daraja credentials, shortcode, passkey, and environment belong to the same app.') from error
    except (urllib.error.URLError,TimeoutError,ValueError) as error:
        # A timeout on the STK request can happen after Safaricom accepted it.
        # Keep that payment pending so a second prompt cannot double-charge.
        raise DarajaError('M-Pesa did not return a response. Check the phone and payment status before trying again.',uncertain=method=='POST') from error


def _credential(restaurant, name):
    tenant_key=f'DARAJA_{restaurant.slug.upper().replace("-","_")}_{name}'
    shared=os.getenv(f'DARAJA_{name}')
    if shared and shared.strip():
        return shared.strip()
    return (os.getenv(tenant_key) or '').strip()


def _environment(restaurant):
    configured=os.getenv('DARAJA_ENVIRONMENT') or os.getenv(f"DARAJA_{restaurant.slug.upper().replace('-','_')}_ENVIRONMENT")
    if configured:
        return configured.strip().lower()
    return restaurant.daraja_environment


def start_stk_push(restaurant, phone, amount, reference, callback_url):
    callback=urlparse(callback_url)
    if callback.scheme!='https' or not callback.netloc:
        raise DarajaError('Set SITE_BASE_URL to the public HTTPS address where Safaricom can reach the payment callback.')
    names=('CONSUMER_KEY','CONSUMER_SECRET','SHORTCODE','PASSKEY')
    values={name:_credential(restaurant,name) for name in names}
    missing=[name for name,value in values.items() if not value]
    if missing: raise ValueError(f'Daraja is not configured for {restaurant.name}. Missing: {", ".join(missing)}.')
    environment=_environment(restaurant)
    if environment not in {'sandbox','production'}:
        raise DarajaError('DARAJA_ENVIRONMENT must be either sandbox or production.')
    sandbox=environment=='sandbox'
    host='https://sandbox.safaricom.co.ke' if sandbox else 'https://api.safaricom.co.ke'
    auth=base64.b64encode(f"{values['CONSUMER_KEY']}:{values['CONSUMER_SECRET']}".encode()).decode()
    token_response=_request(f'{host}/oauth/v1/generate?grant_type=client_credentials',basic=auth)
    access_token=token_response.get('access_token')
    if not access_token: raise DarajaError('Daraja did not return an access token.')
    shortcode=values['SHORTCODE'];timestamp=datetime.now(ZoneInfo('Africa/Nairobi')).strftime('%Y%m%d%H%M%S')
    password=base64.b64encode(f"{shortcode}{values['PASSKEY']}{timestamp}".encode()).decode()
    transaction_type=(os.getenv('DARAJA_TRANSACTION_TYPE') or '').strip() or restaurant.daraja_transaction_type
    if transaction_type not in {'CustomerPayBillOnline','CustomerBuyGoodsOnline'}:
        raise DarajaError('DARAJA_TRANSACTION_TYPE must be CustomerPayBillOnline or CustomerBuyGoodsOnline.')
    result=_request(f'{host}/mpesa/stkpush/v1/processrequest',method='POST',token=access_token,payload={
        'BusinessShortCode':shortcode,'Password':password,'Timestamp':timestamp,'TransactionType':transaction_type,
        'Amount':int(amount),'PartyA':phone,'PartyB':shortcode,'PhoneNumber':phone,'CallBackURL':callback_url,
        'AccountReference':reference[:12],'TransactionDesc':f'TableTap bill {reference}'[:20],
    })
    if str(result.get('ResponseCode'))!='0' or not result.get('CheckoutRequestID'):
        detail=result.get('ResponseDescription') or result.get('errorMessage') or 'Daraja rejected the payment request.'
        logger.warning('Daraja STK push was not accepted: response code %s; %s',result.get('ResponseCode','unknown'),detail)
        raise DarajaError(detail)
    logger.info('Daraja accepted STK push for payment reference %s; checkout request ID present.',reference)
    return result
