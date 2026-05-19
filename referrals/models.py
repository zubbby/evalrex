from django.db import models
from django.conf import settings


class Referral(models.Model):
    """User referral relationships."""
    
    referrer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referral_relationships'
    )
    referred_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='referred_by_relationship'
    )
    
    # Bonus tracking
    bonus_earned = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Referral'
        verbose_name_plural = 'Referrals'
        unique_together = ['referrer', 'referred_user']
    
    def __str__(self):
        return f'{self.referrer.email} referred {self.referred_user.email}'
    
    def calculate_bonus(self, referred_investment_amount):
        """Calculate referral bonus based on investment."""
        from core.models import SiteConfiguration
        config = SiteConfiguration.get_config()
        
        # Get referral bonus percentage from plan or default
        bonus_percent = 5.00  # Default 5%
        bonus = (referred_investment_amount * bonus_percent) / 100
        
        self.bonus_earned += bonus
        self.save()
        
        return bonus

