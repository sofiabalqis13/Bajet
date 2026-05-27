from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Statement',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('file', models.FileField(upload_to='uploads/')),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('source', models.CharField(choices=[('american_express', 'American Express'), ('visa', 'Visa'), ('mastercard', 'Mastercard'), ('bank_transfer', 'Bank Transfer'), ('other', 'Other')], default='american_express', max_length=50)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='statements', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Transaction',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('description', models.CharField(max_length=255)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10)),
                ('category', models.CharField(choices=[('food_dining', 'Food & Dining'), ('transportation', 'Transportation'), ('shopping', 'Shopping'), ('entertainment', 'Entertainment'), ('subscriptions', 'Subscriptions'), ('bills_utilities', 'Bills & Utilities'), ('health', 'Health'), ('travel', 'Travel'), ('home_garden', 'Home & Garden'), ('credits_refunds', 'Credits & Refunds'), ('charity', 'Charity'), ('other', 'Other')], default='other', max_length=50)),
                ('source', models.CharField(choices=[('american_express', 'American Express'), ('visa', 'Visa'), ('mastercard', 'Mastercard'), ('bank_transfer', 'Bank Transfer'), ('other', 'Other')], default='american_express', max_length=50)),
                ('is_credit', models.BooleanField(default=False)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='transactions', to=settings.AUTH_USER_MODEL)),
                ('statement', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='transactions', to='spending.statement')),
            ],
            options={
                'ordering': ['-date'],
            },
        ),
    ]
