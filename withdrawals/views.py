from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Withdrawal
from .serializers import (
    WithdrawalSerializer, CreateWithdrawalSerializer,
    WithdrawalListSerializer, AdminWithdrawalReviewSerializer
)


class WithdrawalListView(generics.ListAPIView):
    """List user's withdrawal requests."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = WithdrawalListSerializer
    
    def get_queryset(self):
        # Force fresh data by selecting related and using distinct
        return Withdrawal.objects.filter(
            user=self.request.user
        ).order_by('-created_at')


class WithdrawalDetailView(generics.RetrieveAPIView):
    """Get details of a specific withdrawal."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = WithdrawalSerializer
    
    def get_queryset(self):
        return Withdrawal.objects.filter(user=self.request.user)


class CreateWithdrawalView(APIView):
    """Create a new withdrawal request."""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = CreateWithdrawalSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            try:
                withdrawal_method = serializer.validated_data['withdrawal_method']
                bank_name = serializer.validated_data.get('bank_name', '') or ''
                account_number = serializer.validated_data.get('account_number', '') or ''
                account_holder_name = serializer.validated_data.get('account_holder_name', '') or ''
                crypto_wallet_address = serializer.validated_data.get('crypto_wallet_address', '') or ''
                crypto_wallet_type = serializer.validated_data.get('crypto_wallet_type', '') or ''
                
                withdrawal = Withdrawal.objects.create(
                    user=request.user,
                    amount=serializer.validated_data['amount'],
                    withdrawal_method=withdrawal_method,
                    bank_name=bank_name,
                    account_number=account_number,
                    account_holder_name=account_holder_name,
                    crypto_wallet_address=crypto_wallet_address,
                    crypto_wallet_type=crypto_wallet_type
                )
                
                # Send withdrawal submitted email
                from emails.services import EmailService
                EmailService.send_withdrawal_submitted(request.user, withdrawal.amount, withdrawal.reference)
                
                return Response({
                    'withdrawal': WithdrawalSerializer(withdrawal).data,
                    'message': 'Withdrawal request submitted successfully. It will be processed shortly.'
                }, status=status.HTTP_201_CREATED)
            except ValueError as e:
                return Response(
                    {'error': str(e)},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Admin views
class PendingWithdrawalsListView(generics.ListAPIView):
    """List pending withdrawals for admin review."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = WithdrawalSerializer
    
    def get_queryset(self):
        return Withdrawal.objects.filter(status='pending')


class ApproveWithdrawalView(APIView):
    """Approve a withdrawal request."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def post(self, request, pk):
        try:
            withdrawal = Withdrawal.objects.get(pk=pk, status='pending')
        except Withdrawal.DoesNotExist:
            return Response(
                {'error': 'Withdrawal not found or already processed.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = AdminWithdrawalReviewSerializer(data=request.data)
        if serializer.is_valid():
            withdrawal.approve(request.user, serializer.validated_data.get('notes', ''))
            
            # Send withdrawal approved email
            from emails.services import EmailService
            EmailService.send_withdrawal_approved(withdrawal.user, withdrawal.amount, withdrawal.reference)
            
            return Response({
                'message': 'Withdrawal approved successfully.',
                'withdrawal': WithdrawalSerializer(withdrawal).data
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RejectWithdrawalView(APIView):
    """Reject a withdrawal request."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def post(self, request, pk):
        try:
            withdrawal = Withdrawal.objects.get(pk=pk, status='pending')
        except Withdrawal.DoesNotExist:
            return Response(
                {'error': 'Withdrawal not found or already processed.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = AdminWithdrawalReviewSerializer(data=request.data)
        if serializer.is_valid():
            withdrawal.reject(request.user, serializer.validated_data.get('notes', ''))
            
            # Send withdrawal rejected email
            from emails.services import EmailService
            EmailService.send_withdrawal_rejected(withdrawal.user, withdrawal.amount, withdrawal.reference, serializer.validated_data.get('notes', ''))
            
            return Response({
                'message': 'Withdrawal rejected and amount refunded.',
                'withdrawal': WithdrawalSerializer(withdrawal).data
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class CompleteWithdrawalView(APIView):
    """Mark a withdrawal as completed."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def post(self, request, pk):
        try:
            withdrawal = Withdrawal.objects.get(pk=pk, status__in=['approved', 'processing'])
        except Withdrawal.DoesNotExist:
            return Response(
                {'error': 'Withdrawal not found or cannot be completed.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        withdrawal.complete()
        
        # Send withdrawal completed email
        from emails.services import EmailService
        EmailService.send_withdrawal_completed(withdrawal.user, withdrawal.amount, withdrawal.reference)
        
        return Response({
            'message': 'Withdrawal marked as completed.',
            'withdrawal': WithdrawalSerializer(withdrawal).data
        })
