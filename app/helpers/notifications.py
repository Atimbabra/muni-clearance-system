from ..extensions import db
from ..models.notification import Notification


def store_notification(user_id: int, message: str, link: str = ''):
    """Persist a notification for a user."""
    notif = Notification(user_id=user_id, message=message, link=link)
    db.session.add(notif)
    db.session.commit()
