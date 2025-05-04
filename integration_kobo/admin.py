from django.contrib import admin
from .models import FormulaireKobo, SyncLog

@admin.register(FormulaireKobo)
class FormulaireAdmin(admin.ModelAdmin):
    list_display = ("nom", "uid", "parser", "actif")

@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ("formulaire", "date_sync", "status", "message")
