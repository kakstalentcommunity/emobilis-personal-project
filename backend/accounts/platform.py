from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import LoginView
from django.contrib.auth.password_validation import validate_password
from django.conf import settings
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django import forms

from .models import Restaurant, StaffProfile
from .branding import store_business_logo

User=get_user_model()

def is_platform_admin(user):
    allowed_username=getattr(settings,'PLATFORM_ADMIN_USERNAME','')
    return user.is_authenticated and user.is_superuser and (user.get_username()==allowed_username if allowed_username else settings.DEBUG)

def platform_admin(view):
    return user_passes_test(is_platform_admin,login_url='platform:login')(view)

class PlatformLoginView(LoginView):
    template_name='accounts/platform_login.html'
    redirect_authenticated_user=False
    def dispatch(self,request,*args,**kwargs):
        if request.user.is_authenticated:
            if is_platform_admin(request.user):return redirect('/platform/')
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden('This sign-in is reserved for the platform administrator.')
        return super().dispatch(request,*args,**kwargs)
    def get_success_url(self): return '/platform/'
    def form_valid(self,form):
        if not is_platform_admin(form.get_user()):
            form.add_error(None,'This sign-in is reserved for the platform administrator.')
            return self.form_invalid(form)
        return super().form_valid(form)

class BusinessCreateForm(forms.Form):
    restaurant_name=forms.CharField(max_length=120,label='Business name')
    venue_type=forms.ChoiceField(choices=Restaurant.VENUE_TYPES)
    phone=forms.CharField(max_length=20,required=False)
    logo=forms.ImageField(required=False,label='Business logo (PNG, JPEG or WebP; max 4 MB)',widget=forms.ClearableFileInput(attrs={'accept':'image/png,image/jpeg,image/webp'}))
    subscription_plan=forms.CharField(max_length=80,initial='Standard')
    subscription_status=forms.ChoiceField(choices=Restaurant.SUBSCRIPTION_STATUSES,initial='trial')
    owner_username=forms.CharField(max_length=150)
    owner_email=forms.EmailField(required=False)
    owner_password=forms.CharField(widget=forms.PasswordInput,min_length=10)
    def clean_owner_username(self):
        value=self.cleaned_data['owner_username']
        if User.objects.filter(username=value).exists():raise forms.ValidationError('That username is already in use.')
        return value
    def clean_owner_password(self):
        password=self.cleaned_data['owner_password']
        validate_password(password)
        return password
    def clean_logo(self):
        logo=self.cleaned_data.get('logo')
        if logo and logo.size>4*1024*1024:raise forms.ValidationError('Choose a logo smaller than 4 MB.')
        return logo
    def clean_restaurant_name(self):
        value=self.cleaned_data['restaurant_name'].strip()
        if Restaurant.objects.filter(name__iexact=value).exists():raise forms.ValidationError('A business with this name already exists.')
        return value

class SubscriptionForm(forms.ModelForm):
    subscription_ends_at=forms.DateTimeField(required=False,input_formats=['%Y-%m-%dT%H:%M'],widget=forms.DateTimeInput(attrs={'type':'datetime-local'},format='%Y-%m-%dT%H:%M'))
    logo_upload=forms.ImageField(required=False,label='Replace business logo (PNG, JPEG or WebP; max 4 MB)',widget=forms.ClearableFileInput(attrs={'accept':'image/png,image/jpeg,image/webp'}))
    class Meta:
        model=Restaurant
        fields=['subscription_plan','subscription_status','subscription_ends_at','is_enabled','admin_notes']
    def clean_logo_upload(self):
        logo=self.cleaned_data.get('logo_upload')
        if logo and logo.size>4*1024*1024:
            raise forms.ValidationError('Choose a logo smaller than 4 MB.')
        return logo
    def save(self,commit=True):
        restaurant=super().save(commit=False)
        logo=self.cleaned_data.get('logo_upload')
        if logo:
            restaurant.logo_data,restaurant.logo_content_type=store_business_logo(logo)
        if commit:restaurant.save()
        return restaurant

@platform_admin
def dashboard(request):
    businesses=Restaurant.objects.annotate(staff_count=Count('staff')).order_by('-created_at')
    context={'total_count':businesses.count(),'active_count':sum(1 for row in businesses if row.can_operate),'inactive_count':sum(1 for row in businesses if not row.can_operate),'trial_count':businesses.filter(subscription_status='trial').count(),'businesses':businesses[:8]}
    return render(request,'accounts/platform_dashboard.html',context)

@platform_admin
def business_list(request):
    query=Restaurant.objects.annotate(staff_count=Count('staff')).order_by('name')
    status=request.GET.get('status','')
    if status in dict(Restaurant.SUBSCRIPTION_STATUSES):query=query.filter(subscription_status=status)
    return render(request,'accounts/platform_businesses.html',{'businesses':query,'statuses':Restaurant.SUBSCRIPTION_STATUSES,'selected_status':status})

@platform_admin
@transaction.atomic
def business_create(request):
    form=BusinessCreateForm(request.POST or None,request.FILES or None)
    if request.method=='POST' and form.is_valid():
        data=form.cleaned_data
        base=slugify(data['restaurant_name']) or 'venue';slug=base;index=2
        while Restaurant.objects.filter(slug=slug).exists():slug=f'{base}-{index}';index+=1
        sections={'restaurant':['food','drink','other'],'cafe':['drink'],'pub':['drink'],'club':['drink'],'hotel':['food','drink','other'],'mixed':['food','drink','other']}[data['venue_type']]
        logo=data['logo']
        logo_data,logo_content_type=store_business_logo(logo) if logo else (b'','')
        restaurant=Restaurant.objects.create(name=data['restaurant_name'],slug=slug,venue_type=data['venue_type'],phone=data['phone'],logo_data=logo_data,logo_content_type=logo_content_type,subscription_plan=data['subscription_plan'],subscription_status=data['subscription_status'],service_sections=sections)
        owner=User.objects.create_user(username=data['owner_username'],email=data['owner_email'],password=data['owner_password'])
        StaffProfile.objects.create(user=owner,role='owner',restaurant=restaurant)
        messages.success(request,f'Business "{restaurant.name}" and its owner account were created successfully.')
        return redirect('platform:business_detail',pk=restaurant.pk)
    return render(request,'accounts/platform_business_form.html',{'form':form})

@platform_admin
def business_detail(request,pk):
    restaurant=get_object_or_404(Restaurant.objects.annotate(staff_count=Count('staff')),pk=pk)
    form=SubscriptionForm(request.POST or None,request.FILES or None,instance=restaurant)
    if request.method=='POST' and form.is_valid():
        obj=form.save()
        messages.success(request,f'Business settings and logo saved for {obj.name}.' if form.cleaned_data.get('logo_upload') else f'Subscription settings saved for {obj.name}.')
        return redirect('platform:business_detail',pk=obj.pk)
    return render(request,'accounts/platform_business_detail.html',{'restaurant':restaurant,'form':form,'staff':restaurant.staff.select_related('user').order_by('role','user__username')})

@platform_admin
def business_toggle(request,pk):
    if request.method=='POST':
        restaurant=get_object_or_404(Restaurant,pk=pk)
        restaurant.is_enabled=not restaurant.is_enabled
        if not restaurant.is_enabled:restaurant.subscription_status='suspended'
        else:restaurant.subscription_status='active'
        restaurant.save(update_fields=['is_enabled','subscription_status'])
        messages.success(request,f'{restaurant.name} has been {"enabled" if restaurant.is_enabled else "suspended"}.')
        return redirect('platform:business_detail',pk=pk)
    return redirect('platform:businesses')
