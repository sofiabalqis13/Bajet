# Spendly — Personal Spending Tracker
A Django web app to upload bank statements and track your spending by category.

## Features
- Upload PDF bank statements (American Express format)
- Auto-categorize transactions (Food, Shopping, Transport, etc.)
- Spending Summary: Total Spent, Credits, Net Spending
- Category breakdown cards
- Filter by date range and category
- Add transactions manually
- Edit category per transaction inline
- Admin panel via /admin/

---

## Setup on PythonAnywhere

### 1. Install dependencies
```bash
pip install django pillow pdfplumber --user
```

### 2. Upload or clone the project
Upload the `spendtracker/` folder to your PythonAnywhere home directory.

### 3. Set up the database
```bash
cd ~/spendtracker
python manage.py migrate
```

### 4. Create admin superuser
```bash
python manage.py createsuperuser
```
Follow the prompts to set username and password.

### 5. Collect static files
```bash
python manage.py collectstatic
```

### 6. Configure PythonAnywhere Web App
- Go to Web tab → Add new web app → Manual configuration → Python 3.10+
- **Source code:** `/home/<yourusername>/spendtracker`
- **WSGI file:** Edit to point to your app:

```python
import os, sys
path = '/home/<yourusername>/spendtracker'
if path not in sys.path:
    sys.path.insert(0, path)
os.environ['DJANGO_SETTINGS_MODULE'] = 'core.settings'
from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

- **Static files:**
  - URL: `/static/`  →  Directory: `/home/<yourusername>/spendtracker/staticfiles`
  - URL: `/media/`   →  Directory: `/home/<yourusername>/spendtracker/media`

### 7. Update settings.py for production
In `core/settings.py`:
```python
DEBUG = False
ALLOWED_HOSTS = ['<yourusername>.pythonanywhere.com']
```

### 8. Reload and visit your site!
Go to `https://<yourusername>.pythonanywhere.com`

---

## Local Development
```bash
cd spendtracker
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```
Visit: http://127.0.0.1:8000

Admin panel: http://127.0.0.1:8000/admin/
