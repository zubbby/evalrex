from django.db import models
from django.core.validators import MinValueValidator
from django.conf import settings


class InvestmentPlan(models.Model):
    """Investment plans available on the platform."""
    
    PLAN_TYPE_CHOICES = [
        ('short', 'Short-term'),
        ('long', 'Long-term'),
    ]
    
    name = models.CharField(max_length=100)
    plan_type = models.CharField(max_length=10, choices=PLAN_TYPE_CHOICES)
    
    # Amount range
    min_amount = models.DecimalField(
        max_digits=15, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    max_amount = models.DecimalField(
        max_digits=15, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    # Returns
    daily_return_percent = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    duration_days = models.IntegerField(validators=[MinValueValidator(1)])
    
    # Deposit bonus for the investor
    deposit_bonus_percent = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0)]
    )
    # One-time welcome bonus (USD) credited when an investment is opened on this plan
    welcome_bonus_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=0,
        validators=[MinValueValidator(0)]
    )
    
    # Calculated total return
    total_return_percent = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    
    # Display
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['plan_type', 'min_amount']
        verbose_name = 'Investment Plan'
        verbose_name_plural = 'Investment Plans'
    
    def __str__(self):
        return f'{self.name} ({self.plan_type})'
    
    def calculate_total_return(self):
        """Calculate total return percentage for the plan duration."""
        return self.daily_return_percent * self.duration_days
    
    def save(self, *args, **kwargs):
        # Auto-calculate total return
        self.total_return_percent = self.calculate_total_return()
        super().save(*args, **kwargs)


class Investment(models.Model):
    """User investment records."""
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='investments'
    )
    plan = models.ForeignKey(
        InvestmentPlan,
        on_delete=models.PROTECT,
        related_name='investments'
    )
    
    # Investment details
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    daily_return = models.DecimalField(max_digits=15, decimal_places=2)
    total_return = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Dates
    start_date = models.DateTimeField(auto_now_add=True)
    end_date = models.DateTimeField()
    
    # Status
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='active'
    )
    
    # Tracking
    total_earned = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00
    )
    last_payout_date = models.DateTimeField(null=True, blank=True)
    welcome_bonus_applied = models.DecimalField(
        max_digits=15, decimal_places=2, default=0,
        validators=[MinValueValidator(0)]
    )
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Investment'
        verbose_name_plural = 'Investments'
    
    def __str__(self):
        return f'{self.user.email} - {self.plan.name}'
    
    def calculate_daily_return(self):
        """Calculate daily return amount."""
        return (self.amount * self.plan.daily_return_percent) / 100
    
    def calculate_total_return_amount(self):
        """Calculate total return amount for the investment."""
        return self.daily_return * self.plan.duration_days
    
    def save(self, *args, **kwargs):
        # Calculate returns on creation
        if not self.pk:
            self.daily_return = self.calculate_daily_return()
            self.total_return = self.calculate_total_return_amount()
        super().save(*args, **kwargs)

