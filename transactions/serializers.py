from rest_framework import serializers
from .models import Transaction


class TransactionSerializer(serializers.ModelSerializer):
    """Serializer for transactions."""
    
    class Meta:
        model = Transaction
        fields = [
            'id', 'amount', 'transaction_type', 'status',
            'reference', 'description', 'created_at'
        ]


class TransactionListSerializer(serializers.ModelSerializer):
    """Simplified transaction list serializer."""
    
    class Meta:
        model = Transaction
        fields = [
            'id', 'amount', 'transaction_type', 'status',
            'reference', 'created_at'
        ]
