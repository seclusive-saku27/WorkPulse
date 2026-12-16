import datetime
import json

from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib.auth.views import LoginView
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from . import ml_service
from .forms import (
    AnnouncementForm, AttendanceCheckForm, LeaveForm, MeetingForm, ProfileForm,
    ProjectForm, TaskCommentForm, TaskForm, TicketForm, TicketUpdateForm,
)
from .models import (
    Announcement, Attendance, Department, Leave, Meeting, MLPrediction,
    Notification, Profile, Project, Task, TaskComment, TaskHistory, Ticket,
)
from .permissions import manager_required


class WorkPulseLoginView(LoginView):
    template_name = "core/login.html"


def notify(user, message, link="", ntype="GENERAL"):
    if user:
        Notification.objects.create(user=user, message=message, link=link, type=ntype)


@login_required
def dashboard(request):
    profile = request.user.profile
    is_mgr = profile.is_manager()

    my_tasks = Task.objects.filter(assigned_to=request.user)
    total_tasks = my_tasks.count()
    completed_tasks = my_tasks.filter(status="DONE").count()
    pending_tasks = my_tasks.exclude(status="DONE").count()
    overdue_tasks = sum(1 for t in my_tasks.exclude(status="DONE") if t.is_overdue())
    upcoming_meetings = Meeting.objects.filter(participants=request.user, date_time__gte=timezone.now()).order_by("date_time")[:5]
    open_tickets = Ticket.objects.filter(created_by=request.user).exclude(status__in=["RESOLVED", "CLOSED"]).count()

    workload_label, workload_hours = ml_service.predict_workload(request.user)
    capacity = profile.daily_capacity_hours * 5
    workload_pct = min(int((workload_hours / capacity) * 100), 200) if capacity else 0

    risk_alerts = []
    for t in my_tasks.exclude(status="DONE").order_by("due_date")[:20]:
        label, prob = ml_service.predict_task_risk(t)
        if label == "HIGH RISK":
            risk_alerts.append({"task": t, "label": label, "prob": prob})

    context = {
        "is_mgr": is_mgr,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "overdue_tasks": overdue_tasks,
        "upcoming_meetings": upcoming_meetings,
        "open_tickets": open_tickets,
        "workload_label": workload_label,
        "workload_pct": workload_pct,
        "risk_alerts": risk_alerts,
        "announcements": Announcement.objects.all()[:5],
    }

    if is_mgr:
        team_ids = set()
        for p in Project.objects.filter(manager=request.user):
            team_ids.update(p.members.values_list("id", flat=True))
        team = User.objects.filter(id__in=team_ids)
        context.update({
            "team_size": team.count(),
            "team_tasks_total": Task.objects.filter(assigned_to__in=team).count(),
            "team_tasks_pending": Task.objects.filter(assigned_to__in=team).exclude(status="DONE").count(),
            "team_open_tickets": Ticket.objects.exclude(status__in=["RESOLVED", "CLOSED"]).count(),
            "pending_leaves": Leave.objects.filter(status="PENDING").count(),
            "advisor_tips": ml_service.workload_advisor_recommendations(request.user)[:4],
        })

    return render(request, "core/dashboard.html", context)


# ---------- Tasks ----------

@login_required
def task_list(request):
    profile = request.user.profile
    tasks = Task.objects.select_related("project", "assigned_to")
    if not profile.is_manager():
        tasks = tasks.filter(assigned_to=request.user)

    status = request.GET.get("status")
    priority = request.GET.get("priority")
    q = request.GET.get("q")
    if status:
        tasks = tasks.filter(status=status)
    if priority:
        tasks = tasks.filter(priority=priority)
    if q:
        tasks = tasks.filter(Q(title__icontains=q) | Q(description__icontains=q))

    return render(request, "core/task_list.html", {
        "tasks": tasks.order_by("-created_at"),
        "status_choices": Task.STATUS_CHOICES,
        "priority_choices": Task.PRIORITY_CHOICES,
    })


@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == "POST":
        if "add_comment" in request.POST:
            form = TaskCommentForm(request.POST)
            if form.is_valid():
                c = form.save(commit=False)
                c.task = task
                c.user = request.user
                c.save()
                if task.assigned_to and task.assigned_to != request.user:
                    notify(task.assigned_to, f"New comment on task '{task.title}'", task.get_absolute_url(), "TASK")
                return redirect("task_detail", pk=pk)
        elif "status" in request.POST:
            old_status = task.status
            new_status = request.POST.get("status")
            if new_status != old_status:
                task.status = new_status
                task.save()
                TaskHistory.objects.create(task=task, field="status", old_value=old_status,
                                            new_value=new_status, changed_by=request.user)
                notify(task.assigned_to, f"Task '{task.title}' status changed to {task.get_status_display()}",
                       task.get_absolute_url(), "TASK")
            return redirect("task_detail", pk=pk)

    label, prob = ml_service.predict_task_risk(task)
    comment_form = TaskCommentForm()
    return render(request, "core/task_detail.html", {
        "task": task, "comment_form": comment_form,
        "risk_label": label, "risk_prob": prob,
        "comments": task.comments.select_related("user").order_by("-created_at"),
        "history": task.history.select_related("changed_by").order_by("-changed_at"),
    })


