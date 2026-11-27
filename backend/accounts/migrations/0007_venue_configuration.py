from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0006_restaurant_logo_url')]
    operations = [
        migrations.AddField(
            model_name='restaurant', name='venue_type',
            field=models.CharField(choices=[('restaurant', 'Restaurant'), ('pub', 'Pub / bar'), ('club', 'Liquor club'), ('hotel', 'Hotel'), ('mixed', 'Restaurant and bar')], default='restaurant', max_length=20),
        ),
        migrations.AddField(
            model_name='restaurant', name='service_sections',
            field=models.JSONField(blank=True, default=list, help_text='Menu section names shown to guests, in display order.'),
        ),
    ]
