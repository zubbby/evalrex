from rest_framework import generics, permissions
from .models import Transaction
from .serializers import TransactionSerializer, TransactionListSerializer


class TransactionListView(generics.ListAPIView):
    """List user's transactions."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = TransactionListSerializer
    
    def get_queryset(self):
        queryset = Transaction.objects.filter(user=self.request.user)
        
        # Filter by type
        transaction_type = self.request.query_params.get('type')
        if transaction_type:
            queryset = queryset.filter(transaction_type=transaction_type)
        
        # Filter by status
        status = self.request.query_params.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset


class TransactionDetailView(generics.RetrieveAPIView):
    """Get details of a specific transaction."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = TransactionSerializer
    
    def get_queryset(self):
        return Transaction.objects.filter(user=self.request.user)
