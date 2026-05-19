from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.utils import timezone
from django.db import transaction
from django.db.models import F
from datetime import timedelta
from decimal import Decimal
from .models import InvestmentPlan, Investment
from .serializers import (
    InvestmentPlanSerializer, InvestmentSerializer,
    AutoInvestSerializer, InvestmentListSerializer
)
from .services import build_investment_preview, resolve_plan_for_balance


class InvestmentPlanListView(generics.ListAPIView):
    """List all active investment plans."""
    permission_classes = [permissions.AllowAny]
    serializer_class = InvestmentPlanSerializer

    def get_queryset(self):
        return InvestmentPlan.objects.filter(is_active=True).order_by('min_amount')


class InvestmentPlanDetailView(generics.RetrieveAPIView):
    """Get details of a specific investment plan."""
    permission_classes = [permissions.AllowAny]
    serializer_class = InvestmentPlanSerializer
    queryset = InvestmentPlan.objects.filter(is_active=True)


class InvestmentPreviewView(APIView):
    """Preview full-balance automated investment (plan, bonus, daily earnings)."""
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(build_investment_preview(request.user))


class InvestmentListView(generics.ListAPIView):
    """List user's investments."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = InvestmentListSerializer

    def get_queryset(self):
        return Investment.objects.filter(
            user=self.request.user
        ).select_related('plan').order_by('-created_at')


class InvestmentDetailView(generics.RetrieveAPIView):
    """Get details of a specific investment."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = InvestmentSerializer

    def get_queryset(self):
        return Investment.objects.filter(
            user=self.request.user
        ).select_related('plan')


class CreateInvestmentView(APIView):
    """Create a full-balance automated investment (plan matched from balance)."""
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = AutoInvestSerializer(data=request.data or {})
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        from django.contrib.auth import get_user_model
        from transactions.models import Transaction
        User = get_user_model()
        referral_email_payload = None

        with transaction.atomic():
            user_locked = User.objects.select_for_update().get(pk=request.user.pk)

            if Investment.objects.filter(user=user_locked, status='active').exists():
                return Response(
                    {
                        'error': 'You already have an active investment. '
                        'Reinvest your balance after it matures.'
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            balance = user_locked.balance
            plan = resolve_plan_for_balance(balance)
            if plan is None:
                return Response(
                    {
                        'error': 'Your balance does not qualify for an investment plan. '
                        'A minimum of $100 is required.'
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            amount = balance
            welcome_bonus = plan.welcome_bonus_amount or Decimal('0')

            end_date = timezone.now() + timedelta(days=plan.duration_days)
            investment = Investment(
                user=request.user,
                plan=plan,
                amount=amount,
                end_date=end_date,
                welcome_bonus_applied=welcome_bonus,
            )
            investment.save()

            # Deduct full principal, then credit welcome bonus (single balance update)
            User.objects.filter(pk=request.user.pk).update(
                balance=F('balance') - amount + welcome_bonus,
                total_invested=F('total_invested') + amount,
            )
            request.user.refresh_from_db()

            Transaction.objects.create(
                user=request.user,
                amount=amount,
                transaction_type='investment',
                status='completed',
                description=f'Automated full-balance investment — {plan.name}',
                related_object_type='Investment',
                related_object_id=investment.id,
            )

            if welcome_bonus > 0:
                Transaction.objects.create(
                    user=request.user,
                    amount=welcome_bonus,
                    transaction_type='bonus',
                    status='completed',
                    description=f'Welcome bonus — {plan.name}',
                    related_object_type='Investment',
                    related_object_id=investment.id,
                )

            if request.user.referred_by:
                referrer = request.user.referred_by
                referral_bonus = amount * Decimal('0.05')

                User.objects.filter(pk=referrer.pk).update(
                    balance=F('balance') + referral_bonus,
                    total_earned=F('total_earned') + referral_bonus,
                )

                from referrals.models import Referral
                try:
                    ref = Referral.objects.get(
                        referrer=referrer,
                        referred_user=request.user,
                    )
                    ref.bonus_earned += referral_bonus
                    ref.save()
                except Referral.DoesNotExist:
                    pass

                Transaction.objects.create(
                    user=referrer,
                    amount=referral_bonus,
                    transaction_type='referral',
                    status='completed',
                    description=(
                        f'Referral bonus from {request.user.email} '
                        f'investment of ${amount}'
                    ),
                    related_object_type='Investment',
                    related_object_id=investment.id,
                )
                referral_email_payload = (referrer, referral_bonus, request.user.email)

        investment.refresh_from_db()

        from emails.services import EmailService
        try:
            EmailService.send_investment_created(
                request.user,
                amount,
                plan.name,
                plan.daily_return_percent,
                plan.duration_days,
            )
        except Exception:
            pass
        if referral_email_payload:
            referrer, referral_bonus, referred_email = referral_email_payload
            try:
                EmailService.send_referral_bonus(
                    referrer, referral_bonus, referred_email
                )
            except Exception:
                pass

        return Response(
            {
                'investment': InvestmentSerializer(investment).data,
                'message': (
                    f'Investment activated: full balance deployed to {plan.name}.'
                ),
            },
            status=status.HTTP_201_CREATED,
        )
