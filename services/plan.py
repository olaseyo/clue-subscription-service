from schemas import PlanSchema
from utils import format_response
from repositories import PlanRepository
from typing import Tuple, Dict, Any


class PlanService:

  @staticmethod
  def create_new_subscription(data: dict) -> Tuple[Dict[str, Any], int]:
    """Creates a new subscription plan with a unique name."""
    if PlanRepository.get_subscription_plan_by_name(data["name"]):
      return format_response(
        "Subscription plan with this name already exists",
        success=False,
        status=400,
      )

    # Validate 
    plan = PlanRepository.create_new_subscription(data)
    serialized = PlanSchema().dump(plan)

    return format_response(
      "Subscription plan successfully created", serialized, status=201
    )

  @staticmethod
  def get_all_subscription_plans() -> Tuple[Dict[str, Any], int]:
    """Retrieves all available subscription plans."""
    subscriptions = PlanRepository.get_all_subscription_plans()
    serialized = PlanSchema(many=True).dump(subscriptions)

    return format_response(
      "Successfully retrieved subscriptions", serialized
    )
