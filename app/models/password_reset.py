from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from ..extensions import db


class PasswordReset(db.Model):
    __tablename__ = 'password_resets'

    id         = Column(Integer, primary_key=True)
    user_id    = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'),
                        nullable=False)
    token      = Column(String(100), unique=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used       = Column(Boolean, default=False)

    user = relationship('User', back_populates='password_resets',
                        foreign_keys=[user_id])

    @property
    def is_valid(self) -> bool:
        return not self.used and self.expires_at > datetime.utcnow()

    def __repr__(self):
        return f'<PasswordReset user={self.user_id} valid={self.is_valid}>'
