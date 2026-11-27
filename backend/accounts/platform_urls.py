from django.urls import path
from . import platform

app_name='platform'
urlpatterns=[
    path('login/',platform.PlatformLoginView.as_view(),name='login'),
    path('',platform.dashboard,name='dashboard'),
    path('businesses/',platform.business_list,name='businesses'),
    path('businesses/new/',platform.business_create,name='business_create'),
    path('businesses/<int:pk>/',platform.business_detail,name='business_detail'),
    path('businesses/<int:pk>/toggle/',platform.business_toggle,name='business_toggle'),
]
