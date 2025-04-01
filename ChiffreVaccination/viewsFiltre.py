# views.py
from django.http import JsonResponse
from .models import Departement, Commune,Maladie
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from data_initialization.decorators import group_required


# Filtrage dynamique
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne')
def get_departements(request):
    region_id = request.session.get('region_id')
    departement_id = request.session.get('departement_id')
    if not region_id or (not region_id  and not departement_id ) :
        region_id = request.GET.get('region_id')
        departements = Departement.objects.filter(Region_id=region_id).values('id', 'Nom')
    elif region_id and not departement_id:
        departements = Departement.objects.filter(Region_id=region_id).values('id', 'Nom')
    elif region_id and departement_id:
        departements = Departement.objects.filter(Region_id=region_id,id=departement_id).values('id', 'Nom')
    return JsonResponse(list(departements), safe=False)
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne')
def get_communes(request):
    departement_id = request.session.get('departement_id')
    if not departement_id:
      departement_id = request.GET.get('departement_id')
    communes = Commune.objects.filter(DepartementID_id=departement_id).values('id', 'Nom')
    return JsonResponse(list(communes), safe=False)

def get_maladies(request):
    espece_id = request.GET.get('Espece_id')
    if espece_id:
        # Filtrer les maladies liées à l'espèce spécifique
        maladies = Maladie.objects.filter(Espece__id=espece_id).values('id', 'Maladie')
        return JsonResponse(list(maladies), safe=False)
    else:
        # Retourner une réponse vide si aucun espece_id n'est fourni
        return JsonResponse([], safe=False)
