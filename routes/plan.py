from typing import Tuple, Dict, Any
from flask.views import MethodView
from flask_smorest import Blueprint
from utils import create_api_response
from decorators import admin_required
from schemas.response import ResponseSchema
from schemas.plan import CreatePlanSchema
from services import PlanService

plan_routes = Blueprint(
    "Plan",
    "plan",
    url_prefix="/plan",
    description="Plan related operations",
)

@plan_routes.route("/create")
class CreateSubscriptionPlan(MethodView):
    @plan_routes.arguments(CreatePlanSchema)
    @plan_routes.response(201, ResponseSchema)
    @admin_required
    def post(self, data: dict) -> Tuple[Dict[str, Any], int]:
      """Creates a new subscription plan."""
      response_data, status = PlanService.create_new_subscription(data)

      return (
        create_api_response(
          response_data["message"],
          response_data["data"],
          status,
          None if response_data["success"] else "Failed to create subscription plan"), 
          status
        )

@plan_routes.route("/list")
class ListSubscriptionPlans(MethodView):
    @plan_routes.response(200, ResponseSchema)
    def get(self) -> Tuple[Dict[str, Any], int]:
        """Fetches all available subscription plans."""
        response_data, status = PlanService.get_all_subscription_plans()

        return (
            create_api_response(
                response_data["message"],
                response_data["data"],
                status,
                None if response_data["success"] else "Unable to fetch subscription plans"
            ),
            status,
        )
