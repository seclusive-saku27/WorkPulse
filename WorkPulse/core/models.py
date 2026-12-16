from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class Profile(models.Model):
    ROLE_CHOICES = [("EMPLOYEE", "Employee"), ("MANAGER", "Manager"), ("ADMIN", "Admin")]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default="EMPLOYEE")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name="employees")
    designation = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    date_joined = models.DateField(auto_now_add=True)
    daily_capacity_hours = models.FloatField(default=8.0)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.role})"

    def is_manager(self):
        return self.role in ("MANAGER", "ADMIN")


class Project(models.Model):
    STATUS_CHOICES = [("PLANNED", "Planned"), ("ACTIVE", "Active"), ("ON_HOLD", "On Hold"), ("COMPLETED", "Completed")]
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    manager = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="managed_projects")
    members = models.ManyToManyField(User, blank=True, related_name="projects")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PLANNED")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    progress = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("project_detail", args=[self.pk])

    def task_count(self):
        return self.tasks.count()

    def completed_task_count(self):
        return self.tasks.filter(status="DONE").count()


class Task(models.Model):
    PRIORITY_CHOICES = [("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High"), ("URGENT", "Urgent")]
    STATUS_CHOICES = [("TODO", "To Do"), ("IN_PROGRESS", "In Progress"), ("REVIEW", "Review"), ("DONE", "Done")]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="tasks")
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="tasks", null=True, blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="MEDIUM")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="TODO")
    estimated_hours = models.FloatField(default=0)
    actual_hours = models.FloatField(default=0)
    due_date = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="created_tasks")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("task_detail", args=[self.pk])

    def is_overdue(self):
        import datetime
        return bool(self.due_date and self.due_date < datetime.date.today() and self.status != "DONE")


class TaskComment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="comments")
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class TaskHistory(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name="history")
    field = models.CharField(max_length=50)
    old_value = models.CharField(max_length=200, blank=True)
    new_value = models.CharField(max_length=200, blank=True)
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    changed_at = models.DateTimeField(auto_now_add=True)


class Meeting(models.Model):
    title = models.CharField(max_length=200)
    date_time = models.DateTimeField()
    participants = models.ManyToManyField(User, related_name="meetings", blank=True)
    link = models.URLField(blank=True)
    agenda = models.TextField(blank=True)
    notes = models.TextField(blank=True)
    action_items = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="created_meetings")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("meeting_detail", args=[self.pk])


class Attendance(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="attendance")
    date = models.DateField()
    check_in = models.TimeField(null=True, blank=True)
    check_out = models.TimeField(null=True, blank=True)
    working_hours = models.FloatField(default=0)

    class Meta:
        unique_together = ("user", "date")
        ordering = ["-date"]

    def __str__(self):
        return f"{self.user.username} - {self.date}"


class Leave(models.Model):
    TYPE_CHOICES = [("SICK", "Sick"), ("CASUAL", "Casual"), ("EARNED", "Earned"), ("UNPAID", "Unpaid")]
    STATUS_CHOICES = [("PENDING", "Pending"), ("APPROVED", "Approved"), ("REJECTED", "Rejected")]

    employee = models.ForeignKey(User, on_delete=models.CASCADE, related_name="leaves")
    leave_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default="CASUAL")
    start_date = models.DateField()
    end_date = models.DateField()
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="approved_leaves")
    applied_at = models.DateTimeField(auto_now_add=True)

    def days(self):
        return (self.end_date - self.start_date).days + 1


class Ticket(models.Model):
    CATEGORY_CHOICES = [("IT", "IT"), ("HR", "HR"), ("FINANCE", "Finance"), ("FACILITIES", "Facilities"), ("OTHER", "Other")]
    PRIORITY_CHOICES = [("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High"), ("URGENT", "Urgent")]
    STATUS_CHOICES = [("OPEN", "Open"), ("IN_PROGRESS", "In Progress"), ("RESOLVED", "Resolved"), ("CLOSED", "Closed")]

    subject = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=15, choices=CATEGORY_CHOICES, default="OTHER")
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default="MEDIUM")
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="OPEN")
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tickets")
    assigned_department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    assigned_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_tickets")
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def get_absolute_url(self):
        return reverse("ticket_detail", args=[self.pk])


class Announcement(models.Model):
    title = models.CharField(max_length=200)
    message = models.TextField()
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Notification(models.Model):
    TYPE_CHOICES = [("TASK", "Task"), ("LEAVE", "Leave"), ("TICKET", "Ticket"), ("MEETING", "Meeting"), ("GENERAL", "General")]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="notifications")
    message = models.CharField(max_length=255)
    link = models.CharField(max_length=255, blank=True)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default="GENERAL")
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class MLPrediction(models.Model):
    TYPE_CHOICES = [("TASK_RISK", "Task Risk"), ("WORKLOAD", "Workload"), ("TICKET_CATEGORY", "Ticket Category")]
    task = models.ForeignKey(Task, on_delete=models.CASCADE, null=True, blank=True, related_name="ml_predictions")
    employee = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name="ml_predictions")
    prediction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    result = models.CharField(max_length=100)
    score = models.FloatField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
