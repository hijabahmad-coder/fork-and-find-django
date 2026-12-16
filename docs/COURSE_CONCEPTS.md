# Course concepts
## From the course
| Concept | Lecture | Where used |
|---|---|---|
| Models, field options | 03 | `accounts/models.py`, `cafes/models.py` |
| Migrations | 03 | `*/migrations/` |
| ORM create/delete, relationships | 03 | `seed_demo.py` |
| Static files | 02 | `config/settings.py`, `static/` |
| Media files | 07 | `config/settings.py`, `config/urls.py`, `uploads/` |

## Beyond the course
| Concept | Why needed | Roman Urdu |
|---|---|---|
| MySQL setup | Course SQLite use karta hai | MySQL alag server hai.<br>Django `mysqlclient` se connect hota hai. |
| `local_settings.py` | Secrets git se bahar | Password is file mein rehta hai.<br>Git sirf example file commit karta hai. |
| Custom user model | Email login, `role` column | `AbstractBaseUser` se apna `Users` table.<br>Pehli migration se pehle set karna zaroori hai. |
| `db_table` / `db_column` | PHP schema ke same names | Django ke default names badalte hain.<br>Python mein `owner`, table mein `owner_id`. |
| `db_default` | Default database mein bhi ho | `default` Python lagata hai.<br>`db_default` MySQL lagata hai. |
| Unique / Check constraints | Data database level par safe | Ghalat row MySQL khud reject karta hai.<br>`IntegrityError` aata hai. |
| Management command | Demo data reset | `manage.py seed_demo` apni command hai.<br>`atomic` se sab ya kuch nahi. |
| Automated tests | Checks dobara chalane ke liye | `TestCase` alag test database banata hai.<br>Asal data safe rehta hai. |
