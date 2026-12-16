from django import forms
from django.contrib.auth.models import User
from .models import (
    Task, Project, Meeting, Attendance, Leave, Ticket, Announcement,
    TaskComment, Profile,
)

WIDGET_CLASS = "form-control"


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "assigned_to", "project", "priority",
                  "status", "estimated_hours", "actual_hours", "due_date"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3, "class": WIDGET_CLASS}),
            "due_date": forms.DateInput(attrs={"type": "date", "class": WIDGET_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name not in self.Meta.widgets:
                field.widget.attrs.setdefault("class", WIDGET_CLASS)


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ["name", "description", "manager", "members", "status", "start_date", "end_date", "progress"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3, "class": WIDGET_CLASS}),
            "start_date": forms.DateInput(attrs={"type": "date", "class": WIDGET_CLASS}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": WIDGET_CLASS}),
            "members": forms.SelectMultiple(attrs={"class": WIDGET_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name not in self.Meta.widgets:
                field.widget.attrs.setdefault("class", WIDGET_CLASS)


class MeetingForm(forms.ModelForm):
    class Meta:
        model = Meeting
        fields = ["title", "date_time", "participants", "link", "agenda", "notes", "action_items"]
        widgets = {
            "date_time": forms.DateTimeInput(attrs={"type": "datetime-local", "class": WIDGET_CLASS}),
            "agenda": forms.Textarea(attrs={"rows": 2, "class": WIDGET_CLASS}),
            "notes": forms.Textarea(attrs={"rows": 2, "class": WIDGET_CLASS}),
            "action_items": forms.Textarea(attrs={"rows": 2, "class": WIDGET_CLASS}),
            "participants": forms.SelectMultiple(attrs={"class": WIDGET_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name not in self.Meta.widgets:
                field.widget.attrs.setdefault("class", WIDGET_CLASS)


class AttendanceCheckForm(forms.Form):
    pass


class LeaveForm(forms.ModelForm):
    class Meta:
        model = Leave
        fields = ["leave_type", "start_date", "end_date", "reason"]
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date", "class": WIDGET_CLASS}),
            "end_date": forms.DateInput(attrs={"type": "date", "class": WIDGET_CLASS}),
            "reason": forms.Textarea(attrs={"rows": 3, "class": WIDGET_CLASS}),
            "leave_type": forms.Select(attrs={"class": WIDGET_CLASS}),
        }


class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["subject", "description", "category", "priority", "assigned_department"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4, "class": WIDGET_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name not in self.Meta.widgets:
                field.widget.attrs.setdefault("class", WIDGET_CLASS)


class TicketUpdateForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["status", "assigned_user", "resolution"]
        widgets = {
            "resolution": forms.Textarea(attrs={"rows": 3, "class": WIDGET_CLASS}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            field.widget.attrs.setdefault("class", WIDGET_CLASS)


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "message"]
        widgets = {
            "message": forms.Textarea(attrs={"rows": 4, "class": WIDGET_CLASS}),
            "title": forms.TextInput(attrs={"class": WIDGET_CLASS}),
        }


class TaskCommentForm(forms.ModelForm):
    class Meta:
        model = TaskComment
        fields = ["text"]
        widgets = {"text": forms.Textarea(attrs={"rows": 2, "class": WIDGET_CLASS, "placeholder": "Add a comment..."})}


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["designation", "phone", "department", "daily_capacity_hours"]
        widgets = {name: forms.TextInput(attrs={"class": WIDGET_CLASS}) for name in ["designation", "phone"]}
