from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('accounts', '0009_platform_subscriptions')]

    operations = [
        migrations.AlterField(
            model_name='restaurant',
            name='venue_type',
            field=models.CharField(
                choices=[
                    ('restaurant', 'Restaurant'),
                    ('cafe', 'Cafe'),
                    ('pub', 'Pub / bar'),
                    ('club', 'Liquor club'),
                    ('hotel', 'Hotel'),
                    ('mixed', 'Restaurant and bar'),
                ],
                default='restaurant',
                max_length=20,
            ),
        ),
    ]
