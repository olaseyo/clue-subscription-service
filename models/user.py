from datetime import datetime, timezone
from config.database import db
import sqlalchemy as sa

USER_ROLES = ('admin', 'user')

class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.BigInteger, primary_key=True,autoincrement=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(sa.Enum(*USER_ROLES, name="user_roles"), nullable=False, server_default="user")
    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True)

    def __repr__(self):
        return f"<User {self.email}>"
