from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.middleware.csrf import get_token
from .forms import SignUpForm, LoginForm


def get_redirect(user):
    if user.is_staff or user.is_superuser:
        return '/admin-dashboard/'
    return '/spending/'


def signup_view(request):
    get_token(request)
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('accounts:login')
    else:
        form = SignUpForm()
    return render(request, 'accounts/signup.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_redirect(request.user))
    get_token(request)
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect(get_redirect(user))
    else:
        form = LoginForm(request)
    return render(request, 'accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('accounts:login')
