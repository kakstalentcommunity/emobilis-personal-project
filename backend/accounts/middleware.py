from django.shortcuts import render


class TenantSubscriptionMiddleware:
    """Block venue staff and guest QR routes when a business is inactive."""
    def __init__(self,get_response):self.get_response=get_response

    def __call__(self,request):return self.get_response(request)

    def process_view(self,request,view_func,view_args,view_kwargs):
        if request.path.startswith('/platform/') or request.path.startswith('/static/'):
            return None
        if request.path.startswith('/admin/'):
            from .platform import is_platform_admin
            if not request.user.is_authenticated:
                from django.shortcuts import redirect
                return redirect('platform:login')
            if request.user.is_authenticated and not is_platform_admin(request.user):
                from django.http import HttpResponseNotFound
                return HttpResponseNotFound()
            return None
        restaurant=None
        if request.user.is_authenticated:
            profile=getattr(request.user,'staffprofile',None)
            if profile:restaurant=profile.restaurant
        if restaurant is None:
            qr_code=view_kwargs.get('qr_code')
            if qr_code:
                from tables.models import DiningTable
                restaurant=DiningTable.objects.filter(qr_code=qr_code).select_related('restaurant').values_list('restaurant',flat=True).first()
                if restaurant:
                    from accounts.models import Restaurant
                    restaurant=Restaurant.objects.filter(pk=restaurant).first()
        if restaurant and not restaurant.can_operate:
            if request.path.startswith('/api/'):
                from django.http import JsonResponse
                return JsonResponse({'error':'This venue is temporarily unavailable. Please contact the business owner.'},status=503)
            return render(request,'accounts/service_unavailable.html',{'restaurant':restaurant,'diner_restaurant':restaurant,'customer_page':True},status=503)
        return None
