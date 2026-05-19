from rest_framework import serializers
from .models import DepositRequest


class DepositSerializer(serializers.ModelSerializer):
    """Serializer for deposits."""
    
    class Meta:
        model = DepositRequest
        fields = [
            'id', 'amount', 'reference', 'payment_method', 'network',
            'payment_notes', 'proof_of_payment', 'status',
            'admin_review_notes', 'approved_at', 'created_at'
        ]
        read_only_fields = ['id', 'reference', 'status', 'admin_review_notes', 'approved_at', 'created_at']


class CreateDepositSerializer(serializers.Serializer):
    """Serializer for creating deposit requests."""
    amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    payment_method = serializers.ChoiceField(
        choices=[
            ('bank_transfer', 'Bank Transfer'),
            ('usdt', 'USDT (Tether)'),
            ('btc', 'Bitcoin (BTC)'),
            ('eth', 'Ethereum (ETH)'),
        ]
    )
    network = serializers.CharField(required=False, allow_blank=True)
    payment_notes = serializers.CharField(required=False, allow_blank=True)
    
    def validate(self, data):
        from core.models import PaymentMethodConfig
        method = data['payment_method']
        cfg = PaymentMethodConfig.objects.filter(method=method, is_active=True).first()
        if not cfg:
            raise serializers.ValidationError({
                'payment_method': 'This payment method is not available for deposits yet. Choose another method or contact support.'
            })
        if method == 'bank_transfer':
            has_core = (cfg.bank_name or '').strip() and (cfg.account_number or '').strip()
            has_alt = (cfg.address or '').strip() and not has_core
            if not has_core and not has_alt:
                raise serializers.ValidationError({
                    'payment_method': 'Bank deposit details are not configured yet. Please contact support.'
                })
        else:
            if not (cfg.address or '').strip():
                raise serializers.ValidationError({
                    'payment_method': 'Deposit wallet address for this method is not configured yet. Please contact support.'
                })
        return data
    
    def validate_amount(self, value):
        from core.models import SiteConfiguration
        config = SiteConfiguration.get_config()
        
        if value < config.minimum_deposit:
            raise serializers.ValidationError(
                f'Minimum deposit amount is ${config.minimum_deposit}'
            )
        return value


class DepositListSerializer(serializers.ModelSerializer):
    """Simplified deposit list serializer."""
    
    class Meta:
        model = DepositRequest
        fields = [
            'id', 'amount', 'payment_method', 'status',
            'reference', 'created_at'
        ]


class AdminDepositReviewSerializer(serializers.Serializer):
    """Serializer for admin deposit review."""
    notes = serializers.CharField(required=False, allow_blank=True)
