from functools import wraps
from django.contrib.auth.views import redirect_to_login
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import redirect
from django.urls import reverse

def role_required(*roles, api=False):
    def decorate(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return JsonResponse({'error':'Authentication required'}, status=403) if api else redirect_to_login(request.get_full_path(), reverse('accounts:login'))
            profile = getattr(request.user, 'staffprofile', None)
            if not (not request.user.is_superuser and profile and profile.role in roles):
                return JsonResponse({'error':'Permission denied'}, status=403) if api else HttpResponseForbidden('You do not have access to this page.')
            if not request.user.is_superuser and not profile.restaurant_id:
                return JsonResponse({'error':'This staff account is not assigned to a restaurant.'}, status=403) if api else HttpResponseForbidden('This staff account is not assigned to a restaurant.')
            if not request.user.is_superuser and not profile.restaurant.can_operate:
                from django.shortcuts import render
                return render(request,'accounts/service_unavailable.html',{'restaurant':profile.restaurant,'diner_restaurant':profile.restaurant,'customer_page':True},status=503) if not api else JsonResponse({'error':'This venue account is currently inactive. Please contact TableTap support.'},status=503)
            return view(request, *args, **kwargs)
        return wrapped
    return decorate
