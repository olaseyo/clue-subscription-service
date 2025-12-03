from marshmallow import Schema, fields, validate
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from models.subscription import Subscription
from .plan import PlanSchema
from .user import UserSchema


# -------------------------------------
# Query Parameters Schema (Pagination)
# -------------------------------------
class SubscriptionQuerySchema(Schema):
    """Query parameters for listing and pagination"""
    
    page = fields.Int(
        missing=1,
        validate=validate.Range(min=1),
        description="Page number"
    )
    page_size = fields.Int(
        missing=10,
        validate=validate.Range(min=1, max=100),
        description="Number of items per page"
    )


# -------------------------------------
# Purchase Subscription Schema
# -------------------------------------
class PurchaseSubscriptionSchema(Schema):
    """
    Schema for purchasing a new subscription.
    Matches repository.purchase_subscription(expected fields).
    """
    plan_id = fields.Int(
        required=True,
        description="ID of the subscription plan the user wants to purchase"
    )


# -------------------------------------
# Upgrade Subscription Schema
# -------------------------------------
class UpgradeSubscriptionSchema(Schema):
    """
    Schema for upgrading to a new subscription plan.
    Matches repository.upgrade_subscription(expected fields).
    """

    plan_id = fields.Int(
        required=True,
        description="ID of the new plan to upgrade to"
    )


# -------------------------------------
# Subscription Serialization Schema
# -------------------------------------
class SubscriptionSchema(SQLAlchemyAutoSchema):
    """
    Schema for serializing the Subscription model for API output.
    Includes nested Plan and User details, excludes internal fields.
    """

    class Meta:
        model = Subscription
        load_instance = True
        include_fk = True
        exclude = ("created_at",)   # remove fields you don’t want exposed

    user = fields.Nested(UserSchema)
    plan = fields.Nested(PlanSchema)

    # Include these ONLY if your model actually contains these relationships
    # downgraded_to_plan = fields.Nested(PlanSchema)
    # upgraded_to_plan = fields.Nested(PlanSchema)

    started_at = fields.DateTime()
    ended_at = fields.DateTime()
    status = fields.String()
