from django.contrib import admin
from django.contrib import messages
from .models import DepositRequest


@admin.register(DepositRequest)
class DepositRequestAdmin(admin.ModelAdmin):
    list_display = ['user', 'amount', 'status', 'payment_method', 'reference', 'created_at', 'approved_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['user__email', 'reference', 'admin_review_notes']
    date_hierarchy = 'created_at'
    readonly_fields = ['reference', 'approved_at', 'rejected_at']
    actions = ['approve_deposits', 'reject_deposits']

    def save_model(self, request, obj, form, change):
        # Changing status on the change form must use approve()/reject() so balance and
        # Transaction rows are created. Actions and the admin API already call those methods.
        if (
            change
            and form is not None
            and 'status' in form.changed_data
        ):
            prior = DepositRequest.objects.filter(pk=obj.pk).values_list('status', flat=True).first()
            notes = (form.cleaned_data.get('admin_review_notes') or '') if form.cleaned_data else ''
            if prior == 'pending' and obj.status == 'approved':
                deposit = DepositRequest.objects.get(pk=obj.pk)
                try:
                    deposit.approve(request.user, notes)
                except ValueError as e:
                    self.message_user(request, str(e), level=messages.ERROR)
                    return
                obj.refresh_from_db()
                return
            if prior == 'pending' and obj.status == 'rejected':
                deposit = DepositRequest.objects.get(pk=obj.pk)
                try:
                    deposit.reject(request.user, notes)
                except ValueError as e:
                    self.message_user(request, str(e), level=messages.ERROR)
                    return
                obj.refresh_from_db()
                return
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        """Optimize queryset by selecting related user."""
        qs = super().get_queryset(request)
        return qs.select_related('user')
    
    def approve_deposits(self, request, queryset):
        approved_count = 0
        skipped_count = 0
        for deposit in queryset.filter(status='pending'):
            try:
                deposit.approve(request.user)
                approved_count += 1
            except Exception as e:
                self.message_user(request, f'Error approving deposit {deposit.reference}: {str(e)}', level=messages.ERROR)
                skipped_count += 1
        
        if approved_count > 0:
            self.message_user(request, f'Successfully approved {approved_count} deposit(s).', level=messages.SUCCESS)
        if skipped_count == 0 and approved_count == 0:
            self.message_user(request, 'No pending deposits selected.', level=messages.WARNING)
    approve_deposits.short_description = 'Approve selected deposits'
    
    def reject_deposits(self, request, queryset):
        rejected_count = 0
        for deposit in queryset.filter(status='pending'):
            try:
                deposit.reject(request.user)
                rejected_count += 1
            except Exception as e:
                self.message_user(request, f'Error rejecting deposit {deposit.reference}: {str(e)}', level=messages.ERROR)
        
        if rejected_count > 0:
            self.message_user(request, f'Successfully rejected {rejected_count} deposit(s).', level=messages.SUCCESS)
    reject_deposits.short_description = 'Reject selected deposits'
