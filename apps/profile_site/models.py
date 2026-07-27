from django.core.exceptions import ValidationError
from django.db import models


class MahadProfile(models.Model):
    """Profil mahad/madrasah. Singleton — hanya boleh ada satu baris (lihat RENCANA.md §5).

    total_arsip_keputusan & status_kegiatan TIDAK disimpan di sini — keduanya dihitung
    on-the-fly di serializer/view (lihat RENCANA.md §5a) supaya tidak pernah basi.
    """

    nama = models.CharField(max_length=255)
    sejarah = models.TextField(blank=True, help_text='Markdown')
    visi_misi = models.TextField(blank=True, help_text='Markdown')
    logo = models.ImageField(upload_to='profile/', blank=True, null=True)
    alamat = models.TextField(blank=True)
    kontak = models.CharField(max_length=255, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        if not self.pk and MahadProfile.objects.exists():
            raise ValidationError('Hanya boleh ada satu MahadProfile.')

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.nama
