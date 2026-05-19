from django.contrib import admin
from django.contrib import messages
from .models import Withdrawal


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'status', 'withdrawal_method', 'reference', 'created_at']
    list_filter = ['status', 'withdrawal_method', 'created_at']
    search_fields = ['user__email', 'reference', 'admin_notes']
    date_hierarchy = 'created_at'
    readonly_fields = ['reference']
    actions = ['approve_withdrawals', 'reject_withdrawals', 'complete_withdrawals']

    def save_model(self, request, obj, form, change):
        # Changing status on the change form must use approve()/reject() so the linked
        # Transaction row is updated from pending → approved/rejected. Otherwise the
        # withdrawal row shows approved in admin but users still see "pending" on
        # Transactions (and inconsistent state elsewhere).
        if change and form is not None and 'status' in form.changed_data:
            prior = Withdrawal.objects.filter(pk=obj.pk).values_list('status', flat=True).first()
            notes = (form.cleaned_data.get('admin_notes') or '') if form.cleaned_data else ''
            if prior == 'pending' and obj.status == 'approved':
                w = Withdrawal.objects.get(pk=obj.pk)
                try:
                    w.approve(request.user, notes)
                except ValueError as e:
                    self.message_user(request, str(e), level=messages.ERROR)
                    return
                obj.refresh_from_db()
                return
            if prior == 'pending' and obj.status == 'rejected':
                w = Withdrawal.objects.get(pk=obj.pk)
                try:
                    w.reject(request.user, notes)
                except ValueError as e:
                    self.message_user(request, str(e), level=messages.ERROR)
                    return
                obj.refresh_from_db()
                return
        super().save_model(request, obj, form, change)

    def approve_withdrawals(self, request, queryset):
        for withdrawal in queryset.filter(status='pending'):
            withdrawal.approve(request.user)
    approve_withdrawals.short_description = 'Approve selected withdrawals'
    
    def reject_withdrawals(self, request, queryset):
        for withdrawal in queryset.filter(status='pending'):
            withdrawal.reject(request.user)
    reject_withdrawals.short_description = 'Reject selected withdrawals'
    
    def complete_withdrawals(self, request, queryset):
        for withdrawal in queryset.filter(status__in=['approved', 'processing']):
            withdrawal.complete()
    complete_withdrawals.short_description = 'Complete selected withdrawals'
