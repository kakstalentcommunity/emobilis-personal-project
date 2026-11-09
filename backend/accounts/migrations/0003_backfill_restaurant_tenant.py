from django.db import migrations
def attach_existing_data(apps, schema_editor):
    Restaurant = apps.get_model('accounts', 'Restaurant')
    StaffProfile = apps.get_model('accounts', 'StaffProfile')
    Category = apps.get_model('menu', 'Category')
    DiningTable = apps.get_model('tables', 'DiningTable')
    restaurant, _ = Restaurant.objects.get_or_create(slug='tabletap-demo', defaults={'name': 'TableTap Demo'})
    Category.objects.filter(restaurant__isnull=True).update(restaurant=restaurant)
    DiningTable.objects.filter(restaurant__isnull=True).update(restaurant=restaurant)
    StaffProfile.objects.filter(restaurant__isnull=True).update(restaurant=restaurant)


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0002_restaurant_staffprofile_restaurant'),
        ('menu', '0002_category_restaurant_alter_category_name_and_more'),
        ('tables', '0002_diningtable_restaurant_alter_diningtable_number_and_more'),
    ]
    operations = [migrations.RunPython(attach_existing_data, migrations.RunPython.noop)]
