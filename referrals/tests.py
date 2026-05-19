from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from referrals.models import Referral

User = get_user_model()


class ReferralStatsAPITests(TestCase):
    def setUp(self):
        self.referrer = User.objects.create_user(
            email='ref@example.com',
            password='testpass123',
            full_name='Referrer',
            balance=Decimal('0'),
        )
        self.referred = User.objects.create_user(
            email='refd@example.com',
            password='testpass123',
            full_name='Referred',
            balance=Decimal('0'),
        )
        self.ref = Referral.objects.create(
            referrer=self.referrer,
            referred_user=self.referred,
        )
        self.referred.referred_by = self.referrer
        self.referred.save(update_fields=['referred_by'])
        self.client = APIClient()
        self.client.force_authenticate(user=self.referrer)

    def test_stats_aggregate_and_awaiting_count(self):
        self.ref.bonus_earned = Decimal('25.50')
        self.ref.save()

        r = self.client.get('/api/referrals/stats/')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        body = r.json()
        self.assertEqual(Decimal(body['total_bonus_earned']), Decimal('25.50'))
        self.assertEqual(body['awaiting_bonus_count'], 0)
        self.assertIn('referral_link', body)
        self.assertTrue(body['referral_link'].endswith(self.referrer.referral_code))

    def test_awaiting_count_when_zero_bonus(self):
        r = self.client.get('/api/referrals/stats/')
        self.assertEqual(r.json()['awaiting_bonus_count'], 1)
