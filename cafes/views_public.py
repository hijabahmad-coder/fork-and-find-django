from decimal import Decimal

from django.db.models import Avg, Count, F
from django.db.models.functions import Round
from django.http import HttpResponseNotFound
from django.shortcuts import render

from .forms_public import SearchForm
from .models import Cafeteria, MenuItem, Review


def home(request):
    cafeterias = (
        Cafeteria.objects.annotate(
            item_count=Count('items', distinct=True),
            avg_rating=Round(Avg('items__reviews__rating'), 1),
        )
        .order_by('name')
    )

    top_meals = (
        MenuItem.objects.filter(reviews__isnull=False)
        .annotate(
            avg_rating=Round(Avg('reviews__rating'), 1),
            review_count=Count('reviews'),
        )
        .select_related('cafe')
        .order_by('-avg_rating', '-review_count', 'price')[:3]
    )

    popular_id = None
    best_rating = None
    for cafe in cafeterias:
        if cafe.avg_rating is not None and (
            best_rating is None or cafe.avg_rating > best_rating
        ):
            best_rating = cafe.avg_rating
            popular_id = cafe.cafe_id

    return render(request, 'cafes/home.html', {
        'cafes': cafeterias,
        'top_meals': top_meals,
        'popular_id': popular_id,
    })


def search(request):
    form = SearchForm(request.GET)
    form.is_valid()

    q = form.cleaned_data['q']
    max_price = form.cleaned_data['max_price']
    min_rating = form.cleaned_data['min_rating']

    results = (
        MenuItem.objects.select_related('cafe')
        .annotate(
            rating_average=Avg('reviews__rating'),
            avg_rating=Round(Avg('reviews__rating'), 1),
            review_count=Count('reviews'),
        )
    )
    if q:
        results = results.filter(name__icontains=q)
    if max_price is not None and max_price <= Decimal('999999.99'):
        results = results.filter(price__lte=max_price)
    if min_rating is not None:
        results = results.filter(rating_average__gte=min_rating)
    results = list(results.order_by(F('avg_rating').desc(nulls_last=True), 'price'))

    return render(request, 'cafes/search.html', {
        'results': results,
        'q': q,
        'max_price': request.GET.get('max_price', ''),
        'min_rating': request.GET.get('min_rating', ''),
        'rating_options': range(5, 0, -1),
        'total': len(results),
    })


def cafeteria_detail(request, cafe_id):
    cafe = Cafeteria.objects.filter(cafe_id=cafe_id).first()
    if cafe is None:
        return HttpResponseNotFound('Cafeteria not found.')

    items = (
        cafe.items.annotate(
            avg_rating=Round(Avg('reviews__rating'), 1),
            review_count=Count('reviews'),
        )
        .order_by('category', 'name')
    )
    reviews = (
        Review.objects.filter(item__cafe=cafe)
        .select_related('item', 'user')
        .order_by('-date')
    )
    is_student = request.user.is_authenticated and request.user.role == 'student'

    return render(request, 'cafes/cafeteria.html', {
        'cafe': cafe,
        'items': items,
        'reviews': reviews,
        'is_student': is_student,
    })


def item_detail(request, item_id):
    item = (
        MenuItem.objects.select_related('cafe')
        .annotate(
            avg_rating=Round(Avg('reviews__rating'), 1),
            review_count=Count('reviews'),
        )
        .filter(item_id=item_id)
        .first()
    )
    if item is None:
        return HttpResponseNotFound('Meal not found.')

    reviews = (
        item.reviews.select_related('user')
        .order_by('-date')
    )
    is_student = request.user.is_authenticated and request.user.role == 'student'

    return render(request, 'cafes/item.html', {
        'item': item,
        'reviews': reviews,
        'is_student': is_student,
    })
