from django.conf import settings
from django.db import models

class Restaurant(models.Model):
    VENUE_TYPES = [('restaurant','Restaurant'),('pub','Pub / bar'),('club','Liquor club'),('hotel','Hotel'),('mixed','Restaurant and bar')]
    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True)
    venue_type = models.CharField(max_length=20,choices=VENUE_TYPES,default='restaurant')
    service_sections = models.JSONField(default=list,blank=True,help_text='Menu section names shown to guests, in display order. Example: Food, Drinks.')
    phone = models.CharField(max_length=20, blank=True)
    logo_url = models.URLField(blank=True, help_text='Public URL of your restaurant logo.')
    daraja_environment = models.CharField(max_length=12, choices=[('sandbox','Sandbox'),('production','Production')], default='sandbox')
    daraja_transaction_type = models.CharField(max_length=32, choices=[('CustomerPayBillOnline','PayBill'),('CustomerBuyGoodsOnline','Buy Goods')], default='CustomerPayBillOnline')
    created_at = models.DateTimeField(auto_now_add=True)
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
