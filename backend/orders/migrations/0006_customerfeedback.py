import django.db.models.deletion
from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):
    dependencies = [
        ('orders', '0005_payment_loyalty_awarded'),
        ('tables', '0003_tablesession_customer'),
    ]

    operations = [
        migrations.CreateModel(
            name='CustomerFeedback',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('feedback_type', models.CharField(choices=[('comment', 'Comment'), ('complaint', 'Complaint'), ('praise', 'Staff praise')], default='comment', max_length=12)),
                ('customer_name', models.CharField(blank=True, max_length=100)),
                ('employee_name', models.CharField(blank=True, max_length=100)),
                ('message', models.TextField(max_length=1200)),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('resolved_at', models.DateTimeField(blank=True, null=True)),
                ('session', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='feedback', to='tables.tablesession')),
            ],
            options={'ordering': ['-created_at']},
        ),
    ]
