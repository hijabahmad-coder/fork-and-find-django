# Fork & Find (Django + MySQL)
Django port of https://github.com/kamer-heap/FORK-and-FIND (commit 9d40c46). Status: Variant 2 (pre-order and cash on pickup), built on Phases 0–7; Phase 8 parity audit pending.

## Setup (Ubuntu / WSL)
```bash
sudo apt install python3-venv python3-dev build-essential pkg-config default-libmysqlclient-dev mysql-server
sudo service mysql start
sudo mysql
```
```sql
CREATE DATABASE fork_and_find_django CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'fork_django'@'localhost' IDENTIFIED BY 'CHANGE_ME';
GRANT ALL PRIVILEGES ON fork_and_find_django.* TO 'fork_django'@'localhost';
GRANT ALL PRIVILEGES ON test_fork_and_find_django.* TO 'fork_django'@'localhost';
```
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp config/local_settings.example.py config/local_settings.py   # edit it
python manage.py check
python manage.py runserver
```

## Database and demo data

```bash
python manage.py migrate
python manage.py seed_demo   # resets the four tables
python manage.py test
```
