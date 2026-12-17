"""Reset the four tables and load the same data as database/sample_data.php."""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from cafes.models import Cafeteria, MenuItem, Order, Review

# (name, email, password, role, is_approved) -> user_id 1..7
USERS = [
    ('Admin', 'admin@forkfind.test', 'Admin@1234', 'admin', True),
    ('Bilal (owner)', 'bilal@forkfind.test', 'Owner@1234', 'owner', True),
    ('Sara (owner)', 'sara@forkfind.test', 'Owner@1234', 'owner', True),
    ('Usman (owner)', 'usman@forkfind.test', 'Owner@1234', 'owner', True),
    ('Newowner', 'pending@forkfind.test', 'Owner@1234', 'owner', False),
    ('Ayesha', 'ayesha@forkfind.test', 'Student@1234', 'student', True),
    ('Hamza', 'hamza@forkfind.test', 'Student@1234', 'student', True),
]
# (name, department, location, timings, days, owner_id)
CAFES = [
    ('Biryani Point', 'Computer Science', 'CS Block, Ground Floor', '8:00 AM - 5:00 PM', 'Monday-Friday', 2),
    ('Dragon Wok', 'Management Sciences', 'Business Block, 1st Floor', '9:00 AM - 4:00 PM', 'Monday-Saturday', 3),
    ('Chai Adda', 'Mathematics', 'Math Dept Lawn', '8:00 AM - 6:00 PM', 'Monday-Sunday', 4),
    ('Green Bites', 'Botany', 'Botany Garden', '9:00 AM - 3:00 PM', 'Saturday-Sunday', None),
]
# (cafe_id, name, price, category, image, available)
ITEMS = [
    (1, 'Chicken Biryani', 250, 'Rice', '4a18594531bcc9a43a95838b.jpg', True),
    (1, 'Beef Pulao', 300, 'Rice', 'a84baa191e68d255ad52757e.webp', True),
    (1, 'Raita', 40, 'Sides', 'b216e00b86bf24c1e44a11e1.jpg', True),
    (2, 'Chicken Chowmein', 280, 'Chinese', '90fe5b7a11e52c723ab3370d.jpg', True),
    (2, 'Chicken Biryani', 320, 'Rice', 'b31f1bf222fadf265837a17f.jpg', True),
    (2, 'Fried Rice', 240, 'Chinese', '47e27ba45b6365a36ae7fd43.jpg', False),
    (3, 'Doodh Patti Chai', 60, 'Drinks', '8b03da0b5852dc516fc7995e.webp', True),
    (3, 'Paratha Roll', 180, 'Snacks', '5c02978f015a304859fe327c.jpg', True),
    (3, 'Samosa', 30, 'Snacks', 'c3ef12459b334a8e368fb065.jpg', True),
    (4, 'Fruit Chaat', 150, 'Healthy', None, True),
]
# (item_id, user_id, rating, comment)
REVIEWS = [
    (1, 6, 5, 'Best biryani on campus, great portion.'),
    (1, 7, 4, 'Very good, a bit spicy.'),
    (5, 6, 3, 'Okay but pricey.'),
    (4, 7, 5, 'Proper chowmein, loved it.'),
    (7, 6, 5, 'Perfect chai.'),
    (8, 7, 4, 'Filling and cheap.'),
]


class Command(BaseCommand):
    help = 'Reset the four tables and load the demo data.'

    @transaction.atomic
    def handle(self, *args, **options):
        for model in (Order, Review, MenuItem, Cafeteria, User):
            model.objects.all().delete()

        for pk, (name, email, password, role, approved) in enumerate(USERS, 1):
            User.objects.create_user(email, password, user_id=pk, name=name,
                                     role=role, is_approved=approved)
        for pk, (name, department, location, timings, days, owner) in enumerate(CAFES, 1):
            Cafeteria.objects.create(cafe_id=pk, name=name, department=department,
                                     location=location, timings=timings,
                                     days=days, owner_id=owner)
        for pk, (cafe, name, price, category, image, available) in enumerate(ITEMS, 1):
            MenuItem.objects.create(item_id=pk, cafe_id=cafe, name=name, price=price,
                                    category=category, image=image, available=available)
        # One timestamp for all rows, like the single INSERT in PHP
        now = timezone.now().replace(microsecond=0)
        for pk, (item, user, rating, comment) in enumerate(REVIEWS, 1):
            Review.objects.create(review_id=pk, item_id=item, user_id=user,
                                  rating=rating, comment=comment, date=now)

        self.stdout.write(self.style.SUCCESS('Demo data loaded.'))
