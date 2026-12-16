from io import StringIO

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.http import HttpResponse
from django.test import Client, TestCase, override_settings
from django.urls import path
from django.views import View

from config.urls import urlpatterns as project_urlpatterns
from .mixins import RoleRequiredMixin


User = get_user_model()


class StudentProbeView(RoleRequiredMixin, View):
    required_role = 'student'

    def get(self, request):
        return HttpResponse('student access')


class PostOnlyProbeView(RoleRequiredMixin, View):
    required_role = 'student'
    http_method_names = ['post']

    def post(self, request):
        return HttpResponse('post access')


urlpatterns = project_urlpatterns + [
    path('role-probe/', StudentProbeView.as_view()),
    path('post-only-probe/', PostOnlyProbeView.as_view()),
]


class AuthenticationTests(TestCase):
    def setUp(self):
        call_command('seed_demo', stdout=StringIO())

    def test_all_demo_accounts_login_to_their_role_home(self):
        routes = {
            'admin@forkfind.test': ('Admin@1234', '/admin/'),
            'bilal@forkfind.test': ('Owner@1234', '/owner/'),
            'sara@forkfind.test': ('Owner@1234', '/owner/'),
            'usman@forkfind.test': ('Owner@1234', '/owner/'),
            'ayesha@forkfind.test': ('Student@1234', '/'),
            'hamza@forkfind.test': ('Student@1234', '/'),
        }
        for email, (password, destination) in routes.items():
            self.client.logout()
            response = self.client.post(
                '/login/',
                {'email': email, 'password': password},
            )
            self.assertRedirects(response, destination, fetch_redirect_response=False)

    def test_login_trims_email_but_not_password_and_sets_session_cookie_flags(self):
        User.objects.create_user(
            'space@test.example',
            '  password  ',
            name='Spaced Password',
        )
        response = self.client.post('/login/', {
            'email': '  space@test.example  ',
            'password': '  password  ',
        })

        self.assertRedirects(response, '/', fetch_redirect_response=False)
        cookie = response.cookies['sessionid']
        self.assertTrue(cookie['httponly'])
        self.assertEqual(cookie['samesite'], 'Lax')

    def test_login_errors_and_pending_owner_rejection(self):
        response = self.client.post('/login/', {'email': '', 'password': ''})
        self.assertContains(response, 'Email and password are required.')

        response = self.client.post('/login/', {
            'email': 'missing@test.example',
            'password': 'incorrect',
        })
        self.assertContains(response, 'Invalid email or password.')

        response = self.client.post('/login/', {
            'email': 'pending@forkfind.test',
            'password': 'Owner@1234',
        })
        self.assertContains(
            response,
            'Your owner account is waiting for admin approval.',
        )
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_signup_validation_order_and_duplicate_email_check(self):
        response = self.client.post('/signup/', {
            'name': 'bad name!',
            'email': 'admin@forkfind.test',
            'password': 'short',
            'confirm_password': 'different',
            'role': 'admin',
        })
        errors = list(response.context['form'].non_field_errors())
        self.assertEqual(errors, [
            'Enter a valid name using letters, spaces, apostrophes, hyphens or periods (max 100 characters).',
            'Password must be at least 8 characters.',
            'Passwords do not match.',
            'Invalid role.',
        ])

        response = self.client.post('/signup/', {
            'name': 'Valid Name',
            'email': 'admin@forkfind.test',
            'password': 'password',
            'confirm_password': 'password',
            'role': 'student',
        })
        self.assertEqual(
            list(response.context['form'].non_field_errors()),
            ['That email is already registered.'],
        )

    def test_signup_name_email_and_utf8_password_limits(self):
        response = self.client.post('/signup/', {
            'name': 'N' * 101,
            'email': 'not-an-email',
            'password': 'ééé',
            'confirm_password': 'ééé',
            'role': 'student',
        })
        self.assertEqual(list(response.context['form'].non_field_errors()), [
            'Enter a valid name using letters, spaces, apostrophes, hyphens or periods (max 100 characters).',
            'Enter a valid email address.',
            'Password must be at least 8 characters.',
        ])

        long_email = '{}@{}.{}'.format('x' * 64, 'a' * 63, 'b' * 22)
        self.assertEqual(len(long_email), 151)
        response = self.client.post('/signup/', {
            'name': 'Valid Name',
            'email': long_email,
            'password': 'éééé',
            'confirm_password': 'éééé',
            'role': 'student',
        })
        self.assertEqual(
            list(response.context['form'].non_field_errors()),
            ['Enter a valid email address.'],
        )

    def test_signup_creates_student_and_pending_owner_with_distinct_messages(self):
        student = {
            'name': "Élodie O'Neil",
            'email': 'new-student@test.example',
            'password': 'éééé',
            'confirm_password': 'éééé',
            'role': 'student',
        }
        response = self.client.post('/signup/', student, follow=True)
        self.assertContains(response, 'Account created. You can log in now.')
        created_student = User.objects.get(email=student['email'])
        self.assertEqual(created_student.role, 'student')
        self.assertTrue(created_student.is_approved)
        self.assertTrue(created_student.check_password(student['password']))

        owner = {
            'name': 'New Owner',
            'email': 'new-owner@test.example',
            'password': 'password',
            'confirm_password': 'password',
            'role': 'owner',
        }
        response = self.client.post('/signup/', owner, follow=True)
        self.assertContains(
            response,
            'Account created. An admin must approve it before you can log in.',
        )
        created_owner = User.objects.get(email=owner['email'])
        self.assertEqual(created_owner.role, 'owner')
        self.assertFalse(created_owner.is_approved)

    def test_logged_in_users_are_redirected_from_login_and_signup(self):
        cases = [
            ('admin@forkfind.test', '/admin/'),
            ('bilal@forkfind.test', '/owner/'),
            ('ayesha@forkfind.test', '/'),
        ]
        for email, destination in cases:
            self.client.logout()
            self.client.force_login(User.objects.get(email=email))
            for url in ('/login/', '/signup/'):
                response = self.client.get(url)
                self.assertRedirects(
                    response,
                    destination,
                    fetch_redirect_response=False,
                )

    def test_auth_templates_keep_password_toggle_and_role_navigation(self):
        self.client.logout()
        login_page = self.client.get('/login/')
        signup_page = self.client.get('/signup/')
        self.assertContains(login_page, 'class="pw-toggle" hidden')
        self.assertContains(signup_page, 'class="pw-toggle" hidden')
        self.assertContains(signup_page, 'Use at least 8 characters.')

        nav_cases = [
            ('admin@forkfind.test', 'Admin'),
            ('bilal@forkfind.test', 'My cafeteria'),
            ('ayesha@forkfind.test', 'Ayesha'),
        ]
        for email, expected in nav_cases:
            self.client.logout()
            self.client.force_login(User.objects.get(email=email))
            response = self.client.get('/')
            self.assertContains(response, expected)


