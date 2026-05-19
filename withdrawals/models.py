from django.db import models, transaction
from django.db.models import F
from django.conf import settings
from django.utils import timezone
import uuid


class Withdrawal(models.Model):
    """User withdrawal requests."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    WITHDRAWAL_METHOD_CHOICES = [
        ('bank_transfer', 'Bank Transfer'),
        ('crypto', 'Cryptocurrency'),
        ('other', 'Other'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='withdrawals'
    )
    
    # Withdrawal details
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    reference = models.CharField(max_length=100, unique=True, blank=True)
    
    # Withdrawal method
    withdrawal_method = models.CharField(
        max_length=50, choices=WITHDRAWAL_METHOD_CHOICES, default='bank_transfer'
    )
    
    # Destination details
    bank_name = models.CharField(max_length=255, blank=True)
    account_number = models.CharField(max_length=100, blank=True)
    account_holder_name = models.CharField(max_length=255, blank=True)
    crypto_wallet_address = models.CharField(max_length=255, blank=True)
    crypto_wallet_type = models.CharField(max_length=50, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending'
    )
    
    # Admin review
    admin_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_withdrawals'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    # Processing
    processed_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Withdrawal'
        verbose_name_plural = 'Withdrawals'
    
    def __str__(self):
        return f'{self.user.email} - Withdrawal {self.amount}'
    
    def generate_reference(self):
        """Generate unique withdrawal reference."""
        return f'WDR-{uuid.uuid4().hex[:12].upper()}'
    
    def approve(self, admin_user, notes=''):
        """Approve withdrawal request atomically."""
        from transactions.models import Transaction
        
        if self.status != 'pending':
            raise ValueError('Only pending withdrawals can be approved')
        
        with transaction.atomic():
            self.status = 'approved'
            self.admin_notes = notes
            self.reviewed_by = admin_user
            self.reviewed_at = timezone.now()
            self.save()
            
            # Update the pending transaction to approved
            Transaction.objects.filter(
                related_object_type='Withdrawal',
                related_object_id=self.id,
                status='pending'
            ).update(status='approved', description=f'Withdrawal approved - {self.reference}')
        
        return True
    
    def reject(self, admin_user, notes=''):
        """Reject withdrawal request atomically."""
        from transactions.models import Transaction
        
        if self.status != 'pending':
            raise ValueError('Only pending withdrawals can be rejected')
        
        with transaction.atomic():
            self.status = 'rejected'
            self.admin_notes = notes
            self.reviewed_by = admin_user
            self.reviewed_at = timezone.now()
            self.save()
            
            # Refund user balance using F() to avoid race conditions
            User = type(self.user)
            User.objects.filter(pk=self.user.pk).update(
                balance=F('balance') + self.amount
            )
            self.user.refresh_from_db()
            
            # Create rejection transaction
            Transaction.objects.create(
                user=self.user,
                amount=self.amount,
                transaction_type='withdrawal',
                status='rejected',
                description=f'Withdrawal rejected - {self.reference}',
                related_object_type='Withdrawal',
                related_object_id=self.id
            )
        
        return True
    
    def complete(self):
        """Mark withdrawal as completed atomically."""
        from transactions.models import Transaction
        
        if self.status not in ['approved', 'processing']:
            raise ValueError('Only approved withdrawals can be completed')
        
        with transaction.atomic():
            self.status = 'completed'
            self.completed_at = timezone.now()
            self.save()
            
            # Update user stats using F() to avoid race conditions
            User = type(self.user)
            User.objects.filter(pk=self.user.pk).update(
                total_withdrawn=F('total_withdrawn') + self.amount
            )
            self.user.refresh_from_db()
            
            # Create completed transaction
            Transaction.objects.create(
                user=self.user,
                amount=self.amount,
                transaction_type='withdrawal',
                status='completed',
                description=f'Withdrawal completed - {self.reference}',
                related_object_type='Withdrawal',
                related_object_id=self.id
            )
        
        return True
    
    def save(self, *args, **kwargs):
        is_new = not self.pk
        
        if not self.reference:
            self.reference = self.generate_reference()
        
        # Deduct balance on creation atomically
        if is_new:
            from transactions.models import Transaction
            
            with transaction.atomic():
                # Re-fetch user with lock to check balance
                User = type(self.user)
                user_locked = User.objects.select_for_update().get(pk=self.user.pk)
                
                if user_locked.balance < self.amount:
                    raise ValueError('Insufficient balance')
                
                # Deduct balance using F()
                User.objects.filter(pk=self.user.pk).update(
                    balance=F('balance') - self.amount
                )
                self.user.refresh_from_db()
                
                super().save(*args, **kwargs)
                
                # Create pending transaction
                Transaction.objects.create(
                    user=self.user,
                    amount=self.amount,
                    transaction_type='withdrawal',
                    status='pending',
                    description=f'Withdrawal request - {self.reference}',
                    related_object_type='Withdrawal',
                    related_object_id=self.id
                )
        else:
            super().save(*args, **kwargs)

