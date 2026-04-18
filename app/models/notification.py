from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from ..extensions import db


class Notification(db.Model):
    __tablename__ = 'notifications'

    id         = Column(Integer, primary_key=True)
    user_id    = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'),
                        nullable=False, index=True)
    message    = Column(Text, nullable=False)
    link       = Column(String(255))
    is_read    = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship('User', back_populates='notifications',
                        foreign_keys=[user_id])

    def to_dict(self) -> dict:
        return dict(id=self.id, message=self.message, link=self.link or '',
                    is_read=self.is_read,
                    created_at=self.created_at.strftime('%Y-%m-%d %H:%M'))

    def __repr__(self):
        return f'<Notification user={self.user_id} read={self.is_read}>'
