from django.contrib import admin
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.db.models import Sum, Count
from .models import Transaction, Statement


# Customise the built-in User admin to show more useful info
admin.site.unregister(User)

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'date_joined', 'last_login', 'is_active', 'is_staff', 'transaction_count', 'statement_count')
    list_filter = ('is_active', 'is_staff', 'date_joined')
    search_fields = ('username', 'email')
    ordering = ('-date_joined',)

    def transaction_count(self, obj):
        count = obj.transactions.count()
        return format_html('<b>{}</b>', count)
    transaction_count.short_description = 'Transactions'

    def statement_count(self, obj):
        return obj.statements.count()
    statement_count.short_description = 'Statements'


@admin.register(Statement)
class StatementAdmin(admin.ModelAdmin):
    """Monitor uploaded statements — admin cannot upload, that is a user feature."""
    list_display = ('user', 'source', 'uploaded_at', 'transaction_count')
    list_filter = ('source', 'uploaded_at')
    search_fields = ('user__username',)
    readonly_fields = ('user', 'file', 'source', 'uploaded_at')
    ordering = ('-uploaded_at',)

    def transaction_count(self, obj):
        return obj.transactions.count()
    transaction_count.short_description = 'Transactions'

    def has_add_permission(self, request):
        return False  # Upload is user-only


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    """Monitor all transactions across users — read only."""
    list_display = ('user', 'date', 'description', 'amount_display', 'category', 'source', 'is_credit')
    list_filter = ('category', 'source', 'is_credit', 'date')
    search_fields = ('description', 'user__username')
    readonly_fields = ('user', 'statement', 'date', 'description', 'amount', 'category', 'source', 'is_credit')
    date_hierarchy = 'date'
    ordering = ('-date',)

    def amount_display(self, obj):
        color = '#22c55e' if obj.is_credit else '#333'
        prefix = '+' if obj.is_credit else ''
        return format_html('<span style="color:{};font-weight:600">{}{}</span>', color, prefix, obj.amount)
    amount_display.short_description = 'Amount'

    def has_add_permission(self, request):
        return False  # Transactions are created by users only
