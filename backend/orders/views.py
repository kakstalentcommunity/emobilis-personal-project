from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from django.http import JsonResponse
from django.conf import settings
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.views.decorators.csrf import csrf_exempt
from decimal import Decimal, InvalidOperation
import logging
import re
from django.utils import timezone
from django.core import signing
from django.urls import reverse
from django.http import HttpResponseForbidden
from accounts.decorators import role_required
from accounts.tenancy import scoped
from core.json import json_body, json_error, json_ok
from tables.models import DiningTable, TableSession
from .models import Order
from .services import session_total, estimated_wait, change_status, close_session, place_order
from .models import Payment, CustomerFeedback
from accounts.models import Restaurant
from accounts.models import Customer
from .daraja import DarajaError, start_stk_push
from uuid import UUID

logger=logging.getLogger(__name__)

def _item_dict(item): return {'id':item.menu_item_id,'name':item.menu_item.name,'quantity':item.quantity,'price':str(item.unit_price),'note':item.item_note,'total':str(item.unit_price*item.quantity)}
def _order_dict(order): return {'id':order.id,'status':order.status,'note':order.note,'created_at':order.created_at.isoformat(),'minutes_waiting':max(0,int((timezone.now()-order.created_at).total_seconds()/60)),'items':[_item_dict(row) for row in order.items.select_related('menu_item')]}

@ensure_csrf_cookie
def diner(request,qr_code):
    table=get_object_or_404(DiningTable,qr_code=qr_code)
    with transaction.atomic():
        table=DiningTable.objects.select_for_update().get(pk=table.pk)
        session=TableSession.objects.filter(table=table,status__in=['open','awaiting_payment']).order_by('-opened_at','-pk').first()
        if session is None:session=TableSession.objects.create(table=table,guests=1)
    menu_models=__import__('menu.models',fromlist=['MenuItem','Category']);category_query=menu_models.Category.objects.filter(restaurant=table.restaurant)
    if table.restaurant.service_sections:category_query=category_query.filter(service_type__in=table.restaurant.service_sections)
    items=[{'id':item.id,'name':item.name,'description':item.description,'allergens':item.allergen_info,'dietary':item.dietary_info,'price':str(item.price),'image_url':item.image.url if item.image else item.image_url,'available':item.is_available and (item.stock_quantity is None or item.stock_quantity>0),'prep_minutes':item.prep_minutes,'category':item.category.name,'category_id':item.category_id,'service_type':item.category.service_type} for item in menu_models.MenuItem.objects.filter(category__in=category_query).select_related('category').order_by('category__sort_order','name')]
    return render(request,'orders/diner.html',{'table':table,'session':session,'menu_json':items,'diner_restaurant':table.restaurant})

@require_GET
def table_orders(request,qr_code):
    table=get_object_or_404(DiningTable,qr_code=qr_code)
    session=TableSession.objects.filter(table=table,status__in=['open','awaiting_payment']).order_by('-opened_at').first()
    if session is None: session=TableSession.objects.filter(table=table,status='closed').order_by('-opened_at').first()
    if not session:return json_ok({'orders':[],'total':'0.00','wait_minutes':0,'session_status':'closed'})
    orders=list(session.orders.exclude(status='cancelled').order_by('created_at'))
    payment=session.payments.order_by('-created_at').first()
    served=bool(orders) and all(order.status=='served' for order in orders)
    receipt_url=''
    if session.status=='closed' and payment and payment.status=='paid' and (served or all(order.source=='till' for order in orders)):
        token=signing.dumps({'session_id':session.pk,'table':table.qr_code},salt='tabletap.receipt')
        receipt_url=reverse('orders:receipt',kwargs={'qr_code':table.qr_code,'token':token})
    return json_ok({'orders':[_order_dict(order) for order in orders],'total':str(session_total(session)),'wait_minutes':estimated_wait(session),'session_status':session.status,'payment_status':payment.status if payment else '', 'payment_message':payment.result_description if payment and payment.status in {'pending','failed'} else '', 'loyalty_points':session.customer.loyalty_points if session.customer_id else 0,'receipt_url':receipt_url})

