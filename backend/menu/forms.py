from django import forms
from .models import Category, MenuItem
class CategoryForm(forms.ModelForm):
    class Meta: model = Category; fields = ['name','service_type','sort_order']
class MenuItemForm(forms.ModelForm):
    class Meta: model = MenuItem; fields = ['category','name','description','allergen_info','dietary_info','price','cost_price','image','image_url','is_available','prep_minutes','stock_quantity']
