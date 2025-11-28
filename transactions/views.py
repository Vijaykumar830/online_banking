from django.shortcuts import render, redirect
from .forms import DepositForm, WithdrawForm, TransferForm
from .models import Transaction
from accounts.models import UserProfile, Bank
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib import messages


@login_required
def deposit(request):
    if request.method == 'POST':
        form = DepositForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user_profile = UserProfile.objects.get(user=request.user)
            transaction.transaction_type = 'credit'  # Use lowercase for consistency
            transaction.details = f"Deposited into account {transaction.user_profile.account_number}"
            transaction.save()

            # Update user's balance
            profile = transaction.user_profile
            profile.balance += transaction.amount
            profile.save()

            # Update bank's total balance
            bank = Bank.get_bank()
            bank.total_balance += transaction.amount
            bank.save()

            messages.success(request, "Deposit successful!")
            return redirect('transaction_history')
    else:
        form = DepositForm()

    return render(request, 'transactions/deposit.html', {'form': form})

@login_required
def withdraw(request):
    if request.method == 'POST':
        form = WithdrawForm(request.POST)
        if form.is_valid():
            transaction = form.save(commit=False)
            transaction.user_profile = UserProfile.objects.get(user=request.user)
            if transaction.amount <= transaction.user_profile.balance:
                transaction.transaction_type = 'debit'  # Use lowercase for consistency
                transaction.details = f"Withdrawn from account {transaction.user_profile.account_number}"
                transaction.save()

                # Update user's balance
                profile = transaction.user_profile
                profile.balance -= transaction.amount
                profile.save()

                # Update bank's total balance
                bank = Bank.get_bank()
                bank.total_balance -= transaction.amount
                bank.save()

                messages.success(request, "Withdrawal successful!")
                return redirect('transaction_history')
            else:
                form.add_error(None, "Insufficient balance.")
    else:
        form = WithdrawForm()

    return render(request, 'transactions/withdraw.html', {'form': form})

@login_required
def transfer(request):
    if request.method == 'POST':
        form = TransferForm(request.POST)
        if form.is_valid():
            recipient_account_number = form.cleaned_data['recipient_account_number']
            recipient_name = form.cleaned_data['recipient_name']
            secret_pin = form.cleaned_data['secret_pin']
            amount = form.cleaned_data['amount']

            try:
                # Get sender profile and try fetching the recipient profile (optional)
                sender_profile = UserProfile.objects.get(user=request.user)
                recipient_profile = UserProfile.objects.filter(account_number=recipient_account_number).first()

                # Additional validation: Check if trying to transfer to own account
                if sender_profile.account_number == recipient_account_number:
                    messages.error(request, 'Cannot transfer to your own account.')
                    return render(request, 'transactions/transfer.html', {'form': form})

                # Validate recipient name matches the account only if the account exists internally
                if recipient_profile and recipient_profile.user.username.lower() != recipient_name.lower():
                    messages.error(request, 'Recipient name does not match the account number.')
                    return render(request, 'transactions/transfer.html', {'form': form})

                # Validate PIN is 1234 (double check in view)
                if secret_pin != '1234':
                    messages.error(request, 'Invalid PIN. Please enter the correct secret PIN (1234).')
                    return render(request, 'transactions/transfer.html', {'form': form})

                # Validate amount is positive
                if amount <= 0:
                    messages.error(request, 'Amount must be greater than zero.')
                    return render(request, 'transactions/transfer.html', {'form': form})

                # Check if sender has sufficient balance
                if sender_profile.balance < amount:
                    messages.error(request, f'Insufficient funds. Your current balance is ${sender_profile.balance}.')
                    return render(request, 'transactions/transfer.html', {'form': form})

                # All validations passed - Process the transfer
                # Deduct from sender balance
                sender_profile.balance -= amount
                sender_profile.save()

                if recipient_profile:
                    # Add to recipient balance for internal transfers
                    recipient_profile.balance += amount
                    recipient_profile.save()

                # Update bank's total balance (no change, just tracking)
                bank = Bank.get_bank()
                bank.update_balance()

                # Create transaction record for sender (recorded in history)
                Transaction.objects.create(
                    user_profile=sender_profile,
                    transaction_type='transfer',
                    amount=amount,
                    recipient_account_number=recipient_account_number,
                    details=f"Transferred ${amount} to {recipient_name} (Account: {recipient_account_number})"
                )

                if recipient_profile:
                    # Create transaction record for recipient (recorded in history)
                    Transaction.objects.create(
                        user_profile=recipient_profile,
                        transaction_type='received',
                        amount=amount,
                        recipient_account_number=sender_profile.account_number,
                        details=f"Received ${amount} from {sender_profile.user.username} (Account: {sender_profile.account_number})"
                    )

                # Show success message
                messages.success(request, f"✅ Transfer successful! ${amount} has been transferred to {recipient_name} (Account: {recipient_account_number}).")
                
                # Redirect to transaction history
                return redirect('transaction_history')

            except UserProfile.DoesNotExist:
                messages.error(request, 'Unable to load your profile. Please contact support.')
            except Exception as e:
                messages.error(request, f'An error occurred: {str(e)}')
        else:
            # Form validation failed - show errors
            messages.error(request, 'Please correct the errors below.')
    else:
        form = TransferForm()

    return render(request, 'transactions/transfer.html', {'form': form})

@login_required
def transaction_history(request):
    user_profile = UserProfile.objects.get(user=request.user)
    transactions = Transaction.objects.filter(user_profile=user_profile).order_by('-timestamp')  # or '-timestamp' if that's the field name
    balance = user_profile.balance  # Get the user's current balance
    return render(request, 'transactions/transaction_history.html', {'transactions': transactions, 'balance': balance})

@login_required
def transaction_success(request):
    return render(request, 'transactions/transaction_success.html')

@login_required
def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect('login')

