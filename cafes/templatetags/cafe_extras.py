from django.template import Library


register = Library()


@register.simple_tag
def cafe_image(cafe):
    if cafe.image:
        return '/uploads/' + cafe.image.name
    defaults = ['cafe-central.png', 'cafe-engineering.png', 'cafe-garden.png']
    return '/static/img/' + defaults[(cafe.cafe_id - 1) % 3]


@register.simple_tag
def meal_image(item):
    if item.image:
        return '/uploads/' + item.image.name
    return '/static/img/placeholder-meal.svg'


@register.simple_tag
def cafe_hours(cafe):
    days = (cafe.days or '').strip()
    return days + ' · ' + cafe.timings if days else cafe.timings


@register.filter
def stars(rating):
    rating = max(0, min(5, int(rating)))
    return '★' * rating + '☆' * (5 - rating)
