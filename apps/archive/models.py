from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Keputusan(models.Model):
    """Arsip hasil keputusan bahtsul masail, ditampilkan seperti blog. Lihat RENCANA.md §5."""

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        PUBLISHED = 'published', 'Published'

    judul = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    event = models.ForeignKey(
        'events.Event', null=True, blank=True, on_delete=models.SET_NULL, related_name='keputusan_list'
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='keputusan_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-published_at', '-created_at']
        verbose_name_plural = 'Keputusan'

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.judul)
            slug = base_slug
            i = 1
            while Keputusan.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                i += 1
                slug = f'{base_slug}-{i}'
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.judul


class SoalJawaban(models.Model):
    """Satu blok Soal N dalam sebuah Keputusan. Lihat RENCANA.md §5 & wireframe form upload."""

    keputusan = models.ForeignKey(Keputusan, on_delete=models.CASCADE, related_name='soal_jawaban')
    nomor_soal = models.PositiveIntegerField()
    deskripsi_soal = models.TextField(help_text="Markdown — label UI 'Deskripsi dan Soal'")
    jawaban_dan_tabir = models.TextField(help_text="Markdown — label UI 'Jawaban dan Ta'bir'")

    class Meta:
        ordering = ['nomor_soal']
        unique_together = [('keputusan', 'nomor_soal')]
        verbose_name = 'Soal & Jawaban'
        verbose_name_plural = 'Soal & Jawaban'

    def __str__(self):
        return f'{self.keputusan} — Soal {self.nomor_soal}'
