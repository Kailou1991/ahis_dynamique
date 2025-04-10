from django.contrib import admin
from .models import CategorieActe, TypeActe, DemandeActe, Justificatif, SuiviDemande

admin.site.register(CategorieActe)
admin.site.register(TypeActe)
admin.site.register(DemandeActe)
admin.site.register(Justificatif)
admin.site.register(SuiviDemande)
