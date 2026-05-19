from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import EmailTemplate, EmailLog
from .serializers import EmailTemplateSerializer, EmailLogSerializer

User = get_user_model()


class EmailTemplateListView(generics.ListAPIView):
    """List email templates for admin."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = EmailTemplateSerializer
    queryset = EmailTemplate.objects.all()


class EmailTemplateDetailView(generics.RetrieveUpdateAPIView):
    """Get or update an email template."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = EmailTemplateSerializer
    queryset = EmailTemplate.objects.all()


class EmailLogListView(generics.ListAPIView):
    """List email logs for admin."""
    permission_classes = [permissions.IsAuthenticated, permissions.IsAdminUser]
    serializer_class = EmailLogSerializer
    queryset = EmailLog.objects.all()


class VerifyEmailView(APIView):
    """Verify user email address."""
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        token = request.query_params.get('token')
        if not token:
            return Response(
                {'error': 'Verification token is required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(email_verification_token=token, is_verified=False)
        except User.DoesNotExist:
            return Response(
                {'error': 'Invalid or expired verification token.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user.is_verified = True
        user.email_verified_at = timezone.now()
        user.email_verification_token = ''  # Clear token after use
        user.save()
        
        return Response({
            'message': 'Email verified successfully!',
            'email': user.email
        })


class ResendVerificationView(APIView):
    """Resend email verification link."""
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        user = request.user
        
        if user.is_verified:
            return Response(
                {'error': 'Email is already verified.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from .services import EmailService
        EmailService.send_verification_email(user)
        
        return Response({
            'message': 'Verification email sent. Please check your inbox.'
        })


class UnsubscribeView(APIView):
    """Unsubscribe user from email notifications."""
    permission_classes = [permissions.AllowAny]
    
    def get(self, request):
        token = request.query_params.get('token')
        email = request.query_params.get('email')
        
        if not token or not email:
            return Response(
                {'error': 'Invalid unsubscribe link.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            user = User.objects.get(email=email, email_verification_token=token)
        except User.DoesNotExist:
            return Response(
                {'error': 'Invalid unsubscribe link.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Disable all email notifications
        if hasattr(user, 'profile') and user.profile:
            profile = user.profile
            profile.email_notifications_enabled = False
            profile.save()
        
        return Response({
            'message': 'You have been unsubscribed from all email notifications. You can re-enable them in your profile settings.'
        })


class EmailPreferencesView(APIView):
    """Get and update email preferences."""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        profile = request.user.profile
        if not profile:
            return Response({'error': 'Profile not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        return Response({
            'email_notifications_enabled': profile.email_notifications_enabled,
            'email_deposit_updates': profile.email_deposit_updates,
            'email_withdrawal_updates': profile.email_withdrawal_updates,
            'email_investment_updates': profile.email_investment_updates,
            'email_profit_updates': profile.email_profit_updates,
            'email_referral_updates': profile.email_referral_updates,
        })
    
    def patch(self, request):
        profile = request.user.profile
        if not profile:
            return Response({'error': 'Profile not found.'}, status=status.HTTP_404_NOT_FOUND)
        
        pref_fields = [
            'email_notifications_enabled', 'email_deposit_updates',
            'email_withdrawal_updates', 'email_investment_updates',
            'email_profit_updates', 'email_referral_updates',
        ]
        
        for field in pref_fields:
            if field in request.data:
                setattr(profile, field, bool(request.data[field]))
        
        profile.save()
        
        return Response({
            'message': 'Email preferences updated.',
            'email_notifications_enabled': profile.email_notifications_enabled,
            'email_deposit_updates': profile.email_deposit_updates,
            'email_withdrawal_updates': profile.email_withdrawal_updates,
            'email_investment_updates': profile.email_investment_updates,
            'email_profit_updates': profile.email_profit_updates,
            'email_referral_updates': profile.email_referral_updates,
        })
