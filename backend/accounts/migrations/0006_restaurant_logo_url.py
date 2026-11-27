from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0005_restaurant_daraja_transaction_type')]
    operations = [migrations.AddField(model_name='restaurant', name='logo_url', field=models.URLField(blank=True, help_text='Public URL of your restaurant logo.'))]
