from decimal import Decimal

from django.db.models import Sum
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Referral
from .serializers import ReferralSerializer


class ReferralListView(generics.ListAPIView):
    """List user's referrals."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ReferralSerializer
    
    def get_queryset(self):
        return Referral.objects.filter(referrer=self.request.user)


class ReferralStatsView(APIView):
    """Get user's referral statistics."""
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        referrals = Referral.objects.filter(referrer=request.user)

        total_referrals = referrals.count()
        active_referrals = referrals.filter(is_active=True).count()
        total_bonus = referrals.aggregate(t=Sum('bonus_earned'))['t'] or Decimal('0')
        total_bonus = Decimal(total_bonus).quantize(Decimal('0.01'))

        # Active referrals who have not yet triggered any investment bonus (5% on first invest)
        awaiting_bonus_count = referrals.filter(
            is_active=True, bonus_earned=0
        ).count()

        # Build referral link from this request (same host the user is on; works with Vite proxy / any domain)
        scheme = 'https' if request.is_secure() else request.scheme
        host = request.get_host()
        referral_link = f'{scheme}://{host}/register?ref={request.user.referral_code}'

        data = {
            'total_referrals': total_referrals,
            'active_referrals': active_referrals,
            'total_bonus_earned': str(total_bonus),
            'awaiting_bonus_count': awaiting_bonus_count,
            'referral_code': request.user.referral_code,
            'referral_link': referral_link,
        }

        return Response(data)
