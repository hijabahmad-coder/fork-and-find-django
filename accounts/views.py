from django.views import View


class LoginView(View):
    def get(self, request):
        from django.http import HttpResponse
        return HttpResponse('Temporary login page.')

    def post(self, request):
        from django.http import HttpResponse
        return HttpResponse('Temporary login page.')


class SignupView(View):
    def get(self, request):
        from django.http import HttpResponse
        return HttpResponse('Temporary signup page.')

    def post(self, request):
        from django.http import HttpResponse
        return HttpResponse('Temporary signup page.')


class LogoutView(View):
    def post(self, request):
        from django.http import HttpResponse
        return HttpResponse('Temporary logout action.')
