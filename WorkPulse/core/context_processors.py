def notifications(request):
    if request.user.is_authenticated:
        qs = request.user.notifications.filter(is_read=False)
        return {"unread_notifications": qs.count(), "recent_notifications": qs[:5]}
    return {"unread_notifications": 0, "recent_notifications": []}
