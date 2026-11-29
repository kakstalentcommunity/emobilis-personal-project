from django.conf import settings
from django.db import models

class Restaurant(models.Model):
    VENUE_TYPES = [('restaurant','Restaurant'),('cafe','Cafe'),('pub','Pub / bar'),('club','Liquor club'),('hotel','Hotel'),('mixed','Restaurant and bar')]
    SUBSCRIPTION_STATUSES = [('trial','Trial'),('active','Active'),('past_due','Past due'),('suspended','Suspended'),('cancelled','Cancelled')]
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    venue_type = models.CharField(max_length=20,choices=VENUE_TYPES,default='restaurant')
    service_sections = models.JSONField(default=list,blank=True,help_text='Menu section names shown to guests, in display order. Example: Food, Drinks.')
    logo_data = models.BinaryField(blank=True,default=bytes)
    logo_content_type = models.CharField(max_length=32,blank=True,default='')
    # Retain the legacy column during rolling deployments so instances still
    # running the previous release can query Restaurant without a schema error.
    logo = models.ImageField(upload_to='business-logos/',blank=True,editable=False)
    phone = models.CharField(max_length=20, blank=True)
    logo_url = models.URLField(blank=True, help_text='Public URL of your restaurant logo.')
    is_enabled = models.BooleanField(default=True)
    subscription_status = models.CharField(max_length=16,choices=SUBSCRIPTION_STATUSES,default='trial')
    subscription_plan = models.CharField(max_length=80,default='Standard')
    subscription_ends_at = models.DateTimeField(null=True,blank=True)
    admin_notes = models.TextField(blank=True)
    daraja_environment = models.CharField(max_length=12, choices=[('sandbox','Sandbox'),('production','Production')], default='sandbox')
    daraja_transaction_type = models.CharField(max_length=32, choices=[('CustomerPayBillOnline','PayBill'),('CustomerBuyGoodsOnline','Buy Goods')], default='CustomerPayBillOnline')
    created_at = models.DateTimeField(auto_now_add=True)
    @property
    def can_operate(self):
        from django.utils import timezone
        return self.is_enabled and self.subscription_status in {'trial','active'} and (self.subscription_ends_at is None or self.subscription_ends_at > timezone.now())
    def __str__(self): return self.name

class Customer(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='customers')
    phone = models.CharField(max_length=16)
    name = models.CharField(max_length=100, blank=True)
    loyalty_points = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['restaurant','phone'], name='unique_customer_phone_per_restaurant')]
    def __str__(self): return self.name or self.phone

class StaffProfile(models.Model):
    ROLES = [('kitchen','Kitchen'),('waiter','Waiter'),('owner','Owner')]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLES)
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='staff', null=True, blank=True)
    def __str__(self): return f'{self.user.username} ({self.role})'
