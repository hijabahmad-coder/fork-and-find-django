from django.contrib import messages
from django.http import HttpResponseBadRequest, HttpResponseNotFound
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views import View

from accounts.mixins import RoleRequiredMixin

from .forms_student import ReviewDeleteForm, ReviewSaveForm
from .models import MenuItem, Order, Review


def can_review(user, item):
    """Old review can be edited; a new one needs a picked-up order."""
    return (Review.objects.filter(user=user, item=item).exists()
            or Order.objects.filter(student=user, status=Order.Status.PICKED_UP,
                                    lines__item=item).exists())


class StudentView(RoleRequiredMixin):
    required_role = 'student'


class MyReviews(StudentView, View):
    def get(self, request):
        reviews = (
            Review.objects.filter(user=request.user)
            .select_related('item__cafe')
            .order_by('-date', '-review_id')
        )
        return render(request, 'student/my_reviews.html', {
            'reviews': reviews,
        })


class ReviewForm(StudentView, View):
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


class ReviewSave(StudentView, View):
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

        if not can_review(request.user, item):
            messages.error(request, 'You can review a meal after picking up an order.')
            return redirect('item_detail', item_id=item.item_id)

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


class ReviewDelete(StudentView, View):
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
