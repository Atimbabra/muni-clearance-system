from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from ..extensions import db


class AuditLog(db.Model):
    __tablename__ = 'audit_log'

    id         = Column(Integer, primary_key=True)
    user_id    = Column(Integer, ForeignKey('users.id', ondelete='SET NULL'),
                        nullable=True)
    action     = Column(String(80), nullable=False)
    detail     = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship('User', back_populates='audit_logs',
                        foreign_keys=[user_id])

    def __repr__(self):
        return f'<AuditLog action={self.action}>'
