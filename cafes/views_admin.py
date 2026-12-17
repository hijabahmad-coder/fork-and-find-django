from django.contrib import messages
from django.db import IntegrityError, transaction
from django.db.models import F
from django.shortcuts import redirect, render
from django.views import View

from accounts.mixins import RoleRequiredMixin
from accounts.models import User

from .forms_admin import (
    AdminCafeteriaAddForm,
    AdminCafeteriaAssignmentForm,
    AdminCafeteriaDeleteForm,
    AdminOwnerActionForm,
    AdminReviewDeleteForm,
)
from .models import Cafeteria, MenuItem, Review


class AdminDashboard(RoleRequiredMixin, View):
    required_role = 'admin'

    def get(self, request):
        return render(request, 'admin_panel/dashboard.html', {
            'pending_owners': User.objects.filter(
                role='owner',
                is_approved=False,
                rejection_reason='',
            ).count(),
            'cafes': Cafeteria.objects.count(),
            'items': MenuItem.objects.count(),
            'reviews': Review.objects.count(),
        })


class AdminCafeterias(RoleRequiredMixin, View):
    required_role = 'admin'

    def get(self, request):
        return self.render_page(request, AdminCafeteriaAddForm())

    def post(self, request):
        action = request.POST.get('action', '')

        if action == 'add':
            form = AdminCafeteriaAddForm(request.POST)
            if form.is_valid():
                Cafeteria.objects.create(**form.cleaned_data)
                messages.success(request, 'Cafeteria added.')
                return redirect('admin_cafeterias')
            return self.render_page(request, form)

        if action == 'assign':
            form = AdminCafeteriaAssignmentForm(request.POST)
            if not form.is_valid():
                messages.error(request, form.non_field_errors()[0])
                return redirect('admin_cafeterias')

            cafe_id = form.cleaned_data['cafe_id']
            owner = form.cleaned_data['owner']
            if owner is None:
                Cafeteria.objects.filter(cafe_id=cafe_id).update(owner=None)
                messages.success(request, 'Owner removed from cafeteria.')
            elif not Cafeteria.objects.filter(cafe_id=cafe_id).exists():
                Cafeteria.objects.filter(cafe_id=cafe_id).update(owner=owner)
                messages.success(request, 'Owner assigned.')
            elif Cafeteria.objects.filter(owner=owner).exclude(
                cafe_id=cafe_id,
            ).exists():
                messages.error(
                    request,
                    'That owner already runs another cafeteria.',
                )
            else:
                try:
                    with transaction.atomic():
                        Cafeteria.objects.filter(
                            cafe_id=cafe_id,
                        ).update(owner=owner)
                    messages.success(request, 'Owner assigned.')
                except IntegrityError:
                    if Cafeteria.objects.filter(owner=owner).exclude(
                        cafe_id=cafe_id,
                    ).exists():
                        messages.error(
                            request,
                            'That owner already runs another cafeteria.',
                        )
                    else:
                        raise
            return redirect('admin_cafeterias')

        if action == 'delete':
            form = AdminCafeteriaDeleteForm(request.POST)
            if form.is_valid():
                Cafeteria.objects.filter(
                    cafe_id=form.cleaned_data['cafe_id'],
                ).delete()
                messages.success(request, 'Cafeteria deleted.')
            return redirect('admin_cafeterias')

        return self.get(request)

    def render_page(self, request, form):
        values = {
            field: form.cleaned_data.get(field, '') if form.is_bound else ''
            for field in ('name', 'department', 'location', 'timings')
        }
        return render(request, 'admin_panel/cafeterias.html', {
            'cafes': Cafeteria.objects.select_related('owner').order_by('name'),
            'owners': User.objects.filter(
                role='owner',
                is_approved=True,
            ).order_by('name'),
            'form': form,
            'values': values,
        })


class AdminOwners(RoleRequiredMixin, View):
    required_role = 'admin'

    def get(self, request):
        owners = (
            User.objects.filter(role='owner')
            .annotate(cafe_name=F('cafeteria__name'))
            .order_by('is_approved', 'name')
        )
        return render(request, 'admin_panel/owners.html', {
            'owners': owners.exclude(
                is_approved=False,
                rejection_reason__gt='',
            ),
            'rejected_owners': owners.filter(
                is_approved=False,
                rejection_reason__gt='',
            ),
        })

    def post(self, request):
        form = AdminOwnerActionForm(request.POST)
        if not form.is_valid():
            messages.error(request, next(iter(form.errors.values()))[0])
        elif form.cleaned_data['action'] == 'approve':
            updated = User.objects.filter(
                user_id=form.cleaned_data['user_id'],
                role='owner',
            ).update(is_approved=True, rejection_reason='')
            if updated:
                messages.success(request, 'Owner approved.')
            else:
                messages.error(request, 'Owner account not found.')
        elif form.cleaned_data['action'] == 'reject':
            updated = User.objects.filter(
                user_id=form.cleaned_data['user_id'],
                role='owner',
                is_approved=False,
            ).update(rejection_reason=form.cleaned_data['reason'])
            if updated:
                messages.success(request, 'Owner request rejected.')
            else:
                messages.error(request, 'Only pending owner requests can be rejected.')
        else:
            messages.error(request, 'Invalid request.')
        return redirect('admin_owners')


class AdminReviews(RoleRequiredMixin, View):
    required_role = 'admin'

    def get(self, request):
        reviews = (
            Review.objects.select_related('user', 'item__cafe')
            .order_by('-date')
        )
        return render(request, 'admin_panel/reviews.html', {
            'reviews': reviews,
        })

    def post(self, request):
        form = AdminReviewDeleteForm(request.POST)
        if form.is_valid():
            Review.objects.filter(
                review_id=form.cleaned_data['review_id'],
            ).delete()
            messages.success(request, 'Review deleted.')
        else:
            messages.error(request, 'Invalid request.')
        return redirect('admin_reviews')
