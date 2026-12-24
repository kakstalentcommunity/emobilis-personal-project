from django.db import models
from django.utils import timezone
from tables.models import TableSession
from menu.models import MenuItem
class Order(models.Model):
    STATUSES = [('received','Received'),('preparing','Preparing'),('ready','Ready'),('served','Served'),('cancelled','Cancelled')]
    session = models.ForeignKey(TableSession,on_delete=models.PROTECT,related_name='orders')
    status = models.CharField(max_length=20,choices=STATUSES,default='received')
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    source = models.CharField(max_length=12,choices=[('qr','QR order'),('till','Staff till')],default='qr')
    client_order_id = models.UUIDField(null=True,blank=True,unique=True)
    preparing_at = models.DateTimeField(null=True,blank=True)
    ready_at = models.DateTimeField(null=True,blank=True)
    served_at = models.DateTimeField(null=True,blank=True)

    class Meta:
        indexes = [models.Index(fields=['status','created_at'],name='order_status_created_idx')]
class OrderItem(models.Model):
    order = models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items')
    menu_item = models.ForeignKey(MenuItem,on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=9,decimal_places=2)
    item_note = models.CharField(max_length=240,blank=True)
    @property
    def line_total(self): return self.unit_price*self.quantity
class Payment(models.Model):
    METHODS = [('cash','Cash'),('mpesa','M-Pesa')]
    STATUSES = [('pending','Pending'),('paid','Paid'),('failed','Failed')]
    session = models.ForeignKey(TableSession,on_delete=models.PROTECT,related_name='payments')
    method = models.CharField(max_length=10,choices=METHODS)
    amount = models.DecimalField(max_digits=10,decimal_places=2)
    created_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=12, choices=STATUSES, default='paid')
    phone_number = models.CharField(max_length=16, blank=True)
    checkout_request_id = models.CharField(max_length=100, blank=True, unique=True, null=True)
    mpesa_receipt = models.CharField(max_length=24, blank=True)
    result_description = models.CharField(max_length=240, blank=True)
    loyalty_awarded = models.BooleanField(default=False)

    class Meta:
        indexes = [models.Index(fields=['session','status','created_at'],name='payment_session_status_idx')]

class CustomerFeedback(models.Model):
    TYPES = [('comment','Comment'),('complaint','Complaint'),('praise','Staff praise')]
    session = models.ForeignKey(TableSession,on_delete=models.PROTECT,related_name='feedback')
    feedback_type = models.CharField(max_length=12,choices=TYPES,default='comment')
    customer_name = models.CharField(max_length=100,blank=True)
    employee_name = models.CharField(max_length=100,blank=True)
    message = models.TextField(max_length=1200)
    created_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True,blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self): return f'{dict(self.TYPES).get(self.feedback_type, self.feedback_type)} · Table {self.session.table.number}'
