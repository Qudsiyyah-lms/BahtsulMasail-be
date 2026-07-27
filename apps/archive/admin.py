from django.contrib import admin

from .models import Keputusan, SoalJawaban


class SoalJawabanInline(admin.StackedInline):
    model = SoalJawaban
    extra = 1
    fields = ('nomor_soal', 'deskripsi_soal', 'jawaban_dan_tabir')


@admin.register(Keputusan)
class KeputusanAdmin(admin.ModelAdmin):
    list_display = ('judul', 'status', 'event', 'published_at', 'created_by')
    list_filter = ('status',)
    search_fields = ('judul',)
    prepopulated_fields = {'slug': ('judul',)}
    inlines = [SoalJawabanInline]
