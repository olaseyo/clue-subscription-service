# schemas/plan.py
from marshmallow import Schema, fields, validate
from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from models.plan import Plan  # adjust import path to your project structure


class CreatePlanSchema(Schema):
    """
    Schema for creating or updating a subscription plan.
    Used to validate incoming request payloads.
    """
    name = fields.String(required=True, validate=validate.Length(min=1), description="Name of the plan (e.g., Free, Basic, Pro)")
    currency = fields.String(required=False, missing="USD", description="Currency  for the plan price (default: USD)")
    price = fields.Decimal(as_string=True, required=True, description="Price of the plan (decimal)")
    interval = fields.String(required=False, missing="monthly", description="Billing interval (monthly, yearly, etc.)")
    duration_days = fields.Int(required=False, missing=30, validate=validate.Range(min=1), description="Duration in days (overrides interval calculation for subscription duration)")


class PlanSchema(SQLAlchemyAutoSchema):
    """
    SQLAlchemy-backed serialization schema for Plan model instances.
    Use this to serialize DB objects returned by queries.
    """
    class Meta:
        model = Plan
        load_instance = True
        sqla_session = None   # set if you want load() to return ORM objects via a session
        include_fk = True
        # exclude internal fields if you don't want them in output
        exclude = ("created_at",)  

    # You can override or add fields if you want a different representation:
    id = fields.Int(dump_only=True)
    name = fields.Str()
    currency = fields.Str()
    price = fields.Decimal(as_string=True)
    interval = fields.Str()
    duration_days = fields.Int()
    created_at = fields.DateTime(dump_only=True)