@require_GET
def receipt(request,qr_code,token):
    try: payload=signing.loads(token,salt='tabletap.receipt')
    except signing.BadSignature: return HttpResponseForbidden('This receipt link is invalid.')
    if payload.get('table')!=qr_code:return HttpResponseForbidden('This receipt link is invalid.')
    table=get_object_or_404(DiningTable,qr_code=qr_code)
    session=get_object_or_404(TableSession,pk=payload.get('session_id'),table=table,status='closed')
    payment=session.payments.filter(status='paid').order_by('-created_at').first()
    orders=list(session.orders.exclude(status='cancelled').prefetch_related('items__menu_item').order_by('created_at'))
    if not payment or not orders or (any(order.status!='served' for order in orders) and not all(order.source=='till' for order in orders)):return HttpResponseForbidden('The receipt is available after payment and service are complete.')
    return render(request,'orders/receipt.html',{'restaurant':table.restaurant,'diner_restaurant':table.restaurant,'table':table,'session':session,'service_mode':session.service_mode,'payment':payment,'orders':orders,'total':session_total(session),'receipt_number':payment.mpesa_receipt or f'TT-{payment.pk:08d}'})

@require_POST
def create_order(request,qr_code):
    table=get_object_or_404(DiningTable,qr_code=qr_code,is_active=True)
    try:
        data=json_body(request);phone=re.sub(r'[^0-9]','',str(data.get('phone','')))
        if phone.startswith('0'):phone='254'+phone[1:]
        with transaction.atomic():
            session=TableSession.objects.select_for_update().filter(table=table,status__in=['open','awaiting_payment']).order_by('-opened_at','-pk').first()
            if session is None or session.status!='open':raise ValueError('This table is waiting for payment. Finish that bill before starting another order.')
            if phone:
                if not re.fullmatch(r'254[17][0-9]{8}',phone):raise ValueError('Enter a valid Kenyan phone number or leave it blank.')
                customer,_=Customer.objects.get_or_create(restaurant=table.restaurant,phone=phone,defaults={'name':str(data.get('customer_name',''))[:100]})
                if data.get('customer_name') and not customer.name:customer.name=str(data['customer_name'])[:100];customer.save(update_fields=['name'])
                session.customer=customer;session.save(update_fields=['customer'])
            order=place_order(session,data.get('items'),data.get('note',''))
    except ValueError as error:return json_error(error)
    return json_ok({'order':_order_dict(order),'wait_minutes':estimated_wait(session)},201)

@require_POST
def submit_feedback(request,qr_code):
    table=get_object_or_404(DiningTable,qr_code=qr_code,is_active=True)
    session=TableSession.objects.filter(table=table).order_by('-opened_at').first()
    if not session:return json_error(ValueError('Place an order before sending feedback.'))
    try:
        data=json_body(request);kind=str(data.get('feedback_type','comment'));message=str(data.get('message','')).strip()
        if kind not in {'comment','complaint','praise'}:raise ValueError('Choose a valid feedback type.')
        if not message or len(message)>1200:raise ValueError('Feedback must be between 1 and 1200 characters.')
        feedback=CustomerFeedback.objects.create(session=session,feedback_type=kind,customer_name=str(data.get('customer_name','')).strip()[:100],employee_name=str(data.get('employee_name','')).strip()[:100],message=message)
    except ValueError as error:return json_error(error)
    return json_ok({'id':feedback.pk,'message':'Thank you. Your feedback was sent to the restaurant owner.'},201)

@require_http_methods(['GET','POST'])
@role_required('owner')
def owner_feedback(request):
    if request.method=='POST':
        feedback=get_object_or_404(scoped(CustomerFeedback.objects.select_related('session__table'),request.user,'session__table__restaurant'),pk=request.POST.get('feedback_id'))
        feedback.resolved_at=timezone.now() if not feedback.resolved_at else None
        feedback.save(update_fields=['resolved_at'])
    feedback_items=scoped(CustomerFeedback.objects.select_related('session__table'),request.user,'session__table__restaurant')
    return render(request,'orders/owner_feedback.html',{'feedback_items':feedback_items})

@require_POST
def request_bill(request,qr_code):
    table=get_object_or_404(DiningTable,qr_code=qr_code,is_active=True)
    with transaction.atomic():
        table=DiningTable.objects.select_for_update().get(pk=table.pk)
        session=TableSession.objects.select_for_update().filter(table=table,status__in=['open','awaiting_payment']).order_by('-opened_at','-pk').first()
        if session is None:return json_error('There is no open bill for this table.',409)
        if session.status=='open':session.status='awaiting_payment';session.save(update_fields=['status'])
    return json_ok({'session_status':session.status,'total':str(session_total(session))})

