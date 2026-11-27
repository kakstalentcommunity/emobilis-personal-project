from django.contrib import admin
from .models import StaffProfile, Restaurant, Customer
@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display=('name','venue_type','slug','daraja_environment','created_at')
    list_filter=('venue_type','daraja_environment')
    prepopulated_fields={'slug':('name',)}
@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):
    list_display = ('user','role','restaurant')
    list_filter=('restaurant','role')
@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display=('name','phone','restaurant','loyalty_points','created_at')
    list_filter=('restaurant',)
    search_fields=('name','phone')
