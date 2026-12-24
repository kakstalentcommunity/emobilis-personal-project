from django.db import models
from accounts.models import Restaurant
from accounts.models import Customer
from django.utils.crypto import get_random_string
class DiningTable(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='tables', null=True)
    number = models.PositiveIntegerField()
    qr_code = models.CharField(max_length=10, unique=True, blank=True)
    is_active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['restaurant','number'], name='unique_table_number_per_restaurant')]
    def save(self,*args,**kwargs):
        if not self.qr_code: self.qr_code = get_random_string(10)
        super().save(*args,**kwargs)
    def __str__(self): return f'Table {self.number}'
class TableSession(models.Model):
    STATUSES = [('open','Open'),('awaiting_payment','Awaiting payment'),('closed','Closed')]
    table = models.ForeignKey(DiningTable,on_delete=models.PROTECT,related_name='sessions')
    customer = models.ForeignKey(Customer,on_delete=models.SET_NULL,null=True,blank=True,related_name='sessions')
    guests = models.PositiveIntegerField(default=1)
    service_mode = models.CharField(max_length=12,choices=[('dine_in','Dine in'),('takeaway','Takeaway')],default='dine_in')
    status = models.CharField(max_length=20,choices=STATUSES,default='open')
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True,blank=True)

    class Meta:
        indexes = [models.Index(fields=['table','status','-opened_at'],name='session_table_status_idx')]
