from django.contrib import admin
from .models import ChiffreVaccination

# Enregistrement du modèle ChiffreVaccination dans l'admin
@admin.register(ChiffreVaccination)
class ChiffreVaccinationAdmin(admin.ModelAdmin):
    list_display = ('campagne', 'date_vaccination', 'maladie', 'espece', 'effectif_vacciné', 'region', 'departement', 'commune')
    search_fields = ('campagne__libelle', 'maladie__nom', 'espece__nom', 'region__nom', 'departement__nom', 'commune__nom')
    list_filter = ('campagne', 'maladie', 'espece', 'region', 'departement', 'commune')
