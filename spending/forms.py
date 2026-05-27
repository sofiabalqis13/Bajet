from django import forms
from .models import Transaction, Statement, CATEGORY_CHOICES, SOURCE_CHOICES


class StatementUploadForm(forms.ModelForm):
    class Meta:
        model = Statement
        fields = ['file', 'source']
        widgets = {
            'source': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.FileInput(attrs={'class': 'file-input', 'accept': '.pdf,.jpg,.jpeg,.png,.bmp,.tiff,.webp'}),
        }


class TransactionFilterForm(forms.Form):
    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}))
    category = forms.ChoiceField(
        required=False,
        choices=[('', 'All')] + list(CATEGORY_CHOICES),
        widget=forms.Select(attrs={'class': 'form-select'})
    )


class ManualTransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['date', 'description', 'amount', 'category', 'source', 'is_credit']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-input'}),
            'description': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'e.g. Starbucks Coffee'}),
            'amount': forms.NumberInput(attrs={'class': 'form-input', 'step': '0.01', 'placeholder': '0.00'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'source': forms.Select(attrs={'class': 'form-select'}),
            'is_credit': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }


class TransactionCategoryForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['category']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select-inline'}),
        }
