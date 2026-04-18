from ..extensions import db
from ..models.audit import AuditLog


def audit(user_id, action: str, detail: str = ''):
    """Write an audit log entry."""
    log = AuditLog(user_id=user_id, action=action, detail=detail)
    db.session.add(log)
    db.session.commit()
