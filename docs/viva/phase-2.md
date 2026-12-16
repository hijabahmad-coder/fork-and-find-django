# Phase 2 (base layout aur home)
Browser `/` request karta hai → `config/urls.py` mein `home` view milta hai
→ `cafes/views_public.py` `home()` `Cafeteria` aur `MenuItem` ko annotate karta hai
→ MySQL se counts aur averages aate hain → `templates/cafes/home.html`
→ `templates/base.html` aur `includes/brand.html` render hote hain → HTML response.

PHP: `public/index.php` aur `includes/header.php/footer.php/brand.php` replace hue.
Farq: Django URLs aur template tags use hue; temporary stubs baaki phases ke liye hain.

Q: `Count` aur `Avg` mein farq kya hai? A: `Count` items ya reviews ginti hai, `Avg` rating ka mean.
Q: `Popular` tie par selection? A: Cafes name order ki basis par pehla sab se uncha average rehta hai.
