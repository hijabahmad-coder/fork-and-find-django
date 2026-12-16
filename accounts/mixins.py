from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.http import HttpResponseForbidden
from django.shortcuts import redirect


class RoleRequiredMixin(UserPassesTestMixin):
    required_role = None

    def test_func(self):
        user = self.request.user
        return user.is_authenticated and user.role == self.required_role

    def dispatch(self, request, *args, **kwargs):
        if request.method.lower() not in self.http_method_names:
            return self.http_method_not_allowed(request, *args, **kwargs)
        return super().dispatch(request, *args, **kwargs)

    def handle_no_permission(self):
        if not self.request.user.is_authenticated:
            messages.error(self.request, 'Please log in first.')
            return redirect('login')
        return HttpResponseForbidden(
            '403 Forbidden: you do not have access to this page.'
        )
