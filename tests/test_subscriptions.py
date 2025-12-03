import pytest
from datetime import datetime, timezone, timedelta
from sqlalchemy.exc import IntegrityError
from repositories import SubscriptionRepository
from repositories import UserRepository
from repositories import PlanRepository
from models import User, Plan, Subscription # Import all models

# Helper function to create a basic user and plan for setup
def setup_user_and_plan(session):
    """Sets up a test user and a monthly plan."""
    plan = PlanRepository.create_new_subscription({
        "id": 90,
        "name": "Monthly Pro",
        "price": 9.99,
        "currency": "USD",
        "interval": "monthly",
        "duration_days": 30 
    })
    user = UserRepository.create_user(
        email="test@example.com", 
        password_hash="hashed_password", 
        role="user"
    )

    session.commit() # Commit setup data
    return user, plan

# --- Test Cases ---

## ✅ Test: Subscription Purchase

def test_purchase_subscription_creates_active_and_cancels_previous(session):
    """Tests the purchase flow: new subscription is active, and any existing is cancelled."""
    user, plan = setup_user_and_plan(session)
    user_id = user.id
    plan_id = plan.id

    # 1. Purchase first subscription
    data = {"plan_id": plan_id}
    print("DEBUG: purchase_subscription called with data:", user_id, data)  # Debug log
    sub1 = SubscriptionRepository.purchase_subscription(user_id, data)
    assert sub1 is not None
    assert sub1.status == 'active'
    assert sub1.plan_id == plan_id
    
    # Simulate time passing (to ensure started_at is different for the next purchase)
    now = datetime.now(timezone.utc)
    # Patch the _get_utc_now to return a later time for the next call (advanced simulation)
    # A simpler way: manually change the clock for the next operation if possible, or just insert an earlier/later row.
    
    # 2. Purchase second subscription immediately
    sub2 = SubscriptionRepository.purchase_subscription(user_id, data)
    
    # Verify the new subscription (sub2)
    assert sub2.status == 'active'
    
    # Verify the old subscription (sub1) is cancelled
    old_sub_db = session.query(Subscription).get(sub1.id)
    assert old_sub_db.status == 'cancelled'
    assert old_sub_db.ended_at is not None

def test_purchase_subscription_raises_error_if_plan_not_found(session):
    """Ensures validation for plan existence is working."""
    user, _ = setup_user_and_plan(session)
    with pytest.raises(ValueError, match="Plan not found"):
        SubscriptionRepository.purchase_subscription(user.id, {"plan_id": 9999}) # Non-existent ID

## ⬆️ Test: Subscription Upgrade

def test_upgrade_subscription_marks_current_as_upgraded(session):
    """Tests the upgrade flow: existing sub is marked as 'upgraded', new one is 'active'."""
    user, plan_old = setup_user_and_plan(session)
    
    # Create an upgrade plan
    plan_new = PlanRepository.create_new_subscription({
        "name": "Yearly VIP",
        "price": 99.99,
        "currency": "USD",
        "interval": "yearly",
        "duration_days": 365 
    })
    session.commit()

    # 1. Initial purchase
    sub_old = SubscriptionRepository.purchase_subscription(user.id, {"plan_id": plan_old.id})
    old_id = sub_old.id
    
    # 2. Perform upgrade
    sub_new = SubscriptionRepository.upgrade_subscription(user.id, {"plan_id": plan_new.id})
    
    # Verify the new subscription (sub_new)
    assert sub_new.status == 'active'
    assert sub_new.plan_id == plan_new.id
    
    # Verify the old subscription (sub_old) is marked 'upgraded'
    old_sub_db = session.query(Subscription).get(old_id)
    assert old_sub_db.status == 'upgraded'

## ❌ Test: Subscription Cancellation

def test_cancel_subscription_updates_status_and_ended_at(session):
    """Tests that an active subscription is correctly cancelled."""
    user, plan = setup_user_and_plan(session)
    SubscriptionRepository.purchase_subscription(user.id, {"plan_id": plan.id})

    cancelled_sub = SubscriptionRepository.cancel_subscription(user.id)
    
    assert cancelled_sub is not None
    assert cancelled_sub.status == 'cancelled'
    assert cancelled_sub.ended_at is not None

def test_cancel_subscription_returns_none_if_no_active(session):
    """Tests cancellation when no active subscription exists."""
    user, _ = setup_user_and_plan(session)
    
    # Attempt to cancel when nothing is active
    cancelled_sub = SubscriptionRepository.cancel_subscription(user.id)
    assert cancelled_sub is None

## 🔍 Test: Retrieval and Pagination

def test_get_active_subscriptions_with_pagination(session):
    """Tests efficient pagination of active subscriptions."""
    user1, plan = setup_user_and_plan(session)
    # Create 3 active subscriptions for 3 different users
    SubscriptionRepository.purchase_subscription(user1.id, {"plan_id": plan.id})
    
    user2 = UserRepository.create_user(email="user2@ex.com", password_hash="h", role="user")
    SubscriptionRepository.purchase_subscription(user2.id, {"plan_id": plan.id})
    
    user3 = UserRepository.create_user(email="user3@ex.com", password_hash="h", role="user")
    SubscriptionRepository.purchase_subscription(user3.id, {"plan_id": plan.id})
    session.commit()
    
    # Test pagination
    page1 = SubscriptionRepository.get_active_subscriptions(limit=2, offset=0)
    assert len(page1) == 2
    
    page2 = SubscriptionRepository.get_active_subscriptions(limit=2, offset=2)
    assert len(page2) == 1
    
    page_empty = SubscriptionRepository.get_active_subscriptions(limit=2, offset=3)
    assert len(page_empty) == 0

def test_retrieve_customer_subscription_history(session):
    """Tests retrieving all historical subscriptions for a user."""
    user, plan = setup_user_and_plan(session)
    
    # Sub 1 (cancelled)
    sub1 = SubscriptionRepository.purchase_subscription(user.id, {"plan_id": plan.id})
    SubscriptionRepository.cancel_subscription(user.id)
    
    # Sub 2 (active)
    sub2 = SubscriptionRepository.purchase_subscription(user.id, {"plan_id": plan.id})
    
    # History should contain both (sub2, sub1)
    history = SubscriptionRepository.retrieve_customer_subscription_history(user.id, limit=10, offset=0)
    
    assert len(history) == 2
   