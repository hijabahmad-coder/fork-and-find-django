from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from django.views import View

from .forms import LoginForm, SignupForm
from .models import User


def home_for_role(role):
    if role == 'admin':
        return 'admin_dashboard'
    if role == 'owner':
        return 'owner_dashboard'
    return 'home'


class GuestOnlyMixin:
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect(home_for_role(request.user.role))
        return super().dispatch(request, *args, **kwargs)


class LoginView(GuestOnlyMixin, View):
    def get(self, request):
        return render(request, 'accounts/login.html', {
            'form': LoginForm(),
            'email': '',
        })

    def post(self, request):
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
            )
            if user is None:
                form.add_error(None, 'Invalid email or password.')
            elif user.role == 'owner' and not user.is_approved:
                if user.rejection_reason:
                    form.add_error(
                        None,
                        'Your owner account was rejected. Reason: {}'.format(
                            user.rejection_reason,
                        ),
                    )
                else:
                    form.add_error(
                        None,
                        'Your owner account is waiting for admin approval.',
                    )
            else:
                login(request, user)
                return redirect(home_for_role(user.role))

        return render(request, 'accounts/login.html', {
            'form': form,
            'email': form.cleaned_data.get('email', ''),
        })


class SignupView(GuestOnlyMixin, View):
    def get(self, request):
        return render(request, 'accounts/signup.html', {
            'form': SignupForm(initial={'role': 'student'}),
            'name': '',
            'email': '',
            'role': 'student',
        })

    def post(self, request):
        data = request.POST.copy()
        data.setdefault('role', 'student')
        form = SignupForm(data)
        if form.is_valid():
            role = form.cleaned_data['role']
            user = User(
                name=form.cleaned_data['name'],
                email=form.cleaned_data['email'],
                role=role,
                is_approved=(role == 'student'),
            )
            user.set_password(form.cleaned_data['password'])
            user.save()
            if role == 'owner':
                messages.success(
                    request,
                    'Account created. An admin must approve it before you can log in.',
                )
            else:
                messages.success(request, 'Account created. You can log in now.')
            return redirect('login')

        return render(request, 'accounts/signup.html', {
            'form': form,
            'name': form.cleaned_data.get('name', ''),
            'email': form.cleaned_data.get('email', ''),
            'role': form.cleaned_data.get('role', 'student'),
        })


class LogoutView(View):
    http_method_names = ['post']

    def post(self, request):
        logout(request)
        messages.success(request, 'You have been logged out.')
        return redirect('login')


def csrf_failure(request, reason=''):
    return HttpResponseForbidden(
        '403 Forbidden: invalid or missing security token. Go back, reload the page and try again.'
    )
