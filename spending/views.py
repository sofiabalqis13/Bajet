from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Sum
from django.http import JsonResponse
from decimal import Decimal

from .models import Transaction, Statement, CATEGORY_CHOICES
from .forms import StatementUploadForm, TransactionFilterForm, ManualTransactionForm
from .pdf_parser import parse_amex_pdf, auto_categorize


@login_required
def dashboard(request):
    if request.user.is_staff or request.user.is_superuser:
        return redirect('/admin-dashboard/')

    filter_form = TransactionFilterForm(request.GET or None)
    transactions = Transaction.objects.filter(user=request.user)

    if filter_form.is_valid():
        if filter_form.cleaned_data.get('start_date'):
            transactions = transactions.filter(date__gte=filter_form.cleaned_data['start_date'])
        if filter_form.cleaned_data.get('end_date'):
            transactions = transactions.filter(date__lte=filter_form.cleaned_data['end_date'])
        if filter_form.cleaned_data.get('category'):
            transactions = transactions.filter(category=filter_form.cleaned_data['category'])

    debits = transactions.filter(is_credit=False)
    credits = transactions.filter(is_credit=True)

    total_spent = debits.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_credits = credits.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    net_spending = total_spent - total_credits

    category_data = []
    for code, label in CATEGORY_CHOICES:
        if code == 'credits_refunds':
            continue
        cat_qs = debits.filter(category=code)
        cat_total = cat_qs.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        cat_count = cat_qs.count()
        if cat_total > 0:
            category_data.append({
                'code': code,
                'label': label,
                'total': cat_total,
                'count': cat_count,
            })
    category_data.sort(key=lambda x: x['total'], reverse=True)

    statements = Statement.objects.filter(user=request.user).order_by('-uploaded_at')
    context = {
        'filter_form': filter_form,
        'statements': statements,
        'transactions': transactions,
        'total_spent': total_spent,
        'total_credits': total_credits,
        'net_spending': net_spending,
        'category_data': category_data,
        'transaction_count': transactions.count(),
        'category_choices': CATEGORY_CHOICES,
    }
    return render(request, 'spending/dashboard.html', context)


@login_required
def admin_dashboard(request):
    if not (request.user.is_staff or request.user.is_superuser):
        return redirect('spending:dashboard')

    users = User.objects.all().order_by('-date_joined')
    total_users = users.count()
    total_statements = Statement.objects.count()
    total_transactions = Transaction.objects.count()
    active_users = User.objects.filter(last_login__isnull=False).count()

    context = {
        'users': users,
        'total_users': total_users,
        'total_statements': total_statements,
        'total_transactions': total_transactions,
        'active_users': active_users,
    }
    return render(request, 'spending/admin_dashboard.html', context)


@login_required
def upload_statement(request):
    if request.method == 'POST':
        form = StatementUploadForm(request.POST, request.FILES)
        if form.is_valid():
            statement = form.save(commit=False)
            statement.user = request.user
            statement.save()

            parsed = parse_amex_pdf(statement.file.path)
            count = 0
            for t in parsed:
                category = auto_categorize(t['description'])
                Transaction.objects.create(
                    user=request.user,
                    statement=statement,
                    date=t['date'],
                    description=t['description'],
                    amount=t['amount'],
                    is_credit=t['is_credit'],
                    category='credits_refunds' if t['is_credit'] else category,
                    source=statement.source,
                )
                count += 1

            if count > 0:
                messages.success(request, f'Successfully imported {count} transactions.')
            else:
                messages.warning(request, 'PDF uploaded but no transactions could be parsed. Try adding transactions manually.')
        else:
            messages.error(request, 'Upload failed. Please check the file.')
    return redirect('spending:dashboard')


@login_required
def add_transaction(request):
    if request.method == 'POST':
        form = ManualTransactionForm(request.POST)
        if form.is_valid():
            t = form.save(commit=False)
            t.user = request.user
            t.save()
            messages.success(request, 'Transaction added.')
        else:
            messages.error(request, 'Please fill in all required fields correctly.')
    return redirect('spending:dashboard')


@login_required
def delete_transaction(request, pk):
    t = get_object_or_404(Transaction, pk=pk, user=request.user)
    if request.method == 'POST':
        t.delete()
        messages.success(request, 'Transaction deleted.')
    return redirect('spending:dashboard')


@login_required
def update_category(request, pk):
    t = get_object_or_404(Transaction, pk=pk, user=request.user)
    if request.method == 'POST':
        new_cat = request.POST.get('category')
        valid_cats = [c[0] for c in CATEGORY_CHOICES]
        if new_cat in valid_cats:
            t.category = new_cat
            t.save()
            return JsonResponse({'status': 'ok', 'category': t.get_category_display()})
    return JsonResponse({'status': 'error'}, status=400)


@login_required
def clear_all(request):
    if request.method == 'POST':
        Transaction.objects.filter(user=request.user).delete()
        Statement.objects.filter(user=request.user).delete()
        messages.success(request, 'All data cleared.')
    return redirect('spending:dashboard')

@login_required
def delete_statement(request, pk):
    statement = get_object_or_404(Statement, pk=pk, user=request.user)
    if request.method == 'POST':
        statement.delete()
        messages.success(request, 'Statement and its transactions deleted.')
    return redirect('spending:dashboard')