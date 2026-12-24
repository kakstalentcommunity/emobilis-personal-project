from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('tables', '0003_tablesession_customer')]

    operations = [
        migrations.AddField(
            model_name='tablesession',
            name='service_mode',
            field=models.CharField(choices=[('dine_in', 'Dine in'), ('takeaway', 'Takeaway')], default='dine_in', max_length=12),
        ),
    ]
