from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0012_restaurant_database_logo')]

    operations = [
        migrations.AddField(
            model_name='restaurant',
            name='logo',
            field=models.ImageField(blank=True, editable=False, upload_to='business-logos/'),
        ),
    ]
