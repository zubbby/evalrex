from django.core.management.base import BaseCommand
from emails.models import EmailTemplate


def _base_html(header_title, header_gradient, body_content):
    return (
        '<div style="max-width:600px;margin:0 auto;font-family:Arial,sans-serif;background:#ffffff;">'
        '<div style="background:linear-gradient(135deg,' + header_gradient + ');padding:30px;text-align:center;">'
        '<h1 style="color:#ffffff;margin:0;font-size:24px;">' + header_title + '</h1>'
        '</div>'
        '<div style="padding:30px;">' + body_content + '</div>'
        '<div style="background:#f9fafb;padding:20px;text-align:center;font-size:12px;color:#9ca3af;">'
        '<p>&copy; {{ current_year }} {{ site_name }}. All rights reserved.</p>'
        '<p><a href="{{ unsubscribe_url }}" style="color:#9ca3af;">Unsubscribe</a></p>'
        '</div></div>'
    )


def _amount_box(amount_color, amount_text, ref_text):
    return (
        '<div style="background:#f3f4f6;border-radius:8px;padding:20px;margin:20px 0;">'
        '<p style="margin:0;font-size:24px;font-weight:700;color:' + amount_color + ';">' + amount_text + '</p>'
        '<p style="margin:5px 0 0;color:#6b7280;">Reference: {{ reference }}</p>'
        '</div>'
    )


