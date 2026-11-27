from django.contrib import admin
from .models import Category, MenuItem
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin): list_display = ('name','service_type','restaurant','sort_order'); list_filter=('service_type','restaurant')
@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin): list_display = ('name','category','price','stock_quantity','is_available')
