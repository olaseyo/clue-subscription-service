from datetime import datetime, timezone
from config.database import db


class Plan(db.Model):
    __tablename__ = "subscription_plans"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    currency = db.Column(db.String(100), unique=False,  default='USD')
    price = db.Column(db.Numeric(10,2), nullable=False, default=0)
    duration_days = db.Column(db.Integer, nullable=True, default=30)  # NEW: duration in days
    interval = db.Column(db.String(20), nullable=False, default='monthly')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

