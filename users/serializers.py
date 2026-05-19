from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import UserProfile

User = get_user_model()


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for user profile."""
    
    class Meta:
        model = UserProfile
        fields = [
            'address', 'city', 'state', 'postal_code',
            'date_of_birth', 'id_number',
            'bank_name', 'account_number', 'account_holder_name',
            'crypto_wallet_address', 'crypto_wallet_type',
            'email_notifications_enabled', 'email_deposit_updates',
            'email_withdrawal_updates', 'email_investment_updates',
            'email_profit_updates', 'email_referral_updates',
        ]


class UserSerializer(serializers.ModelSerializer):
    """Serializer for user data."""
    profile = UserProfileSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'full_name', 'phone', 'country',
            'balance', 'total_invested', 'total_earned', 'total_withdrawn',
            'referral_code', 'is_verified', 'email_verified_at', 'created_at',
            'profile'
        ]
        read_only_fields = ['id', 'balance', 'total_invested', 'total_earned', 'total_withdrawn', 'referral_code', 'is_verified', 'email_verified_at', 'created_at']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for user registration."""
    password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)
    referral_code = serializers.CharField(required=False, allow_blank=True)
    
    class Meta:
        model = User
        fields = ['full_name', 'email', 'password', 'confirm_password', 'referral_code']
    
    def validate(self, data):
        if data['password'] != data['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        return data
    
    def create(self, validated_data):
        validated_data.pop('confirm_password')
        referral_code = validated_data.pop('referral_code', None)
        
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            full_name=validated_data['full_name']
        )
        
        # Create user profile
        UserProfile.objects.create(user=user)
        
        # Handle referral (case-insensitive code, no self-referral)
        if referral_code:
            code = referral_code.strip()
            if code:
                from django.db import IntegrityError
                from referrals.models import Referral

                referrer = User.objects.filter(referral_code__iexact=code).first()
                if referrer and referrer.pk != user.pk:
                    try:
                        Referral.objects.create(referrer=referrer, referred_user=user)
                        user.referred_by = referrer
                        user.save(update_fields=['referred_by'])
                    except IntegrityError:
                        # Referred user already linked elsewhere (should not happen on new user)
                        pass

        return user


class UserLoginSerializer(serializers.Serializer):
    """Serializer for user login."""
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class UserUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating user profile."""
    profile = UserProfileSerializer()
    
    class Meta:
        model = User
        fields = ['full_name', 'phone', 'country', 'profile']
    
    def update(self, instance, validated_data):
        profile_data = validated_data.pop('profile', {})
        
        # Update user fields
        instance.full_name = validated_data.get('full_name', instance.full_name)
        instance.phone = validated_data.get('phone', instance.phone)
        instance.country = validated_data.get('country', instance.country)
        instance.save()
        
        # Update profile fields
        profile, created = UserProfile.objects.get_or_create(user=instance)
        for attr, value in profile_data.items():
            setattr(profile, attr, value)
        profile.save()
        
        return instance


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, min_length=8)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, data):
        if data['new_password'] != data['confirm_password']:
            raise serializers.ValidationError({'confirm_password': 'Passwords do not match.'})
        return data
