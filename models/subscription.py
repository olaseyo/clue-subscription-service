from datetime import datetime, timezone
from config.database import db
from sqlalchemy import Index



class Subscription(db.Model):
    __tablename__ = "user_subscriptions"
    
    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    user_id = db.Column(db.BigInteger, db.ForeignKey('users.id'), nullable=False, index=True)
    plan_id = db.Column(db.BigInteger, db.ForeignKey('subscription_plans.id'), nullable=False, index=True)
    status = db.Column(db.String(20), nullable=False, index=True)  # active, cancelled, expired
    started_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    ended_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (Index('idx_user_status_started', 'user_id', 'status', 'started_at'),)
