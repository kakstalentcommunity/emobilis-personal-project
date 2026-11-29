from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect
from django.urls import reverse
from django.contrib import messages
from django.contrib.auth.models import User
from django import forms
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import render
from django.shortcuts import get_object_or_404
from django.http import HttpResponse, HttpResponseNotFound
from accounts.decorators import role_required
from accounts.branding import store_business_logo
from .models import StaffProfile, Restaurant
from accounts.tenancy import restaurant_for

class StaffCreateForm(forms.Form):
    username=forms.CharField(max_length=150)
    password=forms.CharField(widget=forms.PasswordInput,min_length=10)
    role=forms.ChoiceField(choices=[('kitchen','Kitchen'),('waiter','Waiter'),('owner','Owner')])
    def clean_username(self):
        username=self.cleaned_data['username']
        if User.objects.filter(username=username).exists():raise forms.ValidationError('That username is already in use.')
        return username
    def clean_password(self):
        password=self.cleaned_data['password'];validate_password(password);return password

class RestaurantBrandForm(forms.ModelForm):
    service_sections=forms.MultipleChoiceField(choices=[('food','Food and meals'),('drink','Drinks'),('other','Other menu items or room service')],required=False,widget=forms.CheckboxSelectMultiple,label='Services to offer')
    logo_upload=forms.ImageField(required=False,label='Upload business logo (PNG, JPEG or WebP; max 4 MB)',widget=forms.ClearableFileInput(attrs={'accept':'image/png,image/jpeg,image/webp'}))
    class Meta:
        model=Restaurant
        fields=['name','venue_type','phone']
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        if self.instance and self.instance.pk:
            self.initial['service_sections']=self.instance.service_sections or ['food','drink','other']
        else:
            venue_type=(self.data.get('venue_type') or self.initial.get('venue_type') or 'restaurant')
            self.initial['service_sections']={'cafe':['drink'],'pub':['drink'],'club':['drink']}.get(venue_type,['food','drink','other'])
    def save(self,commit=True):
        restaurant=super().save(commit=False)
        restaurant.service_sections=self.cleaned_data.get('service_sections',[])
        logo=self.cleaned_data.get('logo_upload')
        if logo:
            restaurant.logo_data,restaurant.logo_content_type=store_business_logo(logo)
        if commit:restaurant.save()
        return restaurant
    def clean_logo_upload(self):
        logo=self.cleaned_data.get('logo_upload')
        if logo and logo.size>4*1024*1024:
            raise forms.ValidationError('Choose a logo smaller than 4 MB.')
        return logo

@role_required('owner')
def manage_staff(request):
    restaurant=request.user.staffprofile.restaurant
    form=StaffCreateForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        user=User.objects.create_user(username=form.cleaned_data['username'],password=form.cleaned_data['password'])
        StaffProfile.objects.create(user=user,role=form.cleaned_data['role'],restaurant=restaurant)
        messages.success(request,'Staff account created.')
    return render(request,'accounts/staff.html',{'form':form,'staff':StaffProfile.objects.filter(restaurant=restaurant).select_related('user').order_by('role','user__username')})

@role_required('owner')
def restaurant_settings(request):
    restaurant=restaurant_for(request.user)
    form=RestaurantBrandForm(request.POST or None,request.FILES or None,instance=restaurant)
    if request.method=='POST' and form.is_valid():
        restaurant=form.save()
        messages.success(request,'Venue details and logo saved.' if form.cleaned_data.get('logo_upload') else 'Restaurant details saved.')
        return redirect('accounts:restaurant_settings')
    return render(request,'accounts/restaurant_settings.html',{'form':form,'restaurant':restaurant})

def business_logo(request,slug):
    restaurant=get_object_or_404(Restaurant,slug=slug)
    if not restaurant.logo_data:return HttpResponseNotFound()
    content_type=restaurant.logo_content_type if restaurant.logo_content_type in {'image/png','image/jpeg','image/gif','image/webp','image/bmp'} else 'application/octet-stream'
    response=HttpResponse(bytes(restaurant.logo_data),content_type=content_type)
    # Logo uploads replace the same URL; don't let browser/CDN caching hide a new logo.
    response['Cache-Control']='no-store, max-age=0'
    response['X-Content-Type-Options']='nosniff'
    return response

class StaffLoginView(LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = True

@login_required
def role_redirect(request):
    if request.user.is_superuser:
        from .platform import is_platform_admin
        return redirect('platform:dashboard' if is_platform_admin(request.user) else 'platform:login')
    role = getattr(getattr(request.user, 'staffprofile', None), 'role', '')
    return redirect({'owner':'analytics:dashboard','kitchen':'orders:kitchen','waiter':'orders:waiter'}.get(role, 'accounts:login'))

class StaffLogoutView(LogoutView):
    next_page = 'home'
