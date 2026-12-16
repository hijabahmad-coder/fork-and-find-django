# Phase 7 (admin pages)
Browser `POST /admin/owners/` bhejta hai → `config/urls.py` ka `admin_owners` route
→ `cafes/views_admin.py` ka `AdminOwners.post()` → `AdminOwnerActionForm` request validate karta hai
→ `accounts.models.User` par ORM approval update hoti hai → `admin_owners` redirect
→ `templates/admin_panel/owners.html` aglay GET par naya status dikhata hai.

PHP: `public/admin/dashboard.php`, `cafeterias.php`, `owners.php`, `reviews.php` replace hue.
Farq: forms, Django messages aur ORM use hote hain; menu/review deletes cascade karte hain.

Q: Pending owners pehle kyun dikhte hain? A: `is_approved` ascending order mein hota hai.
Q: Kya reject approved owner ko delete karta hai? A: Nahin, sirf pending owner delete hota hai.
