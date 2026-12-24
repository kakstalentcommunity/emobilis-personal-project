"""Shared-cache request throttles for public write paths and staff APIs."""
import hashlib
import hmac
import ipaddress
import logging
import re

from django.conf import settings
from django.core.cache import cache
from django.http import JsonResponse

logger = logging.getLogger(__name__)


def _client_ip(request):
    if getattr(settings, 'RATE_LIMIT_TRUST_PROXY_HEADERS', False):
        raw = (request.META.get('HTTP_X_REAL_IP') or
               request.META.get('HTTP_X_FORWARDED_FOR', '').split(',')[0]).strip()
    else:
        raw = request.META.get('REMOTE_ADDR', '').strip()
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return 'unknown'


def _digest(value):
    return hmac.new(settings.SECRET_KEY.encode(), value.encode(), hashlib.sha256).hexdigest()[:32]


class RequestRateLimitMiddleware:
    """Rate limit high-risk paths with counters shared by every app instance."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        policy = self._policy(request)
        if not policy:
            return self.get_response(request)

        ip = _client_ip(request)
        buckets = [(policy['name'], f'ip:{ip}', policy['limit'], policy['window'])]
        if request.user.is_authenticated:
            buckets.append((policy['name'], f'user:{request.user.pk}', policy.get('user_limit', policy['limit']), policy['window']))
        elif policy['name'] == 'login' and request.method == 'POST':
            username = request.POST.get('username', '').strip().casefold()[:150]
            if username:
                buckets.append(('login-user', f'username:{username}', 8, 900))

        try:
            for name, identity, limit, window in buckets:
                key = f'tt:rl:{name}:{_digest(identity)}'
                if cache.add(key, 1, timeout=window):
                    count = 1
                else:
                    try:
                        count = cache.incr(key)
                    except ValueError:
                        cache.add(key, 1, timeout=window)
                        count = 1
                if count > limit:
                    response = JsonResponse({'error': 'Too many requests. Wait a little and try again.'}, status=429)
                    response['Retry-After'] = str(window)
                    response['Cache-Control'] = 'no-store'
                    return response
        except Exception:
            logger.exception('Shared rate-limit cache is unavailable.')
            if not settings.DEBUG:
                response = JsonResponse({'error': 'Request protection is temporarily unavailable. Please retry shortly.'}, status=503)
                response['Retry-After'] = '30'
                response['Cache-Control'] = 'no-store'
                return response

        return self.get_response(request)

    @staticmethod
    def _policy(request):
        path = request.path
        method = request.method
        if path.rstrip('/').endswith('/staff/login') and method == 'POST':
            return {'name': 'login', 'limit': 30, 'window': 900}
        if re.fullmatch(r'/api/table/[^/]+/payments/mpesa/', path) and method == 'POST':
            return {'name': 'mpesa', 'limit': 5, 'window': 600}
        if re.fullmatch(r'/api/table/[^/]+/(orders/new|feedback|bill)/', path) and method == 'POST':
            return {'name': 'guest-write', 'limit': 30, 'window': 60}
        if path.startswith('/api/payments/daraja/callback/') and method == 'POST':
            return {'name': 'daraja-callback', 'limit': 120, 'window': 60}
        if path.startswith('/api/'):
            if request.user.is_authenticated:
                return {'name': 'staff-api', 'limit': 240, 'user_limit': 180, 'window': 60}
            return {'name': 'public-api', 'limit': 120, 'window': 60}
        return None
