"""Full-balance automated investment: plan resolution and preview."""
from decimal import Decimal
from typing import Optional

from .models import Investment, InvestmentPlan

MIN_QUALIFYING_BALANCE = Decimal('100.00')


def resolve_plan_for_balance(balance: Decimal) -> Optional[InvestmentPlan]:
    """Pick the highest-yield plan the balance falls into (non-overlapping tiers)."""
    if balance < MIN_QUALIFYING_BALANCE:
        return None
    return (
        InvestmentPlan.objects.filter(
            is_active=True,
            min_amount__lte=balance,
            max_amount__gte=balance,
        )
        .order_by('-daily_return_percent', '-min_amount')
        .first()
    )


def build_investment_preview(user) -> dict:
    """Serializable preview for UI (no balance lock required)."""
    balance = user.balance
    has_active = Investment.objects.filter(user=user, status='active').exists()
    plan = resolve_plan_for_balance(balance) if not has_active else None

    if has_active:
        return {
            'eligible': False,
            'has_active_investment': True,
            'balance': str(balance),
            'min_balance_required': str(MIN_QUALIFYING_BALANCE),
            'plan': None,
            'welcome_bonus_amount': '0.00',
            'expected_daily_earnings': '0.00',
            'daily_return_percent': None,
            'message': 'You already have an active investment. Reinvest when it matures.',
        }

    if plan is None:
        return {
            'eligible': False,
            'has_active_investment': False,
            'balance': str(balance),
            'min_balance_required': str(MIN_QUALIFYING_BALANCE),
            'plan': None,
            'welcome_bonus_amount': '0.00',
            'expected_daily_earnings': '0.00',
            'daily_return_percent': None,
            'message': (
                f'A minimum balance of ${MIN_QUALIFYING_BALANCE} is required to qualify '
                'for an investment plan.'
            ),
        }

    daily_amt = (balance * plan.daily_return_percent / Decimal('100')).quantize(Decimal('0.01'))
    bonus = plan.welcome_bonus_amount or Decimal('0')

    return {
        'eligible': True,
        'has_active_investment': False,
        'balance': str(balance),
        'min_balance_required': str(MIN_QUALIFYING_BALANCE),
        'plan': {
            'id': plan.id,
            'name': plan.name,
            'plan_type': plan.plan_type,
            'min_amount': str(plan.min_amount),
            'max_amount': str(plan.max_amount),
            'daily_return_percent': str(plan.daily_return_percent),
            'duration_days': plan.duration_days,
            'welcome_bonus_amount': str(bonus),
            'description': plan.description,
        },
        'welcome_bonus_amount': str(bonus),
        'expected_daily_earnings': str(daily_amt),
        'daily_return_percent': str(plan.daily_return_percent),
        'message': '',
    }
