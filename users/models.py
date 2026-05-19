from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    """Custom user manager for email-based authentication."""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    """Custom User model for Algotrade platform."""
    
    # Remove username field and use email instead
    username = None
    email = models.EmailField(_('email address'), unique=True)
    
    # Additional profile fields
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=50, blank=True)
    country = models.CharField(max_length=100, blank=True)
    
    # Financial fields
    balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00
    )
    total_invested = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00
    )
    total_earned = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00
    )
    total_withdrawn = models.DecimalField(
        max_digits=15, decimal_places=2, default=0.00
    )
    
    # Referral fields
    referral_code = models.CharField(max_length=20, unique=True, blank=True)
    referred_by = models.ForeignKey(
        'self', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='referrals'
    )
    
    # Status
    is_verified = models.BooleanField(default=False)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    email_verification_token = models.CharField(max_length=64, blank=True)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']
    
    objects = UserManager()
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return self.email
    
    def generate_referral_code(self):
        """Generate unique referral code."""
        import uuid
        code = str(uuid.uuid4())[:8].upper()
        while User.objects.filter(referral_code=code).exists():
            code = str(uuid.uuid4())[:8].upper()
        return code
    
    def generate_email_verification_token(self):
        """Generate email verification token."""
        import secrets
        self.email_verification_token = secrets.token_urlsafe(48)
        self.save()
        return self.email_verification_token
    
    def save(self, *args, **kwargs):
        if not self.referral_code:
            self.referral_code = self.generate_referral_code()
        if not self.first_name and self.full_name:
            names = self.full_name.split()
            self.first_name = names[0] if names else ''
            self.last_name = ' '.join(names[1:]) if len(names) > 1 else ''
        super().save(*args, **kwargs)


class UserProfile(models.Model):
    """Extended user profile information."""
    
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name='profile'
    )
    
    # Address
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    
    # Identity
    date_of_birth = models.DateField(null=True, blank=True)
    id_number = models.CharField(max_length=100, blank=True)
    id_document = models.ImageField(upload_to='id_documents/', blank=True)
    
    # Banking
    bank_name = models.CharField(max_length=255, blank=True)
    account_number = models.CharField(max_length=100, blank=True)
    account_holder_name = models.CharField(max_length=255, blank=True)
    
    # Crypto wallet
    crypto_wallet_address = models.CharField(max_length=255, blank=True)
    crypto_wallet_type = models.CharField(max_length=50, blank=True)
    
    # Email preferences
    email_notifications_enabled = models.BooleanField(default=True)
    email_deposit_updates = models.BooleanField(default=True)
    email_withdrawal_updates = models.BooleanField(default=True)
    email_investment_updates = models.BooleanField(default=True)
    email_profit_updates = models.BooleanField(default=True)
    email_referral_updates = models.BooleanField(default=True)
    
    # Meta
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
    
    def __str__(self):
        return f'Profile for {self.user.email}'