class Command(BaseCommand):
    help = 'Create or update default DB email templates (run after deploy: python manage.py create_email_templates)'

    def handle(self, *args, **options):
        purple = '#4f46e5,#7c3aed'
        green = '#059669,#10b981'
        red = '#dc2626,#ef4444'

        templates = [
            {
                'template_key': 'welcome',
                'subject': 'Welcome to {{ site_name }} - Verify Your Email',
                'body_html': _base_html('Welcome to {{ site_name }}', purple,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Thank you for joining {{ site_name }}! Please verify your email address to get started.</p>'
                    '<div style="text-align:center;margin:30px 0;">'
                    '<a href="{{ verification_url }}" style="background:linear-gradient(135deg,#4f46e5,#7c3aed);color:#ffffff;padding:14px 32px;text-decoration:none;border-radius:8px;font-size:16px;font-weight:600;">Verify Email Address</a>'
                    '</div>'
                    '<p style="font-size:14px;color:#6b7280;">If the button doesn\'t work, copy this link:<br>'
                    '<a href="{{ verification_url }}" style="color:#4f46e5;word-break:break-all;">{{ verification_url }}</a></p>'
                ),
                'body_text': 'Welcome to {{ site_name }}!\n\nHello {{ user_name }},\n\nPlease verify your email:\n{{ verification_url }}\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, verification_url, site_name, site_domain, support_email, unsubscribe_url, current_year',
            },
            {
                'template_key': 'deposit_submitted',
                'subject': 'Deposit Request Submitted - ${{ amount }}',
                'body_html': _base_html('Deposit Request Submitted', purple,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your deposit request has been submitted and is pending review.</p>'
                    + _amount_box('#111827', '${{ amount }}', '{{ reference }}') +
                    '<p style="font-size:14px;color:#6b7280;">We will notify you once your deposit has been reviewed.</p>'
                ),
                'body_text': 'Deposit Request Submitted\n\nHello {{ user_name }},\n\nYour deposit of ${{ amount }} (Ref: {{ reference }}) is pending review.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, reference, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'deposit_approved',
                'subject': 'Deposit Approved - ${{ amount }} Credited',
                'body_html': _base_html('Deposit Approved!', green,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your deposit has been approved and credited to your account.</p>'
                    + _amount_box('#059669', '${{ amount }}', '{{ reference }}') +
                    '<p style="font-size:14px;color:#6b7280;">You can now invest your funds.</p>'
                ),
                'body_text': 'Deposit Approved!\n\nHello {{ user_name }},\n\nYour deposit of ${{ amount }} (Ref: {{ reference }}) has been credited.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, reference, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'deposit_rejected',
                'subject': 'Deposit Request Rejected',
                'body_html': _base_html('Deposit Request Rejected', red,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Unfortunately, your deposit request has been rejected.</p>'
                    + _amount_box('#dc2626', '${{ amount }}', '{{ reference }}') +
                    '{% if reason %}<p style="font-size:14px;color:#6b7280;">Reason: {{ reason }}</p>{% endif %}'
                    '<p style="font-size:14px;color:#6b7280;">If you have questions, please contact support.</p>'
                ),
                'body_text': 'Deposit Request Rejected\n\nHello {{ user_name }},\n\nYour deposit of ${{ amount }} (Ref: {{ reference }}) has been rejected.{% if reason %} Reason: {{ reason }}{% endif %}\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, reference, reason, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'withdrawal_submitted',
                'subject': 'Withdrawal Request Submitted - ${{ amount }}',
                'body_html': _base_html('Withdrawal Request Submitted', purple,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your withdrawal request has been submitted and is pending review.</p>'
                    + _amount_box('#111827', '${{ amount }}', '{{ reference }}')
                ),
                'body_text': 'Withdrawal Request Submitted\n\nHello {{ user_name }},\n\nYour withdrawal of ${{ amount }} (Ref: {{ reference }}) is pending.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, reference, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'withdrawal_approved',
                'subject': 'Withdrawal Approved - ${{ amount }}',
                'body_html': _base_html('Withdrawal Approved!', green,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your withdrawal has been approved and is being processed.</p>'
                    + _amount_box('#059669', '${{ amount }}', '{{ reference }}')
                ),
                'body_text': 'Withdrawal Approved!\n\nHello {{ user_name }},\n\nYour withdrawal of ${{ amount }} (Ref: {{ reference }}) has been approved.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, reference, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'withdrawal_rejected',
                'subject': 'Withdrawal Request Rejected',
                'body_html': _base_html('Withdrawal Rejected', red,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your withdrawal has been rejected. Funds returned to your account.</p>'
                    + _amount_box('#dc2626', '${{ amount }}', '{{ reference }}') +
                    '{% if reason %}<p style="font-size:14px;color:#6b7280;">Reason: {{ reason }}</p>{% endif %}'
                ),
                'body_text': 'Withdrawal Rejected\n\nHello {{ user_name }},\n\nYour withdrawal of ${{ amount }} (Ref: {{ reference }}) was rejected.{% if reason %} Reason: {{ reason }}{% endif %}\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, reference, reason, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'withdrawal_completed',
                'subject': 'Withdrawal Completed - ${{ amount }}',
                'body_html': _base_html('Withdrawal Completed!', green,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your withdrawal has been completed successfully.</p>'
                    + _amount_box('#059669', '${{ amount }}', '{{ reference }}')
                ),
                'body_text': 'Withdrawal Completed!\n\nHello {{ user_name }},\n\nYour withdrawal of ${{ amount }} (Ref: {{ reference }}) is complete.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, reference, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'investment_created',
                'subject': 'Investment Created - ${{ amount }} in {{ plan_name }}',
                'body_html': _base_html('Investment Created!', purple,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your investment is now active.</p>'
                    '<div style="background:#f3f4f6;border-radius:8px;padding:20px;margin:20px 0;">'
                    '<p style="margin:0;font-size:20px;font-weight:700;color:#111827;">{{ plan_name }}</p>'
                    '<p style="margin:5px 0;font-size:24px;font-weight:700;color:#4f46e5;">${{ amount }}</p>'
                    '<p style="margin:5px 0;color:#6b7280;">{{ daily_return }}% daily for {{ duration_days }} days</p>'
                    '</div>'
                ),
                'body_text': 'Investment Created!\n\nHello {{ user_name }},\n\nYour investment of ${{ amount }} in {{ plan_name }} ({{ daily_return }}% daily, {{ duration_days }} days) is active.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, plan_name, daily_return, duration_days, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'investment_completed',
                'subject': 'Investment Completed - ${{ total_earned }} Earned',
                'body_html': _base_html('Investment Completed!', green,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Your investment has completed!</p>'
                    '<div style="background:#ecfdf5;border-radius:8px;padding:20px;margin:20px 0;">'
                    '<p style="margin:0;font-size:20px;font-weight:700;color:#111827;">{{ plan_name }}</p>'
                    '<p style="margin:5px 0;color:#6b7280;">Invested: ${{ amount }}</p>'
                    '<p style="margin:5px 0;font-size:24px;font-weight:700;color:#059669;">Earned: ${{ total_earned }}</p>'
                    '</div>'
                ),
                'body_text': 'Investment Completed!\n\nHello {{ user_name }},\n\nYour investment of ${{ amount }} in {{ plan_name }} completed. Earned: ${{ total_earned }}.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, amount, plan_name, total_earned, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'daily_profit',
                'subject': 'Daily profit credited — ${{ profit_amount }} ({{ plan_name }})',
                'body_html': _base_html('Daily Profit Credited', green,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Today\'s profit has been credited to your available balance.</p>'
                    '<div style="background:#ecfdf5;border-radius:8px;padding:20px;margin:20px 0;">'
                    '<p style="margin:0;font-size:24px;font-weight:700;color:#059669;">+${{ profit_amount }}</p>'
                    '<p style="margin:8px 0 0;color:#6b7280;">Plan: {{ plan_name }} · Principal: ${{ investment_amount }}</p>'
                    '</div>'
                    '<p style="font-size:14px;color:#6b7280;">This reflects your plan\'s daily return rate on the active principal.</p>'
                ),
                'body_text': (
                    'Daily profit credited\n\nHello {{ user_name }},\n\n'
                    '+${{ profit_amount }} credited for {{ plan_name }} '
                    '(principal ${{ investment_amount }}).\n\n'
                    'Unsubscribe: {{ unsubscribe_url }}'
                ),
                'variables_help': (
                    'user_name, profit_amount, investment_amount, plan_name, '
                    'site_name, site_domain, support_email, unsubscribe_url, current_year'
                ),
            },
            {
                'template_key': 'referral_bonus',
                'subject': 'Referral Bonus Earned - ${{ bonus_amount }}',
                'body_html': _base_html('Referral Bonus Earned!', green,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">You earned a referral bonus!</p>'
                    '<div style="background:#ecfdf5;border-radius:8px;padding:20px;margin:20px 0;">'
                    '<p style="margin:0;font-size:24px;font-weight:700;color:#059669;">${{ bonus_amount }}</p>'
                    '<p style="margin:5px 0 0;color:#6b7280;">From: {{ referred_email }}</p>'
                    '</div>'
                ),
                'body_text': 'Referral Bonus Earned!\n\nHello {{ user_name }},\n\nYou earned ${{ bonus_amount }} from {{ referred_email }}.\n\nUnsubscribe: {{ unsubscribe_url }}',
                'variables_help': 'user_name, bonus_amount, referred_email, site_name, unsubscribe_url, current_year',
            },
            {
                'template_key': 'password_reset',
                'subject': 'Password Reset - {{ site_name }}',
                'body_html': _base_html('Reset Your Password', purple,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Click the button below to reset your password:</p>'
                    '<div style="text-align:center;margin:30px 0;">'
                    '<a href="{{ reset_url }}" style="background:linear-gradient(135deg,#4f46e5,#7c3aed);color:#ffffff;padding:14px 32px;text-decoration:none;border-radius:8px;font-size:16px;font-weight:600;">Reset Password</a>'
                    '</div>'
                    '<p style="font-size:14px;color:#6b7280;">If you did not request this, you can safely ignore this email.</p>'
                ),
                'body_text': 'Reset Your Password\n\nHello {{ user_name }},\n\nReset link: {{ reset_url }}\n\nIf you did not request this, ignore this email.',
                'variables_help': 'user_name, reset_url, site_name, current_year',
            },
            {
                'template_key': 'contact_acknowledgment',
                'subject': 'We Received Your Message - {{ site_name }}',
                'body_html': _base_html('Message Received', purple,
                    '<p style="font-size:16px;color:#374151;">Hello {{ user_name }},</p>'
                    '<p style="font-size:16px;color:#374151;">Thank you for contacting us. We will respond within 24 hours.</p>'
                    '<div style="background:#f3f4f6;border-radius:8px;padding:20px;margin:20px 0;">'
                    '<p style="margin:0;color:#6b7280;">Subject: {{ subject }}</p>'
                    '</div>'
                ),
                'body_text': (
                    'Message received\n\nHello {{ user_name }},\n\n'
                    'Thank you for contacting {{ site_name }} about "{{ subject }}". '
                    'We will respond as soon as possible.\n\n'
                    'Visit: https://{{ site_domain }}/\n'
                    'Support: {{ support_email }}'
                ),
                'variables_help': (
                    'user_name, user_email, subject, site_name, site_domain, support_email, '
                    'unsubscribe_url, current_year'
                ),
            },
        ]

        created_count = 0
        updated_count = 0

        for tmpl_data in templates:
            template, created = EmailTemplate.objects.update_or_create(
                template_key=tmpl_data['template_key'],
                defaults={
                    'subject': tmpl_data['subject'],
                    'body_html': tmpl_data['body_html'],
                    'body_text': tmpl_data['body_text'],
                    'variables_help': tmpl_data['variables_help'],
                    'is_active': True,
                }
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Email templates: {created_count} created, {updated_count} updated'
        ))
        self.stdout.write(
            '\nProduction mail: set EMAIL_BACKEND=smtp (default when DJANGO_DEBUG=false), '
            'EMAIL_HOST, EMAIL_PORT, EMAIL_USE_TLS, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, '
            'DEFAULT_FROM_EMAIL, FRONTEND_URL, SITE_DOMAIN in .env (see .env.example).\n'
        )
