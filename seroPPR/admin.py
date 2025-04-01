from django.contrib import admin
from .models import resultatAnimal, ResultatVillage, ResultatCommune, ResultatRegion, ResultatNational

@admin.register(resultatAnimal)
class resultatAnimalAdmin(admin.ModelAdmin):
    list_display = ('numero_animal_preleve', 'espece_prelevee', 'maladie','region', 'commune', 'village', 'sexe', 'classe_age', 'vaccine', 'resultat_labo')
    list_filter = ('maladie', 'commune', 'village', 'vaccine', 'sexe')
    search_fields = ('numero_animal_preleve', 'espece_prelevee', 'maladie', 'commune', 'village')
    ordering = ('maladie', 'commune', 'village')

@admin.register(ResultatVillage)
class ResultatVillageAdmin(admin.ModelAdmin):
    list_display = ('type_sero', 'positif', 'negatif', 'douteux', 'effectif_preleve_valable', 'prob')
    list_filter = ('positif', 'negatif', 'douteux')
   
@admin.register(ResultatCommune)
class ResultatCommuneAdmin(admin.ModelAdmin):
    list_display = ('type_sero', 'somme_prob_village', 'nb_total_village_com', 'nb_village_echan_com', 'prob_commune')
    list_filter = ('nb_total_village_com', 'nb_village_echan_com')
    

@admin.register(ResultatRegion)
class ResultatRegionAdmin(admin.ModelAdmin):
    list_display = ('type_sero', 'nb_com_ech', 'nb_com_region', 'somme_prob_commune_par_region', 'proportion_poids_region_pays', 'prevalence_estimee')
    list_filter = ('nb_com_region',)
    

@admin.register(ResultatNational)
class ResultatNationalAdmin(admin.ModelAdmin):
    list_display = ('type_sero', 'taux_prevalence_nationale', 'erreur_standard', 'intervalle_confiance_inferieur', 'intervalle_confiance_superieur')
    list_filter = ('taux_prevalence_nationale',)
   
