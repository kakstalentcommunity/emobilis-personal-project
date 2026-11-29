from django.contrib import admin
from django.urls import path, include
from django.shortcuts import render
from django.http import JsonResponse
from django.db import connection
from django.conf import settings
from django.conf.urls.static import static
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
        return render(request,'home.html',{'venue_home':restaurant,'menu_json':[]})
    return render(request,'home.html')
def not_found(request, exception): return render(request,'404.html',status=404)
def server_error(request): return render(request,'500.html',status=500)
handler404 = 'config.urls.not_found'
handler500 = 'config.urls.server_error'
urlpatterns = [path('health/',health,name='health'),path('admin/',admin.site.urls),path('platform/',include('accounts.platform_urls')),path('',home,name='home'),path('staff/',include('accounts.urls')),path('',include('menu.urls')),path('',include('tables.urls')),path('',include('orders.urls')),path('',include('analytics.urls'))] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
