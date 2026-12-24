from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from accounts.decorators import role_required
from accounts.tenancy import restaurant_for
from django.views.decorators.cache import cache_page
from .forms import CategoryForm, MenuItemForm
from .models import Category, MenuItem

@role_required('owner','waiter')
def manage_menu(request):
    restaurant=restaurant_for(request.user)
    return render(request,'menu/list.html',{'categories':Category.objects.filter(restaurant=restaurant).prefetch_related('items'),'venue_type':restaurant.venue_type})

@role_required('owner','waiter')
def item_form(request, pk=None):
    restaurant=restaurant_for(request.user)
    item = get_object_or_404(MenuItem,pk=pk,category__restaurant=restaurant) if pk else None
    form = MenuItemForm(request.POST or None, request.FILES or None, instance=item)
    form.fields['category'].queryset=Category.objects.filter(restaurant=restaurant)
    if request.method == 'POST' and form.is_valid():
        saved=form.save(commit=False)
        if saved.category.restaurant_id != restaurant.id:
            form.add_error('category','Choose a category from your restaurant.')
        else:
            saved.save(); messages.success(request,'Item saved.'); return redirect('menu:manage')
    return render(request,'menu/form.html',{'form':form,'title':'Edit item' if item else 'New item'})

@role_required('owner')
def category_form(request, pk=None):
    restaurant=restaurant_for(request.user)
    category = get_object_or_404(Category,pk=pk,restaurant=restaurant) if pk else None
    form = CategoryForm(request.POST or None,instance=category)
    if request.method == 'POST' and form.is_valid():
        obj=form.save(commit=False);obj.restaurant=restaurant;obj.save();messages.success(request,'Category saved.');return redirect('menu:manage')
    return render(request,'menu/form.html',{'form':form,'title':'Edit category' if category else 'New category'})

@role_required('owner','waiter')
def delete_object(request, kind, pk):
    if kind == 'category' and getattr(getattr(request.user,'staffprofile',None),'role','') != 'owner' and not request.user.is_superuser:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('Only owners can manage menu categories.')
    if kind == 'category' and getattr(getattr(request.user,'staffprofile',None),'role','') != 'owner' and not request.user.is_superuser:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('Only owners can manage menu categories.')
    if kind == 'category' and getattr(getattr(request.user,'staffprofile',None),'role','') != 'owner' and not request.user.is_superuser:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('Only owners can manage menu categories.')
    restaurant=restaurant_for(request.user)
    model = MenuItem if kind == 'item' else Category
    obj = get_object_or_404(model,pk=pk,**({'category__restaurant':restaurant} if kind=='item' else {'restaurant':restaurant}))
    if request.method == 'POST': obj.delete(); messages.success(request,f'{kind.title()} deleted.'); return redirect('menu:manage')
    return render(request,'menu/delete.html',{'object':obj,'kind':kind})

@role_required('owner','waiter')
def toggle_item(request,pk):
    if request.method == 'POST':
        item=get_object_or_404(MenuItem,pk=pk,category__restaurant=restaurant_for(request.user)); item.is_available=not item.is_available; item.save(update_fields=['is_available']); messages.success(request,'Availability updated.')
    return redirect('menu:manage')

from django.http import JsonResponse
@cache_page(15)
def menu_json(request,qr_code):
    from tables.models import DiningTable
    restaurant=get_object_or_404(DiningTable,qr_code=qr_code,is_active=True).restaurant
    category_query=Category.objects.filter(restaurant=restaurant)
    if restaurant.service_sections:
        category_query=category_query.filter(service_type__in=restaurant.service_sections)
    data=[{'id':i.id,'name':i.name,'description':i.description,'allergens':i.allergen_info,'dietary':i.dietary_info,'price':str(i.price),'image_url':i.image.url if i.image else i.image_url,'available':i.is_available and (i.stock_quantity is None or i.stock_quantity>0),'prep_minutes':i.prep_minutes,'category':i.category.name,'category_id':i.category_id,'service_type':i.category.service_type} for i in MenuItem.objects.filter(category__in=category_query).select_related('category').order_by('category__sort_order','name')]
    return JsonResponse({'items':data})
