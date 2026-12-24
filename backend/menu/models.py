from io import BytesIO
from pathlib import Path
from PIL import Image,ImageOps
from django.core.files.base import ContentFile
from django.db import models
from accounts.models import Restaurant
class Category(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='categories', null=True)
    name = models.CharField(max_length=80)
    service_type = models.CharField(max_length=16,choices=[('food','Food'),('drink','Drink'),('other','Other')],default='food')
    sort_order = models.PositiveIntegerField(default=0)
    class Meta:
        ordering = ['sort_order','name']
        constraints = [models.UniqueConstraint(fields=['restaurant','name'], name='unique_category_per_restaurant')]
        indexes = [models.Index(fields=['restaurant','service_type','sort_order'],name='category_venue_service_idx')]
    SERVICE_TYPES=[('food','Food'),('drink','Drink'),('other','Other')]
    @property
    def service_label(self): return dict(self.SERVICE_TYPES).get(self.service_type,'Other')
    def __str__(self): return self.name
class MenuItem(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='items')
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    allergen_info = models.CharField(max_length=240, blank=True, help_text='List allergens, or state that allergen information is unavailable.')
    dietary_info = models.CharField(max_length=160, blank=True, help_text='Examples: vegetarian, vegan, halal, gluten-free.')
    price = models.DecimalField(max_digits=9, decimal_places=2)
    cost_price = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    image_url = models.URLField(blank=True)
    image = models.ImageField(upload_to='menu/dishes/', blank=True)
    is_available = models.BooleanField(default=True)
    prep_minutes = models.PositiveIntegerField(default=10)
    stock_quantity = models.PositiveIntegerField(null=True, blank=True, help_text='Leave blank to track availability manually.')
    class Meta:
        indexes = [models.Index(fields=['category','is_available'],name='menu_category_avail_idx')]
    def save(self,*args,**kwargs):
        if self.image and not getattr(self.image,'_committed',True):
            try:
                source=ImageOps.exif_transpose(Image.open(self.image))
                source.thumbnail((1440,1440),Image.Resampling.LANCZOS)
                image=source.convert('RGBA' if 'A' in source.getbands() else 'RGB')
                output=BytesIO();image.save(output,format='WEBP',quality=82,method=6)
                self.image=ContentFile(output.getvalue(),name=f'{Path(self.image.name).stem}.webp')
            except (OSError,ValueError):
                pass
        super().save(*args,**kwargs)
    def __str__(self): return self.name
