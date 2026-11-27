from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('menu', '0003_menuitem_allergen_info_menuitem_dietary_info_and_more')]
    operations = [migrations.AddField(model_name='menuitem', name='image', field=models.ImageField(blank=True, upload_to='menu/dishes/'))]
