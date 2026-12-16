# WorkPulse

AI-powered startup office management platform built with Django, SQLite3, Pandas/NumPy/Scikit-learn and Chart.js.

## Stack
Python + Django + HTML/CSS/JS + SQLite3. No PostgreSQL/MySQL/Mongo/Firebase/Docker/Redis/Celery/paid APIs.

## Quick Start
See `TUTORIAL.txt` for full step-by-step Windows setup.

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
python manage.py generate_demo_data
python manage.py runserver
```

Visit http://127.0.0.1:8000/ and /admin/.

## Modules
Dashboard, Employee/Profile, Department, Project, Task, Meeting, Attendance, Leave, Help Desk Ticket, Announcement, Notification, Analytics, ML Intelligence (Task Risk Prediction, Workload Prediction, Ticket Classification, AI Workload Advisor).

## Demo Accounts (after running generate_demo_data)
- admin / admin1234 (Django admin superuser)
- manager1 / demo1234 (Manager)
- employee1 / demo1234 (Employee)

## ML Layer
All ML logic lives in `core/ml_service.py`. Uses scikit-learn (LogisticRegression, KMeans, TF-IDF + Naive Bayes) when enough historical data exists, and automatically falls back to rule-based logic otherwise so the app never crashes.
