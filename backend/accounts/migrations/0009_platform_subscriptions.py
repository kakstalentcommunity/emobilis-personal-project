from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0008_alter_restaurant_service_sections')]
    operations = [
        migrations.AddField(model_name='restaurant',name='is_enabled',field=models.BooleanField(default=True)),
        migrations.AddField(model_name='restaurant',name='subscription_status',field=models.CharField(choices=[('trial','Trial'),('active','Active'),('past_due','Past due'),('suspended','Suspended'),('cancelled','Cancelled')],default='active',max_length=16)),
        migrations.AlterField(model_name='restaurant',name='subscription_status',field=models.CharField(choices=[('trial','Trial'),('active','Active'),('past_due','Past due'),('suspended','Suspended'),('cancelled','Cancelled')],default='trial',max_length=16)),
        migrations.AddField(model_name='restaurant',name='subscription_plan',field=models.CharField(default='Standard',max_length=80)),
        migrations.AddField(model_name='restaurant',name='subscription_ends_at',field=models.DateTimeField(blank=True,null=True)),
        migrations.AddField(model_name='restaurant',name='admin_notes',field=models.TextField(blank=True)),
    ]
