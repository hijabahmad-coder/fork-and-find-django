# Phase 1 (models aur seed)
Is phase mein web page nahi, is liye request ki jagah command ka trace:
`python manage.py seed_demo` → `cafes/management/commands/seed_demo.py` `Command.handle()`
→ `Review`, `MenuItem`, `Cafeteria`, `User` rows delete → `UserManager.create_user()` (`set_password`)
→ `objects.create()` → MySQL tables. Response: "Demo data loaded."

PHP: `schema.sql` → models + migrations; `sample_data.php` → `seed_demo`.
Farq: hash `password_hash()` ki jagah Django banata hai; CASCADE database ki jagah Django karta hai.

Q: `null` aur `blank` mein farq? A: `null` database ke liye, `blank` form validation ke liye.
Q: Password plain save hota hai? A: Nahi, `set_password` salted hash save karta hai.
