# Course concepts
## From the course
| Concept | Lecture | Where used |
|---|---|---|
| Models, field options | 03 | `accounts/models.py`, `cafes/models.py` |
| Migrations | 03 | `*/migrations/` |
| ORM create/delete, relationships | 03 | `seed_demo.py`, `cafes/views_admin.py`, `cafes/views_student.py` |
| Static files | 02 | `config/settings.py`, `static/` |
| Media files | 07 | `config/settings.py`, `config/urls.py`, `cafes/uploads.py`, owner forms |
| MVT | 02 | `templates/base.html`, `templates/cafes/home.html`, `cafes/views_public.py` |
| URL routing and path converters | 02 | `config/urls.py` |
| FBVs | 02 | `cafes/views_public.py` |
| templates | 02 | `templates/` |
| inheritance | 02 | `templates/base.html` |
| include | 02 | `templates/includes/brand.html` |
| models | 03 | `accounts/models.py`, `cafes/models.py` |
| migrations | 03 | `*/migrations/` |
| ORM filtering and relationships | 03 | `cafes/views_public.py`, `cafes/models.py` |
| annotate/aggregate | 03 | `cafes/views_public.py` |
| Forms and custom validation | 04 | `cafes/forms_public.py`, `accounts/forms.py`, `cafes/forms_student.py`, `cafes/forms_admin.py` |
| ORM update and delete | 03 | `cafes/views_student.py`, `cafes/views_admin.py` |
| Sessions and authentication | 05 | `accounts/views.py`, `accounts/models.py`, `cafes/views_student.py` |
| Class-based views | 06 | `accounts/views.py`, `cafes/views_student.py`, `cafes/views_admin.py` |
| `UserPassesTestMixin` | 06 | `accounts/mixins.py` |
| CSRF, redirect after POST, messages | 04 | `config/settings.py`, `accounts/views.py`, `cafes/views_student.py`, `cafes/views_admin.py`, `templates/student/`, `templates/admin_panel/` |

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
| Custom template tags | PHP helpers ko templates mein reuse karna | `cafe_extras.py` uploaded/default image aur hours banata hai.<br>Template HTML ko Django safely render karta hai. |
| Media and file URLs | Browser ko uploads dene ke liye | `/uploads/` `MEDIA_ROOT` se map hota hai.<br>`cafes/uploads.py` content check, size limit aur random filename lagata hai. |
| Pillow content check | Fake image extensions reject karne ke liye | File ka naam ya browser MIME trust nahi hota.<br>JPEG, PNG ya WebP format Pillow se verify hota hai. |
| `CSRF_FAILURE_VIEW` | PHP ka exact CSRF error dena | Django ki default error screen replace hoti hai.<br>POST token na ho to PHP jaisa 403 milta hai. |

## Variant 2 (new)
| Concept | Where used |
|---|---|
| TextChoices | `cafes/models.py` |
| Context processor | `cafes/context_processors.py` |
| `select_for_update` | `cafes/views_orders.py` |
| `JsonResponse` + `fetch` | `cafes/views_orders.py`, `templates/orders/my_orders.html` |
