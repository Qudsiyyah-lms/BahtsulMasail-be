from django.contrib import admin

from .models import Event, QuestionSubmission


class QuestionSubmissionInline(admin.TabularInline):
    model = QuestionSubmission
    extra = 0
    fields = ('nama_pengirim', 'delegasi_asal', 'file_pdf', 'status', 'submitted_at')
    readonly_fields = ('submitted_at',)


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('judul', 'status', 'tanggal_mulai', 'batas_pengajuan_soal', 'catatan_is_active')
    list_filter = ('status',)
    search_fields = ('judul',)
    inlines = [QuestionSubmissionInline]

    @admin.display(boolean=True, description='Catatan aktif')
    def catatan_is_active(self, obj):
        return obj.catatan_is_active


@admin.register(QuestionSubmission)
class QuestionSubmissionAdmin(admin.ModelAdmin):
    list_display = ('nama_pengirim', 'delegasi_asal', 'event', 'status', 'submitted_at')
    list_filter = ('status', 'event')
    search_fields = ('nama_pengirim', 'delegasi_asal')
