from django.urls import path
from . import views

urlpatterns = [
    path('campagnes/', views.liste_campagnes, name='liste_campagnes'),
    path('campagne/ouvrir/<int:id>/', views.ouvrir_campagne, name='ouvrir_campagne'),
]
