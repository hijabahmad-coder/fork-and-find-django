# Known issues (copied from PHP, not fixed)
- Seed `days` use a plain hyphen, dropdown uses an en dash: edit page does not preselect; saving clears days.
- Item page shows "(1 reviews)".
- PHP cafeteria edit and admin add allow 150 characters on 100-character columns (name, department, timings). Phase 7 intentionally validates admin-add fields against the schema (100/100/150/100) instead of reproducing the PHP insert failure; the owner-edit mismatch remains.
- Admin actions may show success for a valid positive ID that matches no row; this preserves PHP's lack of affected-row checks.
- Django retains rejected owner requests with the admin-provided reason and blocks their login; the PHP reference deletes pending owners when rejected.

## Database differences from schema.sql (`SHOW CREATE TABLE`, MySQL 8.0.46)
- Foreign keys have no `ON DELETE` clause; Django does CASCADE / SET NULL in Python.
- Foreign key constraint names are Django-generated; `Reviews.user_id` index name too.
- Primary and foreign keys are signed `int` (PHP: `INT UNSIGNED`).
- `role` is `varchar(7)` + CHECK `chk_role` (PHP: `ENUM`).
- `rating` is `smallint unsigned` (PHP: `tinyint unsigned`), with an extra `Reviews_chk_1` (>= 0).
- `date` is `datetime(6)` default `now(6)` (PHP: `datetime`, `CURRENT_TIMESTAMP`).
- Column order differs in `Menu_Items` and `Reviews` (foreign key columns come last).
- Extra Django tables: `auth_*`, `django_content_type`, `django_migrations`, `django_session`.
