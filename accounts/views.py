from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from .forms import UserRegistrationForm, UserProfileForm
from .models import UserProfile, Bank
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
import random
from django.contrib import messages  # For showing alert messages


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        profile_form = UserProfileForm(request.POST)
        if form.is_valid() and profile_form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            profile = profile_form.save(commit=False)
            profile.user = user
            profile.account_number = generate_account_number()
            profile.save()
            login(request, user)
            return redirect('profile')
    else:
        form = UserRegistrationForm()
        profile_form = UserProfileForm()
    return render(request, 'accounts/register.html', {'form': form, 'profile_form': profile_form})


def login_view(request):
    # If user is already logged in, redirect them
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('/admin_panel/dashboard/')
        else:
            return redirect('profile')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        if username and password:
            # Authenticate the user
            user = authenticate(request, username=username, password=password)
            
            if user is not None:
                # User is authenticated, log them in
                login(request, user)
                
                # Check if the user is staff
                if user.is_staff:
                    # Redirect to admin panel dashboard
                    return redirect('/admin_panel/dashboard/')
                else:
                    # Check if user has a profile
                    try:
                        UserProfile.objects.get(user=user)
                        return redirect('profile')
                    except UserProfile.DoesNotExist:
                        messages.warning(request, "Please complete your profile registration.")
                        return redirect('register')
            else:
                # Authentication failed
                messages.error(request, "Invalid username or password. Please try again.")
        else:
            messages.error(request, "Please enter both username and password.")
        
        # Create form with POST data for error display
        form = AuthenticationForm(request, data=request.POST)
    else:
        form = AuthenticationForm()
    
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def profile(request):
    profile = get_object_or_404(UserProfile, user=request.user)
    bank = Bank.get_bank()
    return render(request, 'accounts/profile.html', {'profile': profile, 'total_balance': bank.total_balance})


def generate_account_number():
    return str(random.randint(1000000000, 9999999999))




@login_required
def logout_view(request):
    # Log out the current user
    logout(request)
    # Redirect to the login page
    return redirect('login')
