"""
Management command to process daily payouts for active investments.

This command should be run once daily (e.g., via cron or Windows Task Scheduler):
    python manage.py process_daily_payouts

What it does:
    1. Completes matured investments (end_date passed): pays any remaining
       expected profit (total_return - total_earned), returns principal to balance,
       marks status completed, and records transactions.
    2. For each still-active investment with end_date in the future, pays one
       daily profit if not already paid today (credits balance + total_earned).
    3. Sends email notifications when configured.
"""
import logging
from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from investments.models import Investment
from transactions.models import Transaction

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Process daily profit payouts for all active investments'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulate payouts without making any changes',
        )
        parser.add_argument(
            '--no-email',
            action='store_true',
            help='Skip sending email notifications',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        send_emails = not options['no_email']
        now = timezone.now()
        today = now.date()

        if dry_run:
            self.stdout.write(self.style.WARNING('=== DRY RUN MODE ==='))

        self.stdout.write(f'Processing daily payouts for {today}...')

        # ── Step 1: Complete matured investments first ────────────────
        completed_count = 0
        matured_investments = Investment.objects.filter(
            status='active',
            end_date__lte=now,
        ).select_related('user', 'plan')

        for investment in matured_investments:
            if dry_run:
                self.stdout.write(
                    f'  [DRY] Would complete investment #{investment.pk} '
                    f'for {investment.user.email} ({investment.plan.name})'
                )
                completed_count += 1
                continue

            try:
                self._complete_investment(investment, now, send_emails)
                completed_count += 1
            except Exception as e:
                logger.exception(
                    f'Failed to complete investment #{investment.pk}'
                )
                self.stdout.write(
                    self.style.ERROR(
                        f'  ERROR completing investment #{investment.pk}: {e}'
                    )
                )

        # ── Step 2: Daily profit payouts (still-active, before end_date) ─
        payouts_processed = 0
        payouts_skipped = 0
        total_paid = Decimal('0.00')

        active_investments = Investment.objects.filter(
            status='active'
        ).select_related('user', 'plan')

        for investment in active_investments:
            # Skip if already paid today
            if investment.last_payout_date and investment.last_payout_date.date() >= today:
                payouts_skipped += 1
                continue

            # Skip if investment hasn't started yet (shouldn't happen, but guard)
            if investment.start_date and investment.start_date.date() > today:
                payouts_skipped += 1
                continue

            # Matured investments were completed in step 1
            if investment.end_date and investment.end_date <= now:
                continue

            daily_amount = investment.daily_return

            if daily_amount <= 0:
                self.stdout.write(
                    self.style.WARNING(
                        f'  Skipping investment #{investment.pk} — '
                        f'daily_return is {daily_amount}'
                    )
                )
                continue

            if dry_run:
                self.stdout.write(
                    f'  [DRY] Would pay ${daily_amount} to '
                    f'{investment.user.email} for investment #{investment.pk} '
                    f'({investment.plan.name})'
                )
                payouts_processed += 1
                total_paid += daily_amount
                continue

            try:
                self._process_payout(investment, daily_amount, now, send_emails)
                payouts_processed += 1
                total_paid += daily_amount
            except Exception as e:
                logger.exception(
                    f'Failed to process payout for investment #{investment.pk}'
                )
                self.stdout.write(
                    self.style.ERROR(
                        f'  ERROR processing investment #{investment.pk}: {e}'
                    )
                )

        # ── Summary ──────────────────────────────────────────────────
        prefix = '[DRY RUN] ' if dry_run else ''
        self.stdout.write(self.style.SUCCESS(
            f'\n{prefix}Daily payout summary for {today}:\n'
            f'  Investments completed : {completed_count}\n'
            f'  Payouts processed : {payouts_processed}\n'
            f'  Payouts skipped   : {payouts_skipped}\n'
            f'  Total daily profit paid : ${total_paid}'
        ))

    # ── Private helpers ──────────────────────────────────────────────

    def _process_payout(self, investment, daily_amount, now, send_emails):
        """Credit daily profit to user and update tracking fields atomically."""
        from django.contrib.auth import get_user_model
        User = get_user_model()

        with transaction.atomic():
            # Lock user row to prevent race conditions
            User.objects.select_for_update().get(pk=investment.user.pk)

            # Credit user balance and total_earned
            User.objects.filter(pk=investment.user.pk).update(
                balance=F('balance') + daily_amount,
                total_earned=F('total_earned') + daily_amount,
            )

            # Update investment tracking
            Investment.objects.filter(pk=investment.pk).update(
                total_earned=F('total_earned') + daily_amount,
                last_payout_date=now,
            )

            # Create transaction record
            Transaction.objects.create(
                user=investment.user,
                amount=daily_amount,
                transaction_type='profit',
                status='completed',
                description=(
                    f'Daily profit from {investment.plan.name} '
                    f'(Investment #{investment.pk})'
                ),
                related_object_type='Investment',
                related_object_id=investment.pk,
            )

        # Send email notification (outside the atomic block)
        if send_emails:
            try:
                from emails.services import EmailService
                EmailService.send_daily_profit(
                    investment.user,
                    daily_amount,
                    investment.amount,
                    investment.plan.name,
                )
            except Exception as e:
                logger.warning(
                    f'Failed to send daily profit email to '
                    f'{investment.user.email}: {e}'
                )

        self.stdout.write(
            f'  Paid ${daily_amount} to {investment.user.email} '
            f'(Investment #{investment.pk} — {investment.plan.name})'
        )

    def _complete_investment(self, investment, now, send_emails):
        """Mark a matured investment completed: accrue any unpaid profit, return principal."""
        from django.contrib.auth import get_user_model
        User = get_user_model()

        with transaction.atomic():
            inv = Investment.objects.select_for_update().select_related(
                'user', 'plan'
            ).get(pk=investment.pk)
            if inv.status != 'active':
                return

            user_id = inv.user_id
            User.objects.select_for_update().get(pk=user_id)

            # Expected cumulative profit for the term (set at creation).
            # If daily cron missed days or the last accrual was skipped, pay the remainder once.
            remaining_profit = (inv.total_return - inv.total_earned).quantize(
                Decimal('0.01'), rounding=ROUND_HALF_UP
            )
            if remaining_profit > 0:
                User.objects.filter(pk=user_id).update(
                    balance=F('balance') + remaining_profit,
                    total_earned=F('total_earned') + remaining_profit,
                )
                Investment.objects.filter(pk=inv.pk).update(
                    total_earned=F('total_earned') + remaining_profit,
                )
                Transaction.objects.create(
                    user=inv.user,
                    amount=remaining_profit,
                    transaction_type='profit',
                    status='completed',
                    description=(
                        f'Accrued profit at maturity — {inv.plan.name} '
                        f'(Investment #{inv.pk})'
                    ),
                    related_object_type='Investment',
                    related_object_id=inv.pk,
                )

            # Return the original investment principal to user balance
            User.objects.filter(pk=user_id).update(
                balance=F('balance') + inv.amount,
            )

            Investment.objects.filter(pk=inv.pk).update(
                status='completed',
            )

            Transaction.objects.create(
                user=inv.user,
                amount=inv.amount,
                transaction_type='bonus',
                status='completed',
                description=(
                    f'Investment principal returned — {inv.plan.name} '
                    f'(Investment #{inv.pk}) completed'
                ),
                related_object_type='Investment',
                related_object_id=inv.pk,
            )

        # Send completion email (outside the atomic block)
        if send_emails:
            try:
                from emails.services import EmailService
                investment.refresh_from_db()
                EmailService.send_investment_completed(
                    investment.user,
                    investment.amount,
                    investment.plan.name,
                    investment.total_earned,
                )
            except Exception as e:
                logger.warning(
                    f'Failed to send completion email to '
                    f'{investment.user.email}: {e}'
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'  Completed investment #{investment.pk} for '
                f'{investment.user.email} — principal ${investment.amount} '
                f'returned ({investment.plan.name})'
            )
        )
