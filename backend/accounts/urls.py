from django.urls import path
from .views import StaffLoginView, StaffLogoutView, role_redirect, manage_staff, restaurant_settings, business_logo
app_name = 'accounts'
urlpatterns = [path('login/', StaffLoginView.as_view(), name='login'),path('logout/',StaffLogoutView.as_view(),name='logout'),path('redirect/',role_redirect,name='redirect'),path('owner/staff/',manage_staff,name='manage_staff'),path('owner/restaurant/',restaurant_settings,name='restaurant_settings'),path('business/<slug:slug>/logo/',business_logo,name='business_logo')]
