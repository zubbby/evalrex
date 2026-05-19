from django.contrib import admin
from .models import InvestmentPlan, Investment


@admin.register(InvestmentPlan)
class InvestmentPlanAdmin(admin.ModelAdmin):
    list_display = [
        'name', 'plan_type', 'min_amount', 'max_amount',
        'daily_return_percent', 'welcome_bonus_amount', 'duration_days', 'is_active',
    ]
    list_filter = ['plan_type', 'is_active']
    search_fields = ['name', 'description']
    list_editable = ['is_active']


@admin.register(Investment)
class InvestmentAdmin(admin.ModelAdmin):
    list_display = ['user', 'plan', 'amount', 'status', 'daily_return', 'start_date', 'end_date']
    list_filter = ['status', 'plan__plan_type', 'start_date']
    search_fields = ['user__email', 'plan__name']
    date_hierarchy = 'start_date'