@override_settings(ROOT_URLCONF='accounts.test_auth')
class RoleMixinTests(TestCase):
    def test_guest_is_redirected_with_login_message(self):
        response = self.client.get('/role-probe/')
        self.assertRedirects(
            response,
            '/login/',
            fetch_redirect_response=False,
        )
        self.assertEqual(
            [message.message for message in messages.get_messages(response.wsgi_request)],
            ['Please log in first.'],
        )

    def test_wrong_role_gets_exact_forbidden_response(self):
        owner = User.objects.create_user(
            'owner@test.example',
            'password',
            name='Owner',
            role='owner',
        )
        self.client.force_login(owner)
        response = self.client.get('/role-probe/')
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.content.decode(),
            '403 Forbidden: you do not have access to this page.',
        )

    def test_post_only_method_is_checked_before_guest_authorization(self):
        response = self.client.get('/post-only-probe/')
        self.assertEqual(response.status_code, 405)


class LogoutTests(TestCase):
    def test_logout_is_post_only_and_csrf_is_required(self):
        self.assertEqual(self.client.get('/logout/').status_code, 405)

        csrf_client = Client(enforce_csrf_checks=True)
        response = csrf_client.post('/logout/')
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.content.decode(),
            '403 Forbidden: invalid or missing security token. Go back, reload the page and try again.',
        )

    def test_post_logout_clears_session_and_shows_message(self):
        user = User.objects.create_user(
            'logout@test.example',
            'password',
            name='Logout User',
        )
        self.client.force_login(user)
        response = self.client.post('/logout/', follow=True)
        self.assertContains(response, 'You have been logged out.')
        self.assertNotIn('_auth_user_id', self.client.session)
