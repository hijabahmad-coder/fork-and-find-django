from django.views import View


class _StubView(View):
    def get(self, request, *args, **kwargs):
        from django.http import HttpResponse
        return HttpResponse('Temporary student page.')

    def post(self, request, *args, **kwargs):
        from django.http import HttpResponse
        return HttpResponse('Temporary student action.')


class MyReviews(_StubView):
    pass


class ReviewForm(_StubView):
    pass


class ReviewSave(_StubView):
    pass


class ReviewDelete(_StubView):
    pass
