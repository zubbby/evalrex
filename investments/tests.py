from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from rest_framework import status
from rest_framework.test import APIClient

from investments.models import Investment, InvestmentPlan

User = get_user_model()


class AutoInvestmentAPITests(TestCase):
    """Smoke tests for full-balance preview and create endpoints."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='investor@example.com',
            password='testpass123',
            full_name='Investor Test',
            balance=Decimal('500.00'),
        )
        self.client.force_authenticate(user=self.user)

    def test_preview_eligible_silver_tier(self):
        r = self.client.get('/api/investments/preview/')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        body = r.json()
        self.assertTrue(body['eligible'])
        self.assertIn('Silver', body['plan']['name'])
        self.assertEqual(Decimal(body['welcome_bonus_amount']), Decimal('0'))

    def test_create_then_preview_blocked(self):
        c = self.client.post('/api/investments/create/', {}, format='json')
        self.assertEqual(c.status_code, status.HTTP_201_CREATED)
        self.user.refresh_from_db()
        self.assertEqual(self.user.balance, Decimal('0.00'))

        r = self.client.get('/api/investments/preview/')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertFalse(r.json()['eligible'])
        self.assertTrue(r.json()['has_active_investment'])

        c2 = self.client.post('/api/investments/create/', {}, format='json')
        self.assertEqual(c2.status_code, status.HTTP_400_BAD_REQUEST)

    def test_preview_below_minimum(self):
        low = User.objects.create_user(
            email='low@example.com',
            password='testpass123',
            full_name='Low Balance',
            balance=Decimal('50.00'),
        )
        self.client.force_authenticate(user=low)
        r = self.client.get('/api/investments/preview/')
        self.assertEqual(r.status_code, status.HTTP_200_OK)
        self.assertFalse(r.json()['eligible'])


class InvestmentMaturityTests(TestCase):
    """process_daily_payouts: maturity, profit catch-up, principal return."""

    def setUp(self):
        self.plan = InvestmentPlan.objects.filter(is_active=True).order_by('min_amount').first()
        self.assertIsNotNone(self.plan, 'Seeded investment plan required')
        self.user = User.objects.create_user(
            email='maturity@example.com',
            password='testpass123',
            full_name='Maturity Test',
            balance=Decimal('50000.00'),
        )

    def test_maturity_pays_remaining_profit_and_principal(self):
        inv = Investment(
            user=self.user,
            plan=self.plan,
            amount=Decimal('1000.00'),
            end_date=timezone.now() - timedelta(hours=1),
        )
        inv.save()
        expected_profit = inv.total_return
        start_bal = self.user.balance

        call_command('process_daily_payouts', no_email=True)

        self.user.refresh_from_db()
        inv.refresh_from_db()
        self.assertEqual(inv.status, 'completed')
        self.assertEqual(inv.total_earned, expected_profit)
        self.assertEqual(
            self.user.balance,
            start_bal + expected_profit + Decimal('1000.00'),
        )

    def test_maturity_catchup_when_partially_paid(self):
        inv = Investment(
            user=self.user,
            plan=self.plan,
            amount=Decimal('1000.00'),
            end_date=timezone.now() - timedelta(minutes=5),
        )
        inv.save()
        paid = (inv.total_return * Decimal('0.4')).quantize(Decimal('0.01'))
        Investment.objects.filter(pk=inv.pk).update(total_earned=paid)
        start_bal = self.user.balance

        call_command('process_daily_payouts', no_email=True)

        self.user.refresh_from_db()
        inv.refresh_from_db()
        remainder = (inv.total_return - paid).quantize(Decimal('0.01'))
        self.assertEqual(inv.total_earned, inv.total_return)
        self.assertEqual(
            self.user.balance,
            start_bal + remainder + Decimal('1000.00'),
        )

    def test_maturity_idempotent(self):
        inv = Investment(
            user=self.user,
            plan=self.plan,
            amount=Decimal('500.00'),
            end_date=timezone.now() - timedelta(days=1),
        )
        inv.save()
        call_command('process_daily_payouts', no_email=True)
        inv.refresh_from_db()
        self.user.refresh_from_db()
        bal_after = self.user.balance
        call_command('process_daily_payouts', no_email=True)
        self.user.refresh_from_db()
        self.assertEqual(self.user.balance, bal_after)
