from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from accounts.mixins import RoleRequiredMixin

from .forms_student import ReviewDeleteForm, ReviewInputForm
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
        item = get_object_or_404(MenuItem.objects.select_related('cafe'), pk=item_id)
        review = Review.objects.filter(item=item, user=request.user).first()
        initial = {'item': item}
        if review is not None:
            initial.update(rating=str(review.rating), comment=review.comment)

        form = ReviewInputForm(initial=initial)
        return render(request, 'student/review_form.html', {
            'item': item,
            'form': form,
            'review': review,
            'comment_length': len(form['comment'].value() or ''),
        })


class ReviewSave(StudentView, View):
    http_method_names = ['post', 'options']

    def post(self, request):
        form = ReviewInputForm(request.POST)
        if not form.is_valid():
            messages.error(
                request,
                'Review not saved. Select a meal and rating, and keep the comment within 500 characters.',
            )
            return redirect('home')

        item = form.cleaned_data['item']
        if not can_review(request.user, item):
            messages.error(request, 'You can review a meal after picking up an order.')
            return redirect('item_detail', item_id=item.item_id)

        _, created = Review.objects.update_or_create(
            item=item,
            user=request.user,
            defaults={
                'rating': form.cleaned_data['rating'],
                'comment': form.cleaned_data['comment'],
            },
        )
        if created:
            messages.success(request, 'Review submitted.')
        else:
            messages.success(request, 'Review updated.')
        return redirect('cafeteria_detail', cafe_id=item.cafe_id)


class ReviewDelete(StudentView, View):
    http_method_names = ['post', 'options']

    def post(self, request):
        form = ReviewDeleteForm(request.POST)
        if not form.is_valid():
            messages.error(request, 'Invalid review request.')
            return redirect('student_reviews')

        deleted, _ = Review.objects.filter(
            item_id=form.cleaned_data['item_id'],
            user=request.user,
        ).delete()
        if deleted:
            messages.success(request, 'Review deleted.')
        else:
            messages.error(request, 'Review not found.')
        return redirect('student_reviews')