@require_POST
def start_mpesa_payment(request,qr_code):
    table=get_object_or_404(DiningTable,qr_code=qr_code)
    if not table.is_active:
        profile=getattr(request.user,'staffprofile',None) if request.user.is_authenticated else None
        if not profile or profile.role not in {'owner','waiter'} or profile.restaurant_id!=table.restaurant_id:
            return HttpResponseForbidden('This payment link is for restaurant staff only.')
    payment=None
    try:
        data=json_body(request);phone=re.sub(r'[^0-9]','',str(data.get('phone','')))
        if phone.startswith('0'): phone='254'+phone[1:]
        if phone.startswith('+'): phone=phone[1:]
        if not re.fullmatch(r'254[17][0-9]{8}',phone): raise ValueError('Enter a valid Kenyan M-Pesa number, such as 0712345678.')
        with transaction.atomic():
            table=DiningTable.objects.select_for_update().get(pk=table.pk)
            session=TableSession.objects.select_for_update().filter(table=table,status__in=['open','awaiting_payment']).order_by('-opened_at','-pk').first()
            if session is None or session.status!='awaiting_payment':raise ValueError('Request the bill before starting an M-Pesa payment.')
            if session.payments.filter(status__in=['pending','paid']).exists():raise ValueError('A payment is already pending or this bill has been paid.')
            bill_total=Decimal(str(session_total(session)))
            if bill_total!=bill_total.to_integral_value():raise ValueError('M-Pesa STK payments require a whole-shilling bill. Ask staff for help.')
            amount=bill_total
            if amount<=0: raise ValueError('There is no bill to pay yet.')
            payment=Payment.objects.create(session=session,method='mpesa',amount=amount,status='pending',phone_number=phone)
        callback=f"{settings.SITE_BASE_URL.rstrip('/')}/api/payments/daraja/callback/{table.restaurant.slug}/"
        result=start_stk_push(table.restaurant,phone,amount,str(payment.pk),callback)
        payment.checkout_request_id=result['CheckoutRequestID'];payment.save(update_fields=['checkout_request_id'])
        return json_ok({'payment_status':'pending','message':'M-Pesa accepted the request. Check the SIM/phone number entered above for an STK prompt and wait a few seconds. Do not submit again while the payment is pending.'},202)
    except (ValueError,InvalidOperation) as error:
        logger.warning('M-Pesa checkout failed for table %s: %s',qr_code,error)
        if payment and not (isinstance(error,DarajaError) and error.uncertain):
            payment.status='failed';payment.result_description=str(error)[:240];payment.save(update_fields=['status','result_description'])
        if isinstance(error,DarajaError) and error.uncertain:
            return json_ok({'payment_status':'pending','message':'The request timed out before M-Pesa confirmed it. Check your phone and wait for the payment status to update before trying again.'},202)
        return json_error(error)

