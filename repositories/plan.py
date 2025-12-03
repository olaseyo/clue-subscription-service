from datetime import datetime, timezone
from models import Plan
from config.database import db

class PlanRepository:
    @staticmethod
    def create_new_subscription(data: dict, currency_id=1, plan_id=1, created_at=datetime.now(timezone.utc)):
        """Insert a new Plan(subscription plan) into the database"""
        plan = Plan(
                    name=data["name"],
                    price=data["price"],
                    currency=data["currency"],
                    interval=data["interval"],
                    created_at=created_at
                )

        db.session.add(plan)
        db.session.commit()
        return plan

    @staticmethod
    def get_all_subscription_plans():
        """Retrieves all available plans from the database."""
        return db.session.query(Plan).all()
    
    @staticmethod
    def get_subscription_plan_by_name(name):
        return db.session.query(Plan).filter_by(name=name).first()
        
    @staticmethod
    def get_subscription_plan_by_id(plan_id):
        return db.session.query(Plan).filter_by(id=plan_id).first()