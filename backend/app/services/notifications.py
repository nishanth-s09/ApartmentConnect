"""In-app notification helper."""
from __future__ import annotations

from app.extensions import db
from app.modules.notifications.models import Notification


def notify_user(
    user_id,
    notif_type: str,
    title: str,
    body: str,
    link_url: str | None = None,
) -> Notification:
    item = Notification(
        user_id=user_id,
        type=notif_type,
        title=title[:180],
        body=body,
        link_url=link_url,
    )
    db.session.add(item)
    return item


def notify_role(
    role: str,
    notif_type: str,
    title: str,
    body: str,
    link_url: str | None = None,
) -> int:
    from app.modules.auth.models import User

    users = db.session.query(User.id).filter_by(role=role, status="active").all()
    for (uid,) in users:
        notify_user(uid, notif_type, title, body, link_url)
    return len(users)
