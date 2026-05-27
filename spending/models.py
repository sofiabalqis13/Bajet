from django.db import models
from django.contrib.auth.models import User

CATEGORY_CHOICES = [
    ('food_dining', 'Food & Dining'),
    ('transportation', 'Transportation'),
    ('shopping', 'Shopping'),
    ('entertainment', 'Entertainment'),
    ('subscriptions', 'Subscriptions'),
    ('bills_utilities', 'Bills & Utilities'),
    ('health', 'Health'),
    ('travel', 'Travel'),
    ('home_garden', 'Home & Garden'),
    ('credits_refunds', 'Credits & Refunds'),
    ('charity', 'Charity'),
    ('other', 'Other'),
]

SOURCE_CHOICES = [
    ('cimb', 'CIMB Bank'),
    ('bsn', 'BSN'),
]

class Statement(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='statements')
    file = models.FileField(upload_to='uploads/')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, default='american_express')

    def __str__(self):
        return f"{self.user.username} - {self.uploaded_at.strftime('%Y-%m-%d')}"


class Transaction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    statement = models.ForeignKey(Statement, on_delete=models.CASCADE, related_name='transactions', null=True, blank=True)
    date = models.DateField()
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES, default='american_express')
    is_credit = models.BooleanField(default=False)  # True = refund/credit, False = debit

    class Meta:
        ordering = ['-date']

    def __str__(self):
        return f"{self.date} | {self.description} | ${self.amount}"

    def get_category_display_color(self):
        colors = {
            'food_dining': '#f59e0b',
            'transportation': '#3b82f6',
            'shopping': '#8b5cf6',
            'entertainment': '#ec4899',
            'subscriptions': '#06b6d4',
            'bills_utilities': '#64748b',
            'health': '#10b981',
            'travel': '#f97316',
            'home_garden': '#84cc16',
            'credits_refunds': '#22d3ee',
            'charity': '#e879f9',
            'other': '#94a3b8',
        }
        return colors.get(self.category, '#94a3b8')