@login_required
def task_create(request):
    if request.method == "POST":
        form = TaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            if task.assigned_to:
                notify(task.assigned_to, f"You were assigned a new task: '{task.title}'", task.get_absolute_url(), "TASK")
            messages.success(request, "Task created.")
            return redirect("task_detail", pk=task.pk)
    else:
        form = TaskForm()
    return render(request, "core/task_form.html", {"form": form, "title": "New Task"})


@login_required
def task_edit(request, pk):
    task = get_object_or_404(Task, pk=pk)
    if request.method == "POST":
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            messages.success(request, "Task updated.")
            return redirect("task_detail", pk=task.pk)
    else:
        form = TaskForm(instance=task)
    return render(request, "core/task_form.html", {"form": form, "title": "Edit Task"})


# ---------- Projects ----------

@login_required
def project_list(request):
    projects = Project.objects.all()
    if not request.user.profile.is_manager():
        projects = projects.filter(members=request.user)
    return render(request, "core/project_list.html", {"projects": projects.order_by("-created_at")})


@login_required
def project_detail(request, pk):
    project = get_object_or_404(Project, pk=pk)
    return render(request, "core/project_detail.html", {
        "project": project,
        "tasks": project.tasks.select_related("assigned_to").order_by("-created_at"),
        "members": project.members.all(),
    })


@manager_required
def project_create(request):
    if request.method == "POST":
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save()
            messages.success(request, "Project created.")
            return redirect("project_detail", pk=project.pk)
    else:
        form = ProjectForm(initial={"manager": request.user})
    return render(request, "core/project_form.html", {"form": form, "title": "New Project"})


