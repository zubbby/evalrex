from rest_framework import serializers
from .models import Referral
from django.contrib.auth import get_user_model

User = get_user_model()


class ReferralSerializer(serializers.ModelSerializer):
    """Serializer for referrals."""
    referred_user_email = serializers.CharField(source='referred_user.email', read_only=True)
    referred_user_name = serializers.CharField(source='referred_user.full_name', read_only=True)
    bonus_earned = serializers.SerializerMethodField()
    
    class Meta:
        model = Referral
        fields = [
            'id', 'referred_user_email', 'referred_user_name',
            'bonus_earned', 'is_active', 'created_at'
        ]
    
    def get_bonus_earned(self, obj):
        return str(obj.bonus_earned)


class ReferralStatsSerializer(serializers.Serializer):
    """Serializer for referral statistics."""
    total_referrals = serializers.IntegerField()
    active_referrals = serializers.IntegerField()
    total_bonus_earned = serializers.CharField()
    awaiting_bonus_count = serializers.IntegerField()
    referral_code = serializers.CharField()
    referral_link = serializers.CharField()


class ReferredUserSerializer(serializers.ModelSerializer):
    """Serializer for referred users."""
    joined_at = serializers.DateTimeField(source='created_at', read_only=True)
    
    class Meta:
        model = User
        fields = ['full_name', 'email', 'joined_at']
