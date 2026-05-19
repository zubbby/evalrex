from rest_framework import serializers
from .models import InvestmentPlan, Investment


class InvestmentPlanSerializer(serializers.ModelSerializer):
    """Serializer for investment plans."""

    daily_return = serializers.DecimalField(
        source='daily_return_percent',
        max_digits=5, decimal_places=2,
        read_only=True
    )

    class Meta:
        model = InvestmentPlan
        fields = [
            'id', 'name', 'plan_type', 'description', 'icon',
            'min_amount', 'max_amount',
            'daily_return', 'daily_return_percent',
            'duration_days',
            'deposit_bonus_percent', 'welcome_bonus_amount',
            'total_return_percent',
            'is_active'
        ]


class InvestmentSerializer(serializers.ModelSerializer):
    """Serializer for investments."""

    plan = InvestmentPlanSerializer(read_only=True)
    days_elapsed = serializers.SerializerMethodField()
    days_remaining = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()

    class Meta:
        model = Investment
        fields = [
            'id', 'plan', 'amount',
            'daily_return', 'total_return',
            'welcome_bonus_applied',
            'start_date', 'end_date', 'status',
            'total_earned', 'last_payout_date',
            'created_at', 'days_elapsed', 'days_remaining', 'progress_percentage'
        ]
        read_only_fields = [
            'id', 'daily_return', 'total_return', 'welcome_bonus_applied',
            'start_date', 'end_date', 'status', 'total_earned',
            'last_payout_date', 'created_at'
        ]

    def get_days_elapsed(self, obj):
        from django.utils import timezone
        elapsed_hours = (timezone.now() - obj.start_date).total_seconds() / 3600
        return max(0, elapsed_hours / 24)

    def get_days_remaining(self, obj):
        from django.utils import timezone
        remaining_hours = (obj.end_date - timezone.now()).total_seconds() / 3600
        return max(0, remaining_hours / 24)

    def get_progress_percentage(self, obj):
        from django.utils import timezone
        total_hours = obj.plan.duration_days * 24
        elapsed_hours = (timezone.now() - obj.start_date).total_seconds() / 3600
        if total_hours > 0:
            return min(100, int((elapsed_hours / total_hours) * 100))
        return 0


class AutoInvestSerializer(serializers.Serializer):
    """Optional body for full-balance automated investment (ignored)."""
    pass


class InvestmentListSerializer(serializers.ModelSerializer):
    """Simplified investment list serializer."""

    plan = InvestmentPlanSerializer(read_only=True)
    days_elapsed = serializers.SerializerMethodField()
    days_remaining = serializers.SerializerMethodField()
    progress_percentage = serializers.SerializerMethodField()

    class Meta:
        model = Investment
        fields = [
            'id', 'plan', 'amount',
            'daily_return', 'total_return',
            'welcome_bonus_applied',
            'start_date', 'end_date', 'status', 'total_earned',
            'days_elapsed', 'days_remaining', 'progress_percentage'
        ]

    def get_days_elapsed(self, obj):
        from django.utils import timezone
        elapsed_hours = (timezone.now() - obj.start_date).total_seconds() / 3600
        return max(0, elapsed_hours / 24)

    def get_days_remaining(self, obj):
        from django.utils import timezone
        remaining_hours = (obj.end_date - timezone.now()).total_seconds() / 3600
        return max(0, remaining_hours / 24)

    def get_progress_percentage(self, obj):
        from django.utils import timezone
        total_hours = obj.plan.duration_days * 24
        elapsed_hours = (timezone.now() - obj.start_date).total_seconds() / 3600
        if total_hours > 0:
            return min(100, int((elapsed_hours / total_hours) * 100))
        return 0
