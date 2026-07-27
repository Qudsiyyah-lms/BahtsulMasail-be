from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class AdminUser(AbstractUser):
    """Akun admin dashboard. Lihat RENCANA.md §5/§6 untuk alur 2FA & handover."""

    is_superadmin = models.BooleanField(
        default=False,
        help_text='Boleh membuat/menonaktifkan admin lain dan reset 2FA mereka.',
    )
    must_change_password = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='created_admins'
    )

    def __str__(self):
        return self.username


class TOTPDevice(models.Model):
    """Perangkat 2FA (authenticator app) milik satu AdminUser.

    `secret` sengaja disimpan sebagai CharField di skeleton ini — enkripsi at-rest
    (lihat RENCANA.md §5) ditambahkan saat implementasi alur login/2FA di Fase 1,
    supaya field encryption tidak perlu diputuskan sebelum logic-nya jadi.
    """

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='totp_device')
    secret = models.CharField(max_length=64)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    recovery_codes = models.JSONField(default=list, blank=True, help_text='Hash dari recovery code sekali pakai.')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'TOTP untuk {self.user}'


class AdminAuditLog(models.Model):
    """Jejak aksi admin (buat event, upload putusan, dsb) — penting untuk institusi dengan pergantian pengurus."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='audit_logs')
    action = models.CharField(max_length=255)
    target_repr = models.CharField(max_length=255, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.timestamp:%Y-%m-%d %H:%M} — {self.user} — {self.action}'
