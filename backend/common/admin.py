from django.contrib import admin

from common.models import Commune


@admin.register(Commune)
class CommuneAdmin(admin.ModelAdmin):
    list_display = ("nom", "code_insee", "dep")
    search_fields = ("nom", "code_insee")
    list_filter = ("dep",)
