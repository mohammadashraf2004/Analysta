from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import UpgradeRequest, UserOut, PlanOut

router = APIRouter(prefix="/billing", tags=["billing"])

PLANS = [
    PlanOut(id="free", name="Free", price="$0", features=["Up to 3 datasets", "Auto-profiling & charts", "Data-quality checks"]),
    PlanOut(id="pro", name="Pro", price="$19/mo", features=["Unlimited datasets", "AI-generated insights", "Unlimited share links"]),
    PlanOut(id="team", name="Team", price="$49/mo", features=["Everything in Pro", "Shared workspace", "Priority support"]),
]


@router.get("/plans", response_model=list[PlanOut])
async def list_plans():
    return PLANS


@router.post("/upgrade", response_model=UserOut)
async def upgrade_plan(
    payload: UpgradeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Mock upgrade — no payment is taken. To wire up real billing:
    1. On this endpoint, create a Stripe Checkout Session instead of updating
       the plan directly, and return its URL for the client to redirect to.
    2. Add a POST /billing/webhook endpoint that verifies the Stripe signature
       and, on `checkout.session.completed` / `customer.subscription.updated`,
       updates `current_user.plan` from the event payload.
    3. Store `stripe_customer_id` / `stripe_subscription_id` on the User model.
    """
    current_user.plan = payload.plan
    await db.commit()
    await db.refresh(current_user)
    return UserOut.model_validate(current_user)
