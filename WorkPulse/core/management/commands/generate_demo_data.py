import datetime
import random

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from core.models import (
    Announcement, Attendance, Department, Leave, Meeting, Profile, Project,
    Task, Ticket,
)

FIRST_NAMES = ["Aarav", "Isha", "Rohan", "Neha", "Karan", "Priya", "Aditya", "Sara", "Vikram", "Meera"]
LAST_NAMES = ["Sharma", "Patel", "Gupta", "Nair", "Reddy", "Singh", "Iyer", "Das", "Kapoor", "Verma"]
DEPARTMENTS = ["Engineering", "Product", "Design", "Sales", "HR", "Finance"]
TICKET_SUBJECTS = [
    ("Cannot access VPN", "IT"), ("Laptop screen flickering", "IT"), ("Need password reset", "IT"),
    ("Leave policy clarification", "HR"), ("Payroll discrepancy", "FINANCE"), ("Reimbursement pending", "FINANCE"),
    ("AC not working in office", "FACILITIES"), ("Parking pass request", "FACILITIES"),
    ("Onboarding documents missing", "HR"), ("Expense report rejected", "FINANCE"),
]


class Command(BaseCommand):
    help = "Generates realistic demo data for WorkPulse."

    def handle(self, *args, **options):
        random.seed(42)
        self.stdout.write("Generating demo data...")

        departments = [Department.objects.get_or_create(name=n)[0] for n in DEPARTMENTS]

        managers = []
        employees = []
        for i in range(3):
            u, created = User.objects.get_or_create(
                username=f"manager{i+1}",
                defaults={"first_name": random.choice(FIRST_NAMES), "last_name": random.choice(LAST_NAMES),
                          "email": f"manager{i+1}@workpulse.demo", "is_staff": True})
            if created:
                u.set_password("demo1234")
                u.save()
            u.profile.role = "MANAGER"
            u.profile.department = departments[i % len(departments)]
            u.profile.designation = "Team Manager"
            u.profile.save()
            managers.append(u)

        for i in range(15):
            u, created = User.objects.get_or_create(
                username=f"employee{i+1}",
                defaults={"first_name": random.choice(FIRST_NAMES), "last_name": random.choice(LAST_NAMES),
                          "email": f"employee{i+1}@workpulse.demo"})
            if created:
                u.set_password("demo1234")
                u.save()
            u.profile.role = "EMPLOYEE"
            u.profile.department = departments[i % len(departments)]
            u.profile.designation = random.choice(["Software Engineer", "Analyst", "Designer", "Executive"])
            u.profile.daily_capacity_hours = 8
            u.profile.save()
            employees.append(u)

        admin, created = User.objects.get_or_create(
            username="admin", defaults={"is_staff": True, "is_superuser": True, "email": "admin@workpulse.demo"})
        if created:
            admin.set_password("admin1234")
            admin.save()
        admin.profile.role = "ADMIN"
        admin.profile.save()

        projects = []
        for i in range(6):
            mgr = managers[i % len(managers)]
            p, _ = Project.objects.get_or_create(
                name=f"Project {chr(65+i)} - {random.choice(['Launch', 'Revamp', 'Migration', 'Rollout'])}",
                defaults={
                    "description": "Demo project generated for WorkPulse showcase.",
                    "manager": mgr, "status": random.choice(["PLANNED", "ACTIVE", "ACTIVE", "COMPLETED"]),
                    "start_date": timezone.now().date() - datetime.timedelta(days=random.randint(10, 60)),
                    "end_date": timezone.now().date() + datetime.timedelta(days=random.randint(10, 60)),
                    "progress": random.randint(10, 95),
                })
            members = random.sample(employees, k=random.randint(3, 6))
            p.members.set(members)
            projects.append(p)

        priorities = ["LOW", "MEDIUM", "HIGH", "URGENT"]
        statuses = ["TODO", "IN_PROGRESS", "REVIEW", "DONE"]
        for i in range(80):
            project = random.choice(projects)
            assignee = random.choice(list(project.members.all()) or employees)
            due = timezone.now().date() + datetime.timedelta(days=random.randint(-10, 25))
            status = random.choices(statuses, weights=[3, 3, 2, 4])[0]
            est = round(random.uniform(2, 40), 1)
            actual = round(est * random.uniform(0.3, 1.4), 1) if status != "TODO" else 0
            Task.objects.get_or_create(
                title=f"Task #{i+1}: {random.choice(['Implement', 'Fix', 'Design', 'Test', 'Review'])} {random.choice(['login flow', 'API', 'dashboard', 'report', 'module'])}",
                defaults={
                    "description": "Auto-generated demo task.",
                    "assigned_to": assignee, "project": project, "priority": random.choice(priorities),
                    "status": status, "estimated_hours": est, "actual_hours": actual, "due_date": due,
                    "created_by": project.manager,
                })

        for i in range(10):
            meeting = Meeting.objects.create(
                title=f"Sync Meeting #{i+1}",
                date_time=timezone.now() + datetime.timedelta(days=random.randint(-5, 15), hours=random.randint(0, 8)),
                link="https://meet.example.com/demo",
                agenda="Discuss progress, blockers and next steps.",
                created_by=random.choice(managers),
            )
            meeting.participants.set(random.sample(employees, k=random.randint(3, 7)))

        today = timezone.now().date()
        for u in employees + managers:
            for d in range(10):
                date = today - datetime.timedelta(days=d)
                if date.weekday() >= 5:
                    continue
                check_in = datetime.time(hour=9, minute=random.randint(0, 30))
                check_out = datetime.time(hour=17, minute=random.randint(30, 59))
                hours = round(random.uniform(7, 9), 2)
                Attendance.objects.get_or_create(user=u, date=date, defaults={
                    "check_in": check_in, "check_out": check_out, "working_hours": hours})

        for i in range(10):
            emp = random.choice(employees)
            start = today + datetime.timedelta(days=random.randint(-10, 20))
            Leave.objects.get_or_create(
                employee=emp, start_date=start, end_date=start + datetime.timedelta(days=random.randint(0, 3)),
                defaults={"leave_type": random.choice(["SICK", "CASUAL", "EARNED"]),
                          "reason": "Personal reasons.", "status": random.choice(["PENDING", "APPROVED", "REJECTED"])})

        for subject, category in TICKET_SUBJECTS:
            Ticket.objects.get_or_create(
                subject=subject,
                defaults={
                    "description": f"{subject}. Please assist as soon as possible.",
                    "category": category, "priority": random.choice(priorities),
                    "status": random.choice(["OPEN", "IN_PROGRESS", "RESOLVED"]),
                    "created_by": random.choice(employees), "assigned_department": random.choice(departments),
                })

        for i in range(4):
            Announcement.objects.get_or_create(
                title=f"Company Update #{i+1}",
                defaults={"message": "This is a demo announcement generated for WorkPulse.",
                          "created_by": random.choice(managers)})

        self.stdout.write(self.style.SUCCESS(
            "Demo data generated. Login with: admin/admin1234, manager1/demo1234, employee1/demo1234"))
