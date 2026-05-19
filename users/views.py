from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.db.models import Sum, Count
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    UserLoginSerializer,
    UserRegistrationSerializer,
    UserSerializer,
    UserUpdateSerializer,
)

User = get_user_model()


class RegisterView(APIView):
    """User registration endpoint."""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            token, created = Token.objects.get_or_create(user=user)
            
            # Send verification email
            from emails.services import EmailService
            EmailService.send_verification_email(user)
            
            return Response({
                'user': UserSerializer(user).data,
                'token': token.key,
                'message': 'Registration successful. Welcome!'
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    """User login endpoint."""
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']
            
            user = authenticate(request, username=email, password=password)
            
            if user:
                token, created = Token.objects.get_or_create(user=user)
                return Response({
                    'user': UserSerializer(user).data,
                    'token': token.key,
                    'message': 'Login successful.'
                })
            
            return Response({
                'error': 'Invalid email or password. Please try again.'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class PasswordResetRequestView(APIView):
    """Request a password reset email (always responds generically for privacy)."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email'].strip().lower()
        generic = {
            'message': 'If an account exists for this email, password reset instructions have been sent.',
        }

        try:
            user = User.objects.get(email__iexact=email)
        except User.DoesNotExist:
            return Response(generic)

        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        base = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000').rstrip('/')
        reset_url = f'{base}/reset-password?uid={uid}&token={token}'

        from emails.services import EmailService
        EmailService.send_password_reset(user, reset_url)

        return Response(generic)


class PasswordResetConfirmView(APIView):
    """Confirm password reset with uid + token from email link."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        uid = serializer.validated_data['uid']
        token = serializer.validated_data['token']
        new_password = serializer.validated_data['new_password']

        try:
            uid_str = force_str(urlsafe_base64_decode(uid))
            user = User.objects.get(pk=uid_str)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            return Response(
                {'error': 'Invalid or expired reset link.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not default_token_generator.check_token(user, token):
            return Response(
                {'error': 'Invalid or expired reset link.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(new_password)
        user.save()
        return Response({'message': 'Your password has been reset. You can log in with your new password.'})


class LogoutView(APIView):
    """User logout endpoint."""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        request.user.auth_token.delete()
        return Response({'message': 'Logout successful.'})


class MeView(APIView):
    """Get current user profile."""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class ProfileView(APIView):
    """Get and update user profile."""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    def patch(self, request):
        serializer = UserUpdateSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'user': UserSerializer(request.user).data,
                'message': 'Profile updated successfully.'
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class DashboardStatsView(APIView):
    """Get dashboard stats derived from user balance, transactions, and investments."""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        from transactions.models import Transaction
        from investments.models import Investment
        from deposits.models import DepositRequest
        from withdrawals.models import Withdrawal
        from django.db.models import Sum
        
        user = request.user
        
        active_investments = Investment.objects.filter(user=user, status='active').count()
        pending_deposits = DepositRequest.objects.filter(user=user, status='pending').count()
        pending_withdrawals = Withdrawal.objects.filter(user=user, status='pending').count()
        
        # Past review or paid out (excludes pending/rejected/failed). Matches what users see
        # on the withdrawal page as approved, processing, or completed.
        withdrawn_amount_statuses = ['approved', 'processing', 'completed']
        withdrawn_amount_qs = Withdrawal.objects.filter(
            user=user, status__in=withdrawn_amount_statuses
        )
        withdrawn_amount_total = withdrawn_amount_qs.aggregate(total=Sum('amount'))['total'] or 0
        total_withdrawn = withdrawn_amount_total
        total_withdrawal_value = withdrawn_amount_total
        
        # Subset still in payout (not yet completed)
        processing_withdrawals = Withdrawal.objects.filter(
            user=user,
            status__in=['approved', 'processing']
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        # Total transactions count
        total_transactions = Transaction.objects.filter(user=user).count()
        
        return Response({
            'balance': str(user.balance),
            'total_invested': str(user.total_invested),
            'total_earned': str(user.total_earned),
            'total_withdrawn': str(total_withdrawn),
            'processing_withdrawals': str(processing_withdrawals),
            'total_withdrawal_value': str(total_withdrawal_value),  # same scope as total_withdrawn
            'active_investments': active_investments,
            'pending_deposits': pending_deposits,
            'pending_withdrawals': pending_withdrawals,
            'total_transactions': total_transactions,
        })
