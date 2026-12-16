# Phase 4 (authentication aur roles)
Browser `POST /login/` bhejta hai → `config/urls.py` ka `login` route
→ `accounts/views.py` ka `LoginView.post()` → `accounts/forms.py` email trim aur required fields check karta hai
→ `authenticate()` `accounts.models.User` se credentials verify karta hai
→ ghalat login par `templates/accounts/login.html`, jo `templates/base.html` extend karta hai, HTML response deta hai.

PHP: `public/login.php`, `public/signup.php`, `public/logout.php` replace hue.
Farq: Django sessions aur CSRF middleware use hotay hain; password trim nahin hota.

Q: Password trim kyun nahin hota? A: PHP raw password ko verify karta hai.
Q: Pending owner login kar sakta hai? A: Nahin, admin approval tak session nahin milta.
