# Phase 7 (admin pages)
Browser `POST /admin/owners/` bhejta hai → `config/urls.py` ka `admin_owners` route
→ `cafes/views_admin.py` ka `AdminOwners.post()` → `AdminOwnerActionForm` request validate karta hai
→ `accounts.models.User` par ORM approval/rejection reason update hota hai → `admin_owners` redirect
→ `templates/admin_panel/owners.html` aglay GET par naya status dikhata hai.

PHP: `public/admin/dashboard.php`, `cafeterias.php`, `owners.php`, `reviews.php` replace hue.
Farq: forms, Django messages aur ORM use hote hain; rejected owner ka record reason ke saath rehta hai, aur login block hota hai.

Q: Pending owners pehle kyun dikhte hain? A: `is_approved` ascending order mein hota hai.
Q: Rejection reason kahan dikhta hai? A: Admin owner page aur blocked login message mein.
Q: Rejection ke baad record rehta hai? A: Haan, admin use baad mein approve kar sakta hai.
