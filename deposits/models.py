from django.db import models, transaction
from django.db.models import F
from django.conf import settings
from django.utils import timezone
import uuid


class DepositRequest(models.Model):
    """User deposit requests requiring admin approval."""
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='deposit_requests'
    )
    
    # Deposit details
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    reference = models.CharField(max_length=100, unique=True, blank=True)
    
    # Payment proof
    proof_of_payment = models.ImageField(
        upload_to='deposit_proofs/%Y/%m/',
        blank=True,
        help_text='Receipt or payment confirmation image'
    )
    payment_method = models.CharField(
        max_length=50,
        choices=[
            ('bank_transfer', 'Bank Transfer'),
            ('usdt', 'USDT (Tether)'),
            ('btc', 'Bitcoin (BTC)'),
            ('eth', 'Ethereum (ETH)'),
        ],
        default='bank_transfer'
    )
    
    # Crypto network (when applicable)
    network = models.CharField(
        max_length=20,
        blank=True,
        help_text='Blockchain network used for crypto deposit'
    )
    payment_notes = models.TextField(
        blank=True,
        help_text='Additional payment information'
    )
    
    # Status
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default='pending'
    )
    
    # Admin review
    admin_review_notes = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_deposits'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Deposit Request'
        verbose_name_plural = 'Deposit Requests'
    
    def __str__(self):
        return f'{self.user.email} - Deposit {self.amount}'
    
    def generate_reference(self):
        """Generate unique deposit reference."""
        return f'DEP-{uuid.uuid4().hex[:12].upper()}'
    
    def approve(self, admin_user, notes=''):
        """Approve deposit request atomically."""
        from transactions.models import Transaction
        
        if self.status != 'pending':
            raise ValueError('Only pending deposits can be approved')
        
        with transaction.atomic():
            # Lock the user row to prevent race conditions
            User = type(self.user)
            user_locked = User.objects.select_for_update().get(pk=self.user.pk)
            
            self.status = 'approved'
            self.admin_review_notes = notes
            self.reviewed_by = admin_user
            self.approved_at = timezone.now()
            self.save()
            
            # Update user balance using F() to avoid race conditions
            User.objects.filter(pk=self.user.pk).update(
                balance=F('balance') + self.amount
            )
            
            # Refresh user to get updated balance
            self.user.refresh_from_db()
            
            # Create completed transaction
            Transaction.objects.create(
                user=self.user,
                amount=self.amount,
                transaction_type='deposit',
                status='completed',
                description=f'Deposit approved - {self.reference}',
                related_object_type='DepositRequest',
                related_object_id=self.id
            )
        
        return True
    
    def reject(self, admin_user, notes=''):
        """Reject deposit request atomically."""
        if self.status != 'pending':
            raise ValueError('Only pending deposits can be rejected')
        
        with transaction.atomic():
            self.status = 'rejected'
            self.admin_review_notes = notes
            self.reviewed_by = admin_user
            self.rejected_at = timezone.now()
            self.save()
        
        return True
    
    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = self.generate_reference()
        super().save(*args, **kwargs)

