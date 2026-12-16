# Phase 0 (setup)
Request: browser `GET /uploads/<file>.jpg` → `config/urls.py` `static()` → Django ka `serve` view → `uploads/` se file → response.
Is phase mein apna view, form, model ya template nahi hai.
PHP: `config/database.php` ki jagah `settings.py` + `local_settings.py`. Farq: PHP mein Apache file deta tha, yahan runserver.

Q: Static aur media mein farq? A: Static developer ki files, media users ki uploads.
Q: `local_settings.py` git mein kyun nahi? A: Us mein password aur SECRET_KEY hain.
