from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AdminAuditLog, AdminUser, TOTPDevice


@admin.register(AdminUser)
class AdminUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Bahtsul Masail', {'fields': ('is_superadmin', 'must_change_password', 'created_by')}),
    )
    list_display = ('username', 'email', 'is_superadmin', 'is_staff', 'is_active')


@admin.register(TOTPDevice)
class TOTPDeviceAdmin(admin.ModelAdmin):
    list_display = ('user', 'confirmed_at', 'created_at')
    readonly_fields = ('secret', 'recovery_codes')


@admin.register(AdminAuditLog)
class AdminAuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'user', 'action', 'target_repr')
    list_filter = ('action',)
    ordering = ('-timestamp',)
