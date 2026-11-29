from django.contrib import admin
from django.urls import path, include
from django.shortcuts import get_object_or_404, render
from django.http import JsonResponse
from django.db import connection
from django.conf import settings
from django.conf.urls.static import static
from accounts.models import Restaurant
def health(request):
    try:
        with connection.cursor() as cursor: cursor.execute('SELECT 1')
    except Exception:
        return JsonResponse({'status':'unavailable'},status=503)
    return JsonResponse({'status':'ok'})
def home(request):
    restaurant=None
    if request.user.is_authenticated:
        profile=getattr(request.user,'staffprofile',None)
        if profile:restaurant=profile.restaurant
    if restaurant:
        return render(request,'home.html',{'venue_home':restaurant,'menu_json':[],'owner_landing':True})
    return render(request,'home.html')
def business_home(request, slug):
    restaurant=get_object_or_404(Restaurant,slug=slug)
    if not restaurant.can_operate:
        return render(request,'accounts/service_unavailable.html',{'restaurant':restaurant,'diner_restaurant':restaurant,'customer_page':True},status=503)
    return render(request,'home.html',{'venue_home':restaurant,'menu_json':[],'diner_restaurant':restaurant,'public_business_page':True})
def not_found(request, exception): return render(request,'404.html',status=404)
def server_error(request): return render(request,'500.html',status=500)
handler404 = 'config.urls.not_found'
handler500 = 'config.urls.server_error'
urlpatterns = [path('health/',health,name='health'),path('admin/',admin.site.urls),path('platform/',include('accounts.platform_urls')),path('business/<slug:slug>/',business_home,name='business_home'),path('',home,name='home'),path('staff/',include('accounts.urls')),path('',include('menu.urls')),path('',include('tables.urls')),path('',include('orders.urls')),path('',include('analytics.urls'))] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
