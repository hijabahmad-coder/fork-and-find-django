from django.db.models import Avg, Count
from django.db.models.functions import Round
from django.shortcuts import render

from .models import Cafeteria, MenuItem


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
    from django.http import HttpResponse
    return HttpResponse('Temporary search page.')


def cafeteria_detail(request, cafe_id):
    from django.http import HttpResponse
    return HttpResponse('Temporary cafeteria page.')


def item_detail(request, item_id):
    from django.http import HttpResponse
    return HttpResponse('Temporary item page.')
