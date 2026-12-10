"""Small, owner-scoped notification creation helper."""
from .models import UserNotification


def notify_user(user, *, category, title, message, action_url=""):
    if user is None or not getattr(user, "is_active", False):
        return None
    return UserNotification.objects.create(
        user=user,
        category=category,
        title=str(title).strip()[:160],
        message=str(message).strip()[:1000],
        action_url=str(action_url).strip()[:255],
    )
