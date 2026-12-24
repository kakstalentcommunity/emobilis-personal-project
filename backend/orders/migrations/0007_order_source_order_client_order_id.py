from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('orders','0006_customerfeedback'),('tables','0004_tablesession_service_mode')]
    operations = [
        migrations.AddField(
            model_name='order',
            name='source',
            field=models.CharField(choices=[('qr','QR order'),('till','Staff till')],default='qr',max_length=12),
        ),
        migrations.AddField(
            model_name='order',
            name='client_order_id',
            field=models.UUIDField(blank=True,null=True,unique=True),
        ),
    ]
