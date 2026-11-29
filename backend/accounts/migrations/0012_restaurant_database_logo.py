from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0011_restaurant_logo')]

    operations = [
        migrations.RemoveField(model_name='restaurant', name='logo'),
        migrations.AddField(
            model_name='restaurant',
            name='logo_data',
            field=models.BinaryField(blank=True, default=bytes),
        ),
        migrations.AddField(
            model_name='restaurant',
            name='logo_content_type',
            field=models.CharField(blank=True, default='', max_length=32),
        ),
    ]
