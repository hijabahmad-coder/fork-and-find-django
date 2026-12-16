from django.contrib import messages
from django.http import HttpResponseBadRequest, HttpResponseNotFound
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views import View

from accounts.mixins import RoleRequiredMixin

from .forms_student import ReviewDeleteForm, ReviewSaveForm
from .models import MenuItem, Review


class MyReviews(RoleRequiredMixin, View):
    required_role = 'student'

    def get(self, request):
        reviews = (
            Review.objects.filter(user=request.user)
            .select_related('item__cafe')
            .order_by('-date')
        )
        return render(request, 'student/my_reviews.html', {
            'reviews': reviews,
        })


class ReviewForm(RoleRequiredMixin, View):
    required_role = 'student'

    def get(self, request, item_id):
        item = (
            MenuItem.objects.select_related('cafe')
            .filter(item_id=item_id)
            .first()
        )
        if item is None:
            return HttpResponseNotFound('Meal not found.')

        review = Review.objects.filter(
            item=item,
            user=request.user,
        ).first()
        form = ReviewSaveForm(initial={
            'item_id': item.item_id,
            'rating': review.rating if review else None,
            'comment': review.comment if review else '',
        })
        return render(request, 'student/review_form.html', {
            'item': item,
            'review': review,
            'form': form,
            'star_values': range(5, 0, -1),
        })


class ReviewSave(RoleRequiredMixin, View):
    required_role = 'student'
    http_method_names = ['post', 'options']

    def post(self, request):
        form = ReviewSaveForm(request.POST)
        if not form.is_valid():
            messages.error(
                request,
                'Invalid review. Choose a rating from 1 to 5.',
            )
            return redirect('home')

        item = (
            MenuItem.objects.select_related('cafe')
            .filter(item_id=form.cleaned_data['item_id'])
            .first()
        )
        if item is None:
            messages.error(request, 'That menu item does not exist.')
            return redirect('home')

        Review.objects.update_or_create(
            item=item,
            user=request.user,
            defaults={
                'rating': form.cleaned_data['rating'],
                'comment': form.cleaned_data['comment'],
                'date': timezone.now(),
            },
        )
        messages.success(request, 'Thanks! Your review was saved.')
        return redirect('cafeteria_detail', cafe_id=item.cafe_id)


class ReviewDelete(RoleRequiredMixin, View):
    required_role = 'student'
    http_method_names = ['post', 'options']

    def post(self, request):
        form = ReviewDeleteForm(request.POST)
        if not form.is_valid():
            return HttpResponseBadRequest('Bad request.')

        item = MenuItem.objects.filter(
            item_id=form.cleaned_data['item_id'],
        ).first()
        if item is None:
            messages.error(request, 'That menu item does not exist.')
            return redirect('home')

        deleted, _ = Review.objects.filter(
            item=item,
            user=request.user,
        ).delete()
        if deleted:
            messages.success(request, 'Your review was deleted.')
        else:
            messages.error(request, 'You have no review on this item.')
        return redirect('student_reviews')
