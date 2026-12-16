# Phase 3 (search, cafeteria aur meal pages)
Browser `GET /search/?q=chai` bhejta hai → `config/urls.py` ka `search` URL
→ `cafes/views_public.py` ka `search()` → `cafes/forms_public.py` ka `SearchForm`
→ `MenuItem` aur `Review` par ORM filters/averages → `templates/cafes/search.html`
→ `templates/base.html` extend hota hai → HTML response browser ko milta hai.

PHP: `public/search.php`, `public/cafeteria.php`, `public/item.php` replace hue.
Farq: Django ORM/Form use hote hain; invalid filters ignore hote hain, value form mein rehti hai.

Q: `Avg` filter se pehle kyun? A: Minimum rating unrounded average par lagti hai.
Q: Unknown meal par kya hota hai? A: 404 response PHP ka `Meal not found.` text deta hai.
