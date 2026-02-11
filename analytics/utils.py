from .models import Notification

def send_system_notification(user, title, message):
    """
    Centralized utility to trigger in-app notifications
    """
    Notification.objects.create(
        user=user,
        title=title,
        message=message
    )