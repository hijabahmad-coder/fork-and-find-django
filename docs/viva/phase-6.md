# Phase 6 (owner workspace aur uploads)
Browser `GET /owner/menu/` bhejta hai → `config/urls.py` ka `owner_menu` route
→ `cafes/views_owner.py` ka `MenuList.get()` → `cafes/models.py` ka ORM query
→ `templates/owner/menu.html` → menu browser ko dikh jata hai.

PHP: `public/owner/dashboard.php`, `cafe_edit.php`, `menu*.php`, `reviews.php` replace hue.
Farq: forms Django validation use karte hain; image format Pillow content se check hota hai.

Q: Owner apni cafeteria kaise milti hai? A: `Cafeteria.owner` ko `request.user` se filter karte hain.
Q: Fake `.jpg` kyun reject hoti hai? A: Pillow actual file format check karta hai, extension nahi.
