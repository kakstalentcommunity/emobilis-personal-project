from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0010_restaurant_cafe_venue')]

    operations = [
        migrations.AddField(
            model_name='restaurant',
            name='logo',
            field=models.ImageField(blank=True, upload_to='business-logos/'),
        ),
    ]
