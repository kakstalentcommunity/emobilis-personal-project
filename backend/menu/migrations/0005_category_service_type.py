from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('menu', '0004_menuitem_image')]
    operations = [
        migrations.AddField(
            model_name='category', name='service_type',
            field=models.CharField(choices=[('food', 'Food'), ('drink', 'Drink'), ('other', 'Other')], default='food', max_length=16),
        ),
    ]
