from django import forms
from .models import Transaction

class DepositForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['amount']
        labels = {
            'amount': 'Deposit Amount',
        }

class WithdrawForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ['amount']
        labels = {
            'amount': 'Withdrawal Amount',
        }

class TransferForm(forms.Form):
    recipient_account_number = forms.CharField(
        max_length=10,
        min_length=10,
        label="Recipient's Account Number"
    )
    recipient_name = forms.CharField(max_length=150, label="Recipient's Name")
    secret_pin = forms.CharField(max_length=4, min_length=4, label="Secret PIN", widget=forms.PasswordInput)
    amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0.01, label="Amount to Transfer")
    
    def clean_recipient_account_number(self):
        """Validate that the account number is a 10-digit numeric string"""
        account_number = (self.cleaned_data.get('recipient_account_number') or '').strip()
        if account_number:
            if not account_number.isdigit() or len(account_number) != 10:
                raise forms.ValidationError("Account number must be exactly 10 digits.")
        return account_number
    
    def clean_secret_pin(self):
        """Validate that the PIN is exactly 1234"""
        pin = self.cleaned_data.get('secret_pin')
        if pin and pin != '1234':
            raise forms.ValidationError("Invalid PIN. Please enter the correct secret PIN (1234).")
        return pin
    
    def clean_amount(self):
        """Validate that the amount is greater than zero"""
        amount = self.cleaned_data.get('amount')
        if amount and amount <= 0:
            raise forms.ValidationError("Amount must be greater than zero.")
        return amount
    
