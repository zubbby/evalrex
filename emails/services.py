import logging
from decimal import Decimal

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template import Context, Template
from django.utils import timezone

from .models import EmailLog, EmailTemplate

logger = logging.getLogger(__name__)


def _coerce_template_context(context):
    """Ensure template variables are render-safe (e.g. Decimal → string)."""
    out = {}
    for key, value in (context or {}).items():
        if isinstance(value, Decimal):
            s = format(value, 'f')
            if '.' in s:
                s = s.rstrip('0').rstrip('.') or '0'
            out[key] = s
        elif value is None:
            out[key] = ''
        else:
            out[key] = value
    return out


class EmailService:
    """Service for sending templated emails with unsubscribe support."""

    @staticmethod
    def _get_unsubscribe_url(user):
        """Generate unsubscribe URL for a user."""
        domain = getattr(settings, 'SITE_DOMAIN', 'localhost')
        token = user.email_verification_token or ''
        return f'https://{domain}/api/emails/unsubscribe/?token={token}&email={user.email}'

    @staticmethod
    def _should_send_email(user, email_type):
        """Check if user has opted in to this email type."""
        if not hasattr(user, 'profile') or not user.profile:
            return True

        profile = user.profile

        if not profile.email_notifications_enabled:
            return False

        type_map = {
            'deposit_submitted': profile.email_deposit_updates,
            'deposit_approved': profile.email_deposit_updates,
            'deposit_rejected': profile.email_deposit_updates,
            'withdrawal_submitted': profile.email_withdrawal_updates,
            'withdrawal_approved': profile.email_withdrawal_updates,
            'withdrawal_rejected': profile.email_withdrawal_updates,
            'withdrawal_completed': profile.email_withdrawal_updates,
            'investment_created': profile.email_investment_updates,
            'investment_completed': profile.email_investment_updates,
            'daily_profit': profile.email_profit_updates,
            'referral_bonus': profile.email_referral_updates,
        }

        if email_type not in type_map:
            return True

        return type_map[email_type]

    @staticmethod
    def _render_template(template_key, context):
        """Render DB email template with context variables."""
        try:
            template = EmailTemplate.objects.get(
                template_key=template_key, is_active=True
            )
            ctx = _coerce_template_context(context)
            html_content = Template(template.body_html).render(Context(ctx))
            text_content = (
                Template(template.body_text).render(Context(ctx))
                if template.body_text
                else ''
            )
            subject = Template(template.subject).render(Context(ctx)).strip()
            return subject, html_content, text_content
        except EmailTemplate.DoesNotExist:
            logger.warning('Email template "%s" not found or inactive', template_key)
            return None, None, None
        except Exception as e:
            logger.exception('Failed rendering email template "%s": %s', template_key, e)
            return None, None, None

    @staticmethod
    def send_templated_email(template_key, recipient_user, context=None):
        """Send a templated email to a user with unsubscribe footer."""
        if not EmailService._should_send_email(recipient_user, template_key):
            logger.info('Email %s skipped for %s (opted out)', template_key, recipient_user.email)
            return False

        context = dict(context or {})

        site_name = getattr(settings, 'SITE_NAME', 'Algotrade')
        context.update({
            'user_name': recipient_user.full_name or recipient_user.email,
            'user_email': recipient_user.email,
            'site_name': site_name,
            'site_domain': getattr(settings, 'SITE_DOMAIN', 'localhost'),
            'support_email': getattr(settings, 'SUPPORT_EMAIL', 'support@localhost'),
            'unsubscribe_url': EmailService._get_unsubscribe_url(recipient_user),
            'current_year': timezone.now().year,
        })

        subject, html_content, text_content = EmailService._render_template(template_key, context)

        if not html_content:
            logger.error('Missing or broken template "%s" — run: python manage.py create_email_templates', template_key)
            return False

        if not subject:
            subject = f'{site_name} notification'

        tmpl_row = EmailTemplate.objects.filter(template_key=template_key).first()
        email_log = EmailLog.objects.create(
            template=tmpl_row,
            subject=subject[:255],
            body=html_content,
            recipient=recipient_user.email,
            status='pending',
        )

        try:
            email = EmailMultiAlternatives(
                subject=subject,
                body=text_content or html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[recipient_user.email],
            )
            email.attach_alternative(html_content, 'text/html')
            email.send()

            email_log.status = 'sent'
            email_log.sent_at = timezone.now()
            email_log.save()

            logger.info('Email %s sent to %s', template_key, recipient_user.email)
            return True

        except Exception as e:
            email_log.status = 'failed'
            email_log.error_message = str(e)[:2000]
            email_log.save()
            logger.error('Failed to send email %s to %s: %s', template_key, recipient_user.email, e)
            return False

    @staticmethod
    def send_verification_email(user):
        token = user.generate_email_verification_token()
        domain = getattr(settings, 'SITE_DOMAIN', 'localhost')
        verification_url = f'https://{domain}/verify-email?token={token}'
        context = {
            'verification_url': verification_url,
            'token': token,
        }
        return EmailService.send_templated_email('welcome', user, context)

    @staticmethod
    def send_deposit_submitted(user, amount, reference):
        context = {'amount': amount, 'reference': reference}
        return EmailService.send_templated_email('deposit_submitted', user, context)

    @staticmethod
    def send_deposit_approved(user, amount, reference):
        context = {'amount': amount, 'reference': reference}
        return EmailService.send_templated_email('deposit_approved', user, context)

    @staticmethod
    def send_deposit_rejected(user, amount, reference, reason=''):
        context = {'amount': amount, 'reference': reference, 'reason': reason}
        return EmailService.send_templated_email('deposit_rejected', user, context)

    @staticmethod
    def send_withdrawal_submitted(user, amount, reference):
        context = {'amount': amount, 'reference': reference}
        return EmailService.send_templated_email('withdrawal_submitted', user, context)

    @staticmethod
    def send_withdrawal_approved(user, amount, reference):
        context = {'amount': amount, 'reference': reference}
        return EmailService.send_templated_email('withdrawal_approved', user, context)

    @staticmethod
    def send_withdrawal_rejected(user, amount, reference, reason=''):
        context = {'amount': amount, 'reference': reference, 'reason': reason}
        return EmailService.send_templated_email('withdrawal_rejected', user, context)

    @staticmethod
    def send_withdrawal_completed(user, amount, reference):
        context = {'amount': amount, 'reference': reference}
        return EmailService.send_templated_email('withdrawal_completed', user, context)

    @staticmethod
    def send_investment_created(user, amount, plan_name, daily_return, duration_days):
        context = {
            'amount': amount,
            'plan_name': plan_name,
            'daily_return': daily_return,
            'duration_days': duration_days,
        }
        return EmailService.send_templated_email('investment_created', user, context)

    @staticmethod
    def send_investment_completed(user, amount, plan_name, total_earned):
        context = {
            'amount': amount,
            'plan_name': plan_name,
            'total_earned': total_earned,
        }
        return EmailService.send_templated_email('investment_completed', user, context)

    @staticmethod
    def send_referral_bonus(user, bonus_amount, referred_email):
        context = {'bonus_amount': bonus_amount, 'referred_email': referred_email}
        return EmailService.send_templated_email('referral_bonus', user, context)

    @staticmethod
    def send_daily_profit(user, profit_amount, investment_amount, plan_name):
        context = {
            'profit_amount': profit_amount,
            'investment_amount': investment_amount,
            'plan_name': plan_name,
        }
        return EmailService.send_templated_email('daily_profit', user, context)

    @staticmethod
    def send_password_reset(user, reset_url):
        context = {'reset_url': reset_url}
        return EmailService.send_templated_email('password_reset', user, context)

    @staticmethod
    def send_contact_acknowledgment(user_email, name, subject_text):
        """Acknowledge contact form submission (recipient may not be a registered user)."""
        site_name = getattr(settings, 'SITE_NAME', 'Algotrade')
        domain = getattr(settings, 'SITE_DOMAIN', 'localhost')
        support = getattr(settings, 'SUPPORT_EMAIL', 'support@localhost')
        context = {
            'user_name': name or 'there',
            'user_email': user_email,
            'subject': subject_text or '(no subject)',
            'site_name': site_name,
            'site_domain': domain,
            'support_email': support,
            'current_year': timezone.now().year,
            'unsubscribe_url': f'https://{domain}/',
        }

        tmpl_subject, html_content, text_content = EmailService._render_template(
            'contact_acknowledgment', context
        )

        if not html_content:
            logger.error(
                'Missing template "contact_acknowledgment" — run: python manage.py create_email_templates'
            )
            return False

        if not tmpl_subject:
            tmpl_subject = f'We received your message — {site_name}'

        tmpl_row = EmailTemplate.objects.filter(template_key='contact_acknowledgment').first()
        email_log = EmailLog.objects.create(
            template=tmpl_row,
            subject=tmpl_subject[:255],
            body=html_content,
            recipient=user_email,
            status='pending',
        )

        try:
            email = EmailMultiAlternatives(
                subject=tmpl_subject,
                body=text_content or html_content,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[user_email],
            )
            email.attach_alternative(html_content, 'text/html')
            email.send()
            email_log.status = 'sent'
            email_log.sent_at = timezone.now()
            email_log.save()
            return True
        except Exception as e:
            email_log.status = 'failed'
            email_log.error_message = str(e)[:2000]
            email_log.save()
            logger.error('Failed to send contact acknowledgment to %s: %s', user_email, e)
            return False
