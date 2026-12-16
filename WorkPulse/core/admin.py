from django.contrib import admin

from .models import (
    Announcement, Attendance, Department, Leave, Meeting, MLPrediction,
    Notification, Profile, Project, Task, TaskComment, TaskHistory, Ticket,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "department", "designation")
    list_filter = ("role", "department")
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "manager", "status", "start_date", "end_date", "progress")
    list_filter = ("status",)
    search_fields = ("name",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "assigned_to", "priority", "status", "due_date")
    list_filter = ("status", "priority", "project")
    search_fields = ("title", "description")


admin.site.register(TaskComment)
admin.site.register(TaskHistory)


@admin.register(Meeting)
class MeetingAdmin(admin.ModelAdmin):
    list_display = ("title", "date_time", "created_by")
    list_filter = ("date_time",)
    search_fields = ("title",)


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("user", "date", "check_in", "check_out", "working_hours")
    list_filter = ("date",)


@admin.register(Leave)
class LeaveAdmin(admin.ModelAdmin):
    list_display = ("employee", "leave_type", "start_date", "end_date", "status")
    list_filter = ("status", "leave_type")


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("subject", "category", "priority", "status", "created_by", "assigned_user")
    list_filter = ("status", "priority", "category")
    search_fields = ("subject", "description")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "created_by", "created_at")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "message", "type", "is_read", "created_at")
    list_filter = ("type", "is_read")


@admin.register(MLPrediction)
class MLPredictionAdmin(admin.ModelAdmin):
    list_display = ("prediction_type", "task", "employee", "result", "score", "created_at")
    list_filter = ("prediction_type",)
