from rest_framework import serializers
from .models import Withdrawal


class WithdrawalSerializer(serializers.ModelSerializer):
    """Serializer for withdrawals."""
    
    class Meta:
        model = Withdrawal
        fields = [
            'id', 'amount', 'reference', 'withdrawal_method',
            'bank_name', 'account_number', 'account_holder_name',
            'crypto_wallet_address', 'crypto_wallet_type',
            'status', 'admin_notes', 'created_at', 'completed_at'
        ]
        read_only_fields = ['id', 'reference', 'status', 'admin_notes', 'created_at', 'completed_at']


class CreateWithdrawalSerializer(serializers.Serializer):
    """Serializer for creating withdrawal requests."""
    amount = serializers.DecimalField(max_digits=15, decimal_places=2)
    withdrawal_method = serializers.ChoiceField(
        choices=['bank_transfer', 'crypto', 'other']
    )
    password = serializers.CharField(write_only=True)
    # Payout destination for this request (choose any account; not limited to profile)
    bank_name = serializers.CharField(required=False, allow_blank=True, max_length=255)
    account_number = serializers.CharField(required=False, allow_blank=True, max_length=100)
    account_holder_name = serializers.CharField(required=False, allow_blank=True, max_length=255)
    crypto_wallet_address = serializers.CharField(required=False, allow_blank=True, max_length=255)
    crypto_wallet_type = serializers.CharField(required=False, allow_blank=True, max_length=50)
    
    def validate_amount(self, value):
        from core.models import SiteConfiguration
        config = SiteConfiguration.get_config()
        
        if value < config.minimum_withdrawal:
            raise serializers.ValidationError(
                f'Minimum withdrawal amount is ${config.minimum_withdrawal}'
            )
        return value
    
    def validate(self, data):
        user = self.context['request'].user
        
        # Verify password
        if not user.check_password(data.get('password', '')):
            raise serializers.ValidationError({'password': 'Incorrect password.'})
        
        if user.balance < data['amount']:
            raise serializers.ValidationError({
                'amount': 'Insufficient balance for this withdrawal.'
            })
        
        method = data['withdrawal_method']
        
        if method == 'bank_transfer':
            bn = (data.get('bank_name') or '').strip()
            an = (data.get('account_number') or '').strip()
            ah = (data.get('account_holder_name') or '').strip()
            if not bn:
                raise serializers.ValidationError({'bank_name': 'Bank name is required.'})
            if not an:
                raise serializers.ValidationError({'account_number': 'Account number is required.'})
            if not ah:
                raise serializers.ValidationError({'account_holder_name': 'Account holder name is required.'})
            data['bank_name'] = bn
            data['account_number'] = an
            data['account_holder_name'] = ah
            data['crypto_wallet_address'] = ''
            data['crypto_wallet_type'] = ''
        
        elif method == 'crypto':
            addr = (data.get('crypto_wallet_address') or '').strip()
            wtype = (data.get('crypto_wallet_type') or '').strip()
            if not addr:
                raise serializers.ValidationError({'crypto_wallet_address': 'Wallet address is required.'})
            if not wtype:
                raise serializers.ValidationError({'crypto_wallet_type': 'Wallet type or network is required.'})
            data['crypto_wallet_address'] = addr
            data['crypto_wallet_type'] = wtype
            data['bank_name'] = ''
            data['account_number'] = ''
            data['account_holder_name'] = ''
        
        else:
            data['bank_name'] = ''
            data['account_number'] = ''
            data['account_holder_name'] = ''
            data['crypto_wallet_address'] = ''
            data['crypto_wallet_type'] = ''
        
        return data


class WithdrawalListSerializer(serializers.ModelSerializer):
    """Simplified withdrawal list serializer."""
    
    class Meta:
        model = Withdrawal
        fields = [
            'id', 'amount', 'withdrawal_method', 'status',
            'reference', 'created_at'
        ]


class AdminWithdrawalReviewSerializer(serializers.Serializer):
    """Serializer for admin withdrawal review."""
    notes = serializers.CharField(required=False, allow_blank=True)
