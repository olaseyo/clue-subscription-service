# repositories/subscription_repo.py

from datetime import datetime, timezone, timedelta
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from config.database import db
from models.subscription import Subscription  # your model
from models import Plan
# from models.user import User  # optional if you need to validate user existence
# from models.plan import SubscriptionPlan  # optional if you need to validate plan existence


class SubscriptionRepository:
    @staticmethod
    def _get_utc_now():
        return datetime.now(timezone.utc)

    @staticmethod
    def _save(instance):
        """Helper to add + flush an instance."""
        db.session.add(instance)
        db.session.flush()  # flush to populate PKs if needed

    @staticmethod
    def _get_active_subscription(user_id):
        """Return the most recent active subscription ORM instance for a user (or None)."""
        # Use raw SQL to leverage composite index (user_id, status, started_at)
        sql = text(
            """
            SELECT id
            FROM user_subscriptions
            WHERE user_id = :user_id AND status = 'active'
            ORDER BY started_at DESC
            LIMIT 1
            """
        )
        row = db.session.execute(sql, {"user_id": user_id}).fetchone()
        if not row:
            return None
        return db.session.query(Subscription).get(row.id)

    @staticmethod
    def _add_days_or_interval(start: datetime, plan: Plan, duration_override: int = None):
        """
        Returns (ends_at) computed either from duration_override (days) or plan.duration_days (days),
        fallback to plan.interval (months/years) for long intervals.
        """
        if duration_override:
            return start + timedelta(days=int(duration_override))
        if getattr(plan, "duration_days", None):
            return start + timedelta(days=int(plan.duration_days))
        # Fallback use plan.interval (like 'monthly' => add 1 month)
        interval = (plan.interval or "monthly").lower()
        if interval in ("daily","day"):
            return start + relativedelta(days=1)
        if interval in ("weekly","week"):
            return start + relativedelta(weeks=1)
        if interval in ("monthly","month"):
            return start + relativedelta(months=1)
        if interval in ("yearly","year"):
            return start + relativedelta(years=1)
        # default one month
        return start + relativedelta(months=1)

    @staticmethod
    def purchase_subscription(user_id: int, data: dict):
        """
        Creates a new active subscription.

        Expected data keys:
          - plan_id: int
        """
        now = SubscriptionRepository._get_utc_now()
        
        # Basic validation (raise or return None/error in production)
        if "plan_id" not in data:
            raise ValueError("plan_id is required")
        
        plan = db.session.query(Plan).get(int(data["plan_id"]))
        if not plan:
            raise ValueError("Plan not found")

        try:
            # Cancel any currently active subscription(s) for this user
            db.session.execute(
                text(
                    """
                    UPDATE user_subscriptions
                    SET status = 'cancelled', ended_at = :now
                    WHERE user_id = :user_id AND status = 'active'
                    """
                ),
                {"now": now, "user_id": user_id},
            )

            # Insert new subscription row (active)
            insert_sql = text(
                """
                INSERT INTO user_subscriptions
                    (user_id, plan_id, status, started_at, ended_at, created_at)
                VALUES
                    (:user_id, :plan_id, :status, :started_at, :ended_at, :created_at)
                """
            )

            # compute ends_at using plan.duration_days or provided override
            ends_at = SubscriptionRepository._add_days_or_interval(now, plan, duration_override=data.get("duration_days"))

            db.session.execute(
                insert_sql,
                {
                    "user_id": user_id,
                    "plan_id": int(data["plan_id"]),
                    "status": "active",
                    "started_at": now,
                    "ended_at": ends_at,
                    "created_at": now,
                },
            )
            db.session.commit()
            # Flush + return the newly created ORM instance
            # We need to query the most recent active subscription for this user
            return SubscriptionRepository._get_active_subscription(user_id)

        except SQLAlchemyError as e:
            db.session.rollback()
            raise

    @staticmethod
    def upgrade_subscription(user_id: int, data: dict):
        """
        Upgrades an active subscription to a new one.

        Expected data keys:
          - plan_id (the plan to upgrade to)
        """
        now = SubscriptionRepository._get_utc_now()

        if "plan_id" not in data:
            raise ValueError("plan_id and validity_period are required")

        plan = db.session.query(Plan).get(int(data["plan_id"]))
        if not plan:
            raise ValueError("Plan not found")

        try:
            current = SubscriptionRepository._get_active_subscription(user_id)
            if current:
                # mark previous as upgraded (or cancelled depending on your business rules)
                current.status = "upgraded"
                # optional fields; if not present in model you can store in metadata column
                # current.upgraded_at = now
                # current.upgraded_to_plan_id = int(data["plan_id"])
                db.session.add(current)
                db.session.flush()

            # create the new upgraded (active) subscription row
            ends_at = SubscriptionRepository._add_days_or_interval(now, plan, duration_override=data.get("duration_days"))
            insert_sql = text(
                """
                INSERT INTO user_subscriptions
                    (user_id, plan_id, status, started_at, ended_at, created_at)
                VALUES
                    (:user_id, :plan_id, :status, :started_at, :ended_at, :created_at)
                """
            )
            db.session.execute(
                insert_sql,
                {
                    "user_id": user_id,
                    "plan_id": int(data["plan_id"]),
                    "status": "active",
                    "started_at": now,
                    "ended_at": ends_at,
                    "created_at": now,
                },
            )
            db.session.commit()
            # return the newly created active subscription
            return SubscriptionRepository._get_active_subscription(user_id)

        except SQLAlchemyError:
            db.session.rollback()
            raise

    @staticmethod
    def cancel_subscription(user_id: int):
        """
        Cancel the user's currently active subscription.
        Returns the cancelled subscription instance, or None if none active.
        """
        now = SubscriptionRepository._get_utc_now()

        try:
            sql = text(
                """
                UPDATE user_subscriptions
                SET status = 'cancelled', ended_at = :now
                WHERE user_id = :user_id AND status = 'active'
                """
            )
            res = db.session.execute(sql, {"now": now, "user_id": user_id})
            # If no rows affected, nothing to cancel
            if res.rowcount == 0:
                # commit transaction (context manager does it) and return None
                return None

            # fetch the most recent cancelled subscription (which we just updated)
            row = db.session.execute(
                text(
                    """
                    SELECT id FROM user_subscriptions
                    WHERE user_id = :user_id
                        AND status = 'cancelled'
                    ORDER BY ended_at DESC
                    LIMIT 1
                    """
                ),
                {"user_id": user_id},
            ).fetchone()

            if not row:
                return None
            return db.session.query(Subscription).get(row.id)

        except SQLAlchemyError:
            raise

    @staticmethod
    def get_active_subscriptions(limit: int, offset: int):
        """
        Return a page of active subscriptions (ORM instances).
        Optimization notes:
        - Use a lightweight id-first query that is covered by the (status, started_at) index
        - Then fetch ORM rows by ids to return model instances (avoids SELECT * scanning large rows directly).
        """
        # The table name must match your DB table: user_subscriptions
        sql = text(
            """
            SELECT id FROM user_subscriptions
            WHERE status = 'active'
              AND (ended_at IS NULL OR ended_at > :now)
            ORDER BY started_at DESC
            LIMIT :limit OFFSET :offset
            """
        )
        now = SubscriptionRepository._get_utc_now()

        rows = db.session.execute(sql, {"now": now, "limit": int(limit), "offset": int(offset)}).fetchall()
        ids = [r.id for r in rows]
        if not ids:
            return []

        # Fetch ORM instances by id (preserves model, relationships, serialization)
        subscriptions = (
            db.session.query(Subscription)
            .filter(Subscription.id.in_(ids))
            .order_by(Subscription.started_at.desc())
            .all()
        )
        return subscriptions

    @staticmethod
    def list_subscriptions(limit: int, offset: int):
        """
        Paginated list of all subscriptions (history).
        Same optimization pattern as get_active_subscriptions.
        """
        sql = text(
            """
            SELECT id FROM user_subscriptions
            ORDER BY started_at DESC
            LIMIT :limit OFFSET :offset
            """
        )

        rows = db.session.execute(sql, {"limit": int(limit), "offset": int(offset)}).fetchall()
        ids = [r.id for r in rows]
        if not ids:
            return []

        subscriptions = (
            db.session.query(Subscription)
            .filter(Subscription.id.in_(ids))
            .order_by(Subscription.started_at.desc())
            .all()
        )
        return subscriptions

    @staticmethod
    def retrieve_customer_subscription_history(customer_id: int, limit: int, offset: int):
        """
        Return subscription history for a particular customer (paginated).
        """
        sql = text(
            """
            SELECT id FROM user_subscriptions
            WHERE user_id = :user_id
            ORDER BY started_at DESC
            LIMIT :limit OFFSET :offset
            """
        )

        rows = db.session.execute(
            sql, {"user_id": int(customer_id), "limit": int(limit), "offset": int(offset)}
        ).fetchall()
        ids = [r.id for r in rows]
        if not ids:
            return []

        subscriptions = (
            db.session.query(Subscription)
            .filter(Subscription.id.in_(ids))
            .order_by(Subscription.started_at.desc())
            .all()
        )
        return subscriptions
