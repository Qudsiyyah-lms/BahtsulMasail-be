from django.contrib import admin

from .models import MahadProfile


@admin.register(MahadProfile)
class MahadProfileAdmin(admin.ModelAdmin):
    list_display = ('nama', 'updated_at')

    def has_add_permission(self, request):
        # Singleton: cegah admin bikin baris kedua lewat UI.
        return not MahadProfile.objects.exists()
