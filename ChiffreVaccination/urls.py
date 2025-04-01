from django.urls import path
from .views import *
from .viewsFiltre import * 
from .viewsListe_Vaccination import *
from .viewsUpdate_Vaccination import *
from .viewsDelete_Vaccination import *
from django.urls import include
from rest_framework.routers import DefaultRouter
from .views import ChiffreVaccinationViewSet
from django.contrib.auth.decorators import login_required


#router = DefaultRouter()
#router.register(r'chiffrevaccination', ChiffreVaccinationViewSet)

urlpatterns = [
    path('ajouter_chiffre_vaccination/', ajouter_chiffre_vaccination, name='ajouter_chiffre_vaccination'),
    path('ajouter_chiffre_vaccination/get_departements/', get_departements, name='get_departements'),
    path('ajouter_chiffre_vaccination/get_communes/', get_communes, name='get_communes'),
    path('ajouter_chiffre_vaccination/get_maladies', get_maladies, name='get_maladies'),
   
    path('update/<int:pk>/', update_chiffre_vaccination, name='update_chiffre_vaccination'),
    path('delete/<int:pk>/', delete_chiffre_vaccination, name='delete_chiffre_vaccination'),
    path('list/', list_chiffre_vaccination, name='list_chiffre_vaccination'),
    path('detail_chiffre_vaccination/<int:pk>/', detail_chiffre_vaccination, name='detail_chiffre_vaccination'), 
    path('vaccination-export/', vaccination_export, name='vaccination_export'),
    path('tableau_de_bord/', tableau_de_bord, name='tableau_de_bord'),
    
   ###pour API
   # path('', include(router.urls)),

]
