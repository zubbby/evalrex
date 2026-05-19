from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import DepositRequest
from .serializers import (
    DepositSerializer, CreateDepositSerializer,
    DepositListSerializer, AdminDepositReviewSerializer
)


class DepositListView(generics.ListAPIView):
    """List user's deposit requests."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = DepositListSerializer
    
    def get_queryset(self):
        queryset = DepositRequest.objects.filter(user=self.request.user)
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset


class UserPendingDepositsView(generics.ListAPIView):
    """List current user's pending deposits."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = DepositListSerializer
    
    def get_queryset(self):
        return DepositRequest.objects.filter(user=self.request.user, status='pending')


class DepositDetailView(generics.RetrieveAPIView):
    """Get details of a specific deposit."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = DepositSerializer
    
    def get_queryset(self):
        return DepositRequest.objects.filter(user=self.request.user)


class CreateDepositView(APIView):
    """Create a new deposit request."""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = CreateDepositSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            deposit = DepositRequest.objects.create(
                user=request.user,
                amount=serializer.validated_data['amount'],
                payment_method=serializer.validated_data['payment_method'],
                network=serializer.validated_data.get('network', '') or '',
                payment_notes=serializer.validated_data.get('payment_notes', ''),
                proof_of_payment=request.FILES.get('proof_of_payment')
            )
            
            # Send deposit submitted email
            from emails.services import EmailService
            EmailService.send_deposit_submitted(request.user, deposit.amount, deposit.reference)
            
            return Response({
                'deposit': DepositSerializer(deposit).data,
                'message': 'Deposit request submitted successfully. It will be reviewed shortly.'
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# Admin views
class PendingDepositsListView(generics.ListAPIView):
    """List pending deposits for admin review."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = DepositSerializer
    
    def get_queryset(self):
        return DepositRequest.objects.filter(status='pending')


class ApproveDepositView(APIView):
    """Approve a deposit request."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def post(self, request, pk):
        try:
            deposit = DepositRequest.objects.get(pk=pk, status='pending')
        except DepositRequest.DoesNotExist:
            return Response(
                {'error': 'Deposit not found or already processed.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = AdminDepositReviewSerializer(data=request.data)
        if serializer.is_valid():
            deposit.approve(request.user, serializer.validated_data.get('notes', ''))
            
            # Send deposit approved email
            from emails.services import EmailService
            EmailService.send_deposit_approved(deposit.user, deposit.amount, deposit.reference)
            
            return Response({
                'message': 'Deposit approved successfully.',
                'deposit': DepositSerializer(deposit).data
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class RejectDepositView(APIView):
    """Reject a deposit request."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    
    def post(self, request, pk):
        try:
            deposit = DepositRequest.objects.get(pk=pk, status='pending')
        except DepositRequest.DoesNotExist:
            return Response(
                {'error': 'Deposit not found or already processed.'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = AdminDepositReviewSerializer(data=request.data)
        if serializer.is_valid():
            deposit.reject(request.user, serializer.validated_data.get('notes', ''))
            
            # Send deposit rejected email
            from emails.services import EmailService
            EmailService.send_deposit_rejected(deposit.user, deposit.amount, deposit.reference, serializer.validated_data.get('notes', ''))
            
            return Response({
                'message': 'Deposit rejected.',
                'deposit': DepositSerializer(deposit).data
            })
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
