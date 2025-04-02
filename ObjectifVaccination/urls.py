from django.urls import path
from .views import (
    objectif_vaccination_list,
    objectif_vaccination_create,
    objectif_vaccination_update,
    objectif_vaccination_delete,
    get_departements,
    get_communes,
    detail_objectif_vaccination,
    get_maladies,
    importer_objectifs_excel,
    telecharger_modele_objectif
)

urlpatterns = [
    path('list_objectif/', objectif_vaccination_list, name='objectif_vaccination_list'),
    path('nouveau/', objectif_vaccination_create, name='objectif_vaccination_create'),
    path('modifier/<int:pk>/', objectif_vaccination_update, name='objectif_vaccination_update'),
    path('supprimer/<int:pk>/', objectif_vaccination_delete, name='objectif_vaccination_delete'),
    path('detail_objectif_vaccination/<int:pk>/', detail_objectif_vaccination, name='detail_objectif_vaccination'), 
   
    path('nouveau/get_departements/', get_departements, name='get_departements'),
    path('nouveau/get_communes/', get_communes, name='get_communes'),
    path('nouveau/get_maladies/', get_maladies, name='get_maladies'),
    # Routes pour import/export Excel
    path('import-excel/', importer_objectifs_excel, name='importer_objectifs_excel'),
    path('telecharger-modele/', telecharger_modele_objectif, name='telecharger_modele_objectif'),
]