@csrf_exempt
@require_POST
@transaction.atomic
def daraja_callback(request,slug):
    """Daraja posts asynchronous STK results here; payment IDs are matched to CheckoutRequestID."""
    restaurant=get_object_or_404(Restaurant,slug=slug)
    try:
        payload=json_body(request)['Body']['stkCallback']
        payment=Payment.objects.select_for_update().select_related('session__table','session__customer').get(checkout_request_id=payload['CheckoutRequestID'],session__table__restaurant=restaurant)
        if payment.status!='pending': return JsonResponse({'ResultCode':0,'ResultDesc':'Callback already processed'})
        result_code=int(payload.get('ResultCode',-1));payment.result_description=str(payload.get('ResultDesc',''))[:240]
        if result_code==0:
            metadata={row['Name']:row.get('Value') for row in payload.get('CallbackMetadata',{}).get('Item',[])}
            try: callback_amount=Decimal(str(metadata.get('Amount'))).quantize(Decimal('1'))
            except (InvalidOperation,TypeError): callback_amount=Decimal('-1')
            receipt=str(metadata.get('MpesaReceiptNumber',''))
            callback_phone=re.sub(r'[^0-9]','',str(metadata.get('PhoneNumber','')))
            if callback_amount!=payment.amount or not receipt or (callback_phone and callback_phone!=payment.phone_number):
                payment.status='failed';payment.result_description='M-Pesa callback amount, phone, or receipt did not match the payment.'
            else:
                payment.status='paid';payment.mpesa_receipt=receipt[:24]
                session=payment.session;session.status='closed';session.closed_at=timezone.now();session.save(update_fields=['status','closed_at'])
                if session.customer_id and not payment.loyalty_awarded:
                    session.customer.loyalty_points+=int(payment.amount//100);session.customer.save(update_fields=['loyalty_points'])
                    payment.loyalty_awarded=True
        else: payment.status='failed'
        payment.save(update_fields=['status','mpesa_receipt','result_description','loyalty_awarded'])
        return JsonResponse({'ResultCode':0,'ResultDesc':'Accepted'})
    except (KeyError,TypeError,ValueError,Payment.DoesNotExist):
        return JsonResponse({'ResultCode':1,'ResultDesc':'Invalid callback'})

@role_required('kitchen','owner')
def kitchen_page(request):return render(request,'orders/kitchen.html')
@role_required('waiter','owner')
def waiter_page(request):return render(request,'orders/waiter.html')

@role_required('waiter','owner')
def till_page(request):return render(request,'orders/till.html')

@require_GET
@role_required('waiter','owner',api=True)
def till_catalog(request):
    restaurant=request.user.staffprofile.restaurant
    categories=restaurant.categories.filter(items__is_available=True).distinct().order_by('sort_order','name')
    items=__import__('menu.models',fromlist=['MenuItem']).MenuItem.objects.filter(category__in=categories,is_available=True).select_related('category').order_by('category__sort_order','name')
    menu=[{'id':item.pk,'name':item.name,'price':str(item.price),'category':item.category.name,'available':item.stock_quantity is None or item.stock_quantity>0,'stock_quantity':item.stock_quantity} for item in items]
    tables=[{'id':table.id,'number':table.number,'label':f'Table {table.number}'} for table in restaurant.tables.filter(is_active=True).order_by('number')]
    return json_ok({'restaurant':restaurant.slug,'name':restaurant.name,'menu':menu,'tables':tables})

@require_GET
@role_required('waiter','owner',api=True)
def till_session_status(request,pk):
    session=get_object_or_404(scoped(TableSession.objects.select_related('table'),request.user,'table__restaurant'),pk=pk)
    payment=session.payments.order_by('-created_at').first()
    receipt_url=''
    orders=list(session.orders.exclude(status='cancelled'))
    if payment and payment.status=='paid' and orders and all(order.source=='till' for order in orders):
        token=signing.dumps({'session_id':session.pk,'table':session.table.qr_code},salt='tabletap.receipt')
        receipt_url=reverse('orders:receipt',kwargs={'qr_code':session.table.qr_code,'token':token})
    return json_ok({'session_id':session.pk,'session_status':session.status,'payment_status':payment.status if payment else '', 'payment_message':payment.result_description if payment else '', 'receipt_url':receipt_url})

@require_POST
@role_required('waiter','owner',api=True)
def create_till_order(request):
    restaurant=request.user.staffprofile.restaurant
    try:
        data=json_body(request)
        try:client_order_id=UUID(str(data.get('client_order_id','')))
        except (ValueError,TypeError,AttributeError):raise ValueError('A valid order ID is required for safe till sync.')
        existing=Order.objects.filter(client_order_id=client_order_id,session__table__restaurant=restaurant).first()
        if existing:
            session=existing.session
            payment=session.payments.order_by('-created_at').first()
            receipt_url=''
            if payment and payment.status=='paid':
                token=signing.dumps({'session_id':session.pk,'table':session.table.qr_code},salt='tabletap.receipt')
                receipt_url=reverse('orders:receipt',kwargs={'qr_code':session.table.qr_code,'token':token})
            return json_ok({'order':_order_dict(existing),'session_id':session.pk,'session_status':session.status,'total':str(session_total(session)),'duplicate':True,'qr_code':session.table.qr_code,'payment_method':data.get('payment_method','cash'),'payment_status':payment.status if payment else '', 'receipt_url':receipt_url})
        mode=data.get('service_mode','dine_in')
        if mode not in {'dine_in','takeaway'}:raise ValueError('Choose dine in or takeaway.')
        with transaction.atomic():
            if mode=='takeaway':
                table=restaurant.tables.filter(number=0,is_active=False).first()
                if table is None:
                    try:table=DiningTable.objects.create(restaurant=restaurant,number=0,is_active=False)
                    except IntegrityError:
                        table=DiningTable.objects.get(restaurant=restaurant,number=0)
            else:
                try:table=DiningTable.objects.get(pk=int(data.get('table_id')),restaurant=restaurant,is_active=True)
                except (DiningTable.DoesNotExist,ValueError,TypeError):raise ValueError('Choose an active table for this dine-in order.')
            table=DiningTable.objects.select_for_update().get(pk=table.pk)
            existing=Order.objects.filter(client_order_id=client_order_id,session__table__restaurant=restaurant).first()
            if existing:
                session=existing.session
                payment=session.payments.order_by('-created_at').first()
                receipt_url=''
                if payment and payment.status=='paid':
                    token=signing.dumps({'session_id':session.pk,'table':session.table.qr_code},salt='tabletap.receipt')
                    receipt_url=reverse('orders:receipt',kwargs={'qr_code':session.table.qr_code,'token':token})
                return json_ok({'order':_order_dict(existing),'session_id':session.pk,'session_status':session.status,'total':str(session_total(session)),'duplicate':True,'qr_code':session.table.qr_code,'payment_method':data.get('payment_method','cash'),'payment_status':payment.status if payment else '', 'receipt_url':receipt_url})
            session=TableSession.objects.select_for_update().filter(table=table,status='open').order_by('-opened_at','-pk').first()
            if session is None:session=TableSession.objects.create(table=table,service_mode=mode)
            if session.service_mode!=mode:raise ValueError('This table already has an open order in a different service mode.')
            if session.orders.exclude(source='till').exists():raise ValueError('This table already has a QR order open. Close that bill before starting a separate till sale.')
            order=place_order(session,data.get('items'),data.get('note',''))
            order.source='till';order.client_order_id=client_order_id;order.save(update_fields=['source','client_order_id'])
            method=data.get('payment_method','cash')
            if method=='cash':
                payment=close_session(session,'cash')
                receipt_token=signing.dumps({'session_id':session.pk,'table':table.qr_code},salt='tabletap.receipt')
                receipt_url=reverse('orders:receipt',kwargs={'qr_code':table.qr_code,'token':receipt_token})
            elif method=='mpesa':
                session.status='awaiting_payment';session.save(update_fields=['status'])
                receipt_url=''
            else:raise ValueError('Choose cash or M-Pesa as the payment method.')
        return json_ok({'order':_order_dict(order),'session_id':session.pk,'session_status':session.status,'total':str(session_total(session)),'payment_method':method,'payment_status':'paid' if method=='cash' else '', 'receipt_url':receipt_url,'qr_code':table.qr_code},201)
    except ValueError as error:return json_error(error)

@require_GET
@role_required('kitchen','owner',api=True)
def kitchen_orders(request):
    orders=scoped(Order.objects.filter(status__in=['received','preparing','ready']),request.user,'session__table__restaurant').select_related('session__table').prefetch_related('items__menu_item').order_by('created_at')
    return json_ok({'orders':[dict(_order_dict(o),table_number=o.session.table.number,table_label='Takeaway' if o.session.service_mode=='takeaway' else f'Table {o.session.table.number}') for o in orders]})

@require_POST
@role_required('waiter','owner',api=True)
def update_status(request,pk):
    order=get_object_or_404(scoped(Order.objects.select_related('session__table'),request.user,'session__table__restaurant'),pk=pk)
    try:
        target=json_body(request).get('status')
        role=getattr(getattr(request.user,'staffprofile',None),'role','owner' if request.user.is_superuser else '')
        allowed={'preparing','ready','served','cancelled'} if role in {'waiter','owner'} else set()
        if target not in allowed:raise ValueError('Your role cannot set that order status.')
        change_status(order,target)
    except ValueError as error:return json_error(error)
    return json_ok({'order':_order_dict(order)})

@require_GET
@role_required('waiter','owner',api=True)
def waiter_tables(request):
    tables=[]
    restaurant=request.user.staffprofile.restaurant
    candidates=restaurant.tables.filter(Q(is_active=True)|Q(number=0,sessions__status__in=['open','awaiting_payment'])|Q(number=0,sessions__status='closed',sessions__orders__status__in=['received','preparing','ready'])).distinct().order_by('number')
    for table in candidates:
        session=table.sessions.filter(status__in=['open','awaiting_payment']).order_by('-opened_at').first()
        if session is None:
            session=table.sessions.filter(status='closed',orders__status__in=['received','preparing','ready']).distinct().order_by('-opened_at').first()
        if session:tables.append({'id':table.id,'number':table.number,'label':'Takeaway' if session.service_mode=='takeaway' else f'Table {table.number}','service_mode':session.service_mode,'session_id':session.id,'session_status':session.status,'total':str(session_total(session)),'ready':session.orders.filter(status='ready').exists(),'orders':[_order_dict(o) for o in session.orders.exclude(status='cancelled').order_by('-created_at')]})
    return json_ok({'tables':tables})

@require_POST
@role_required('waiter','owner',api=True)
def close_bill(request,pk):
    session=get_object_or_404(scoped(TableSession.objects.select_related('table'),request.user,'table__restaurant'),pk=pk)
    try: payment=close_session(session,json_body(request).get('method'))
    except ValueError as error:return json_error(error)
    return json_ok({'payment_id':payment.id,'amount':str(payment.amount),'session_status':'closed'})