@manager_required
def project_edit(request, pk):
    project = get_object_or_404(Project, pk=pk)
    if request.method == "POST":
        form = ProjectForm(request.POST, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, "Project updated.")
            return redirect("project_detail", pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(request, "core/project_form.html", {"form": form, "title": "Edit Project"})


# ---------- Meetings ----------

@login_required
def meeting_list(request):
    meetings = Meeting.objects.filter(Q(participants=request.user) | Q(created_by=request.user)).distinct()
    return render(request, "core/meeting_list.html", {"meetings": meetings.order_by("date_time")})


@login_required
def meeting_detail(request, pk):
    meeting = get_object_or_404(Meeting, pk=pk)
    return render(request, "core/meeting_detail.html", {"meeting": meeting})


@login_required
def meeting_create(request):
    if request.method == "POST":
        form = MeetingForm(request.POST)
        if form.is_valid():
            meeting = form.save(commit=False)
            meeting.created_by = request.user
            meeting.save()
            form.save_m2m()
            for p in meeting.participants.all():
                notify(p, f"New meeting scheduled: '{meeting.title}'", meeting.get_absolute_url(), "MEETING")
            messages.success(request, "Meeting scheduled.")
            return redirect("meeting_detail", pk=meeting.pk)
    else:
        form = MeetingForm()
    return render(request, "core/meeting_form.html", {"form": form, "title": "Schedule Meeting"})


@login_required
def meeting_edit(request, pk):
    meeting = get_object_or_404(Meeting, pk=pk)
    if request.method == "POST":
        form = MeetingForm(request.POST, instance=meeting)
        if form.is_valid():
            form.save()
            messages.success(request, "Meeting updated.")
            return redirect("meeting_detail", pk=meeting.pk)
    else:
        form = MeetingForm(instance=meeting)
    return render(request, "core/meeting_form.html", {"form": form, "title": "Edit Meeting"})


# ---------- Attendance ----------

@login_required
def attendance_view(request):
    today = datetime.date.today()
    record, _ = Attendance.objects.get_or_create(user=request.user, date=today)

    if request.method == "POST":
        now = timezone.localtime().time()
        if "check_in" in request.POST and not record.check_in:
            record.check_in = now
            record.save()
        elif "check_out" in request.POST and record.check_in and not record.check_out:
            record.check_out = now
            in_dt = datetime.datetime.combine(today, record.check_in)
            out_dt = datetime.datetime.combine(today, record.check_out)
            record.working_hours = round((out_dt - in_dt).seconds / 3600, 2)
            record.save()
        return redirect("attendance")

    history = Attendance.objects.filter(user=request.user).order_by("-date")[:30]
    return render(request, "core/attendance.html", {"record": record, "history": history})


# ---------- Leave ----------

@login_required
def leave_list(request):
    profile = request.user.profile
    if profile.is_manager():
        leaves = Leave.objects.select_related("employee").order_by("-applied_at")
    else:
        leaves = Leave.objects.filter(employee=request.user).order_by("-applied_at")
    return render(request, "core/leave_list.html", {"leaves": leaves, "is_mgr": profile.is_manager()})


@login_required
def leave_create(request):
    if request.method == "POST":
        form = LeaveForm(request.POST)
        if form.is_valid():
            leave = form.save(commit=False)
            leave.employee = request.user
            leave.save()
            messages.success(request, "Leave request submitted.")
            return redirect("leave_list")
    else:
        form = LeaveForm()
    return render(request, "core/leave_form.html", {"form": form})


@manager_required
def leave_action(request, pk, action):
    leave = get_object_or_404(Leave, pk=pk)
    if action in ("approve", "reject"):
        leave.status = "APPROVED" if action == "approve" else "REJECTED"
        leave.approved_by = request.user
        leave.save()
        notify(leave.employee, f"Your leave request was {leave.status.lower()}.", "", "LEAVE")
        messages.success(request, f"Leave {leave.status.lower()}.")
    return redirect("leave_list")


# ---------- Tickets ----------

@login_required
def ticket_list(request):
    profile = request.user.profile
    if profile.is_manager():
        tickets = Ticket.objects.all()
    else:
        tickets = Ticket.objects.filter(created_by=request.user)
    status = request.GET.get("status")
    if status:
        tickets = tickets.filter(status=status)
    return render(request, "core/ticket_list.html", {
        "tickets": tickets.order_by("-created_at"),
        "status_choices": Ticket.STATUS_CHOICES,
        "is_mgr": profile.is_manager(),
    })


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(Ticket, pk=pk)
    is_mgr = request.user.profile.is_manager()
    if request.method == "POST" and is_mgr:
        form = TicketUpdateForm(request.POST, instance=ticket)
        if form.is_valid():
            form.save()
            notify(ticket.created_by, f"Your ticket '{ticket.subject}' was updated to {ticket.get_status_display()}.",
                   ticket.get_absolute_url(), "TICKET")
            messages.success(request, "Ticket updated.")
            return redirect("ticket_detail", pk=pk)
    else:
        form = TicketUpdateForm(instance=ticket) if is_mgr else None
    return render(request, "core/ticket_detail.html", {"ticket": ticket, "form": form, "is_mgr": is_mgr})


@login_required
def ticket_create(request):
    if request.method == "POST":
        form = TicketForm(request.POST)
        if form.is_valid():
            ticket = form.save(commit=False)
            ticket.created_by = request.user
            category, confidence = ml_service.classify_ticket(ticket.subject, ticket.description)
            if not request.POST.get("category"):
                ticket.category = category
            ticket.save()
            MLPrediction.objects.create(prediction_type="TICKET_CATEGORY", result=category, score=confidence)
            messages.success(request, "Ticket submitted.")
            return redirect("ticket_detail", pk=ticket.pk)
    else:
        form = TicketForm()
    return render(request, "core/ticket_form.html", {"form": form})


# ---------- Announcements ----------

@login_required
def announcement_list(request):
    return render(request, "core/announcement_list.html", {"announcements": Announcement.objects.all()})


@manager_required
def announcement_create(request):
    if request.method == "POST":
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.created_by = request.user
            ann.save()
            for u in User.objects.exclude(id=request.user.id):
                notify(u, f"New announcement: {ann.title}", "", "GENERAL")
            messages.success(request, "Announcement posted.")
            return redirect("announcement_list")
    else:
        form = AnnouncementForm()
    return render(request, "core/announcement_form.html", {"form": form})


# ---------- Notifications ----------

@login_required
def notification_list(request):
    notifications = request.user.notifications.all()
    notifications.filter(is_read=False).update(is_read=True)
    return render(request, "core/notification_list.html", {"notifications": notifications})


# ---------- Analytics ----------

@login_required
def analytics(request):
    profile = request.user.profile
    tasks = Task.objects.all() if profile.is_manager() else Task.objects.filter(assigned_to=request.user)

    status_counts = list(tasks.values("status").annotate(count=Count("id")))
    projects = Project.objects.all()
    project_progress = [{"name": p.name, "progress": p.progress} for p in projects]
    ticket_counts = list(Ticket.objects.values("status").annotate(count=Count("id")))

    workload_data = []
    if profile.is_manager():
        for u in User.objects.filter(profile__isnull=False)[:15]:
            label, hours = ml_service.predict_workload(u)
            workload_data.append({"name": u.get_full_name() or u.username, "hours": hours, "label": label})

    return render(request, "core/analytics.html", {
        "status_counts_json": json.dumps(status_counts),
        "project_progress_json": json.dumps(project_progress),
        "ticket_counts_json": json.dumps(ticket_counts),
        "workload_json": json.dumps(workload_data),
        "is_mgr": profile.is_manager(),
    })


@manager_required
def workload_advisor(request):
    tips = ml_service.workload_advisor_recommendations(request.user)
    return render(request, "core/workload_advisor.html", {"tips": tips})


@login_required
def profile_view(request):
    profile = request.user.profile
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=profile)
    return render(request, "core/profile.html", {"form": form, "profile": profile})
