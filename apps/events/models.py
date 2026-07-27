from django.conf import settings
from django.db import models
from django.utils import timezone


class Event(models.Model):
    """Event bahtsul masail. Lihat RENCANA.md §5 untuk field banner & link_notulensi."""

    class Status(models.TextChoices):
        AKAN_DATANG = 'akan_datang', 'Akan Datang'
        BERLANGSUNG = 'berlangsung', 'Berlangsung'
        SELESAI = 'selesai', 'Selesai'

    judul = models.CharField(max_length=255)
    banner = models.ImageField(upload_to='events/banners/', blank=True, null=True)
    deskripsi = models.TextField(blank=True, help_text='Markdown')
    tanggal_mulai = models.DateTimeField()
    tanggal_selesai = models.DateTimeField()
    batas_pengajuan_soal = models.DateTimeField(
        help_text='Batas waktu delegasi boleh mengajukan soal untuk event ini.'
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AKAN_DATANG)
    link_notulensi = models.URLField(
        blank=True,
        help_text=(
            "Link Google Docs/Microsoft Word Online (mode share 'view only'), ditempel manual "
            'oleh admin saat membuat/edit event. Kosongkan kalau event ini tidak punya catatan.'
        ),
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='events_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-tanggal_mulai']

    def __str__(self):
        return self.judul

    @property
    def catatan_is_active(self):
        """Tombol link_notulensi hanya aktif selama event belum 'selesai' (lihat RENCANA.md §5)."""
        return bool(self.link_notulensi) and self.status != self.Status.SELESAI

    @property
    def bisa_menerima_soal(self):
        return self.status == self.Status.AKAN_DATANG and timezone.now() < self.batas_pengajuan_soal


class QuestionSubmission(models.Model):
    """Pengajuan soal publik (tanpa akun) untuk suatu event. Lihat RENCANA.md §7."""

    class Status(models.TextChoices):
        BARU = 'baru', 'Baru'
        DIREVIEW = 'direview', 'Direview'
        DITERIMA = 'diterima', 'Diterima'
        DITOLAK = 'ditolak', 'Ditolak'

    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='submissions')
    nama_pengirim = models.CharField(max_length=255)
    delegasi_asal = models.CharField(max_length=255)
    file_pdf = models.FileField(upload_to='submissions/')
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.BARU)
    catatan_admin = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-submitted_at']

    def __str__(self):
        return f'{self.nama_pengirim} ({self.delegasi_asal}) — {self.event}'
