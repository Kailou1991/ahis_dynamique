from django.shortcuts import render, get_object_or_404, redirect
from django.http import HttpResponse
from .models import ObjectifVaccination
from .form import ObjectifVaccinationForm
from django.http import JsonResponse
from .models import Commune,Departement
from django.db.models import Sum
from django.contrib.auth import authenticate, login as auth_login
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import user_passes_test
from data_initialization.decorators import group_required
from .models import ObjectifVaccination, Maladie, Campagne 
from django.contrib.postgres.aggregates import ArrayAgg
from django.db.models import Subquery, OuterRef
from django.core.exceptions import ObjectDoesNotExist


@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def objectif_vaccination_list(request):
    # Récupérer les paramètres de filtre
    last_campagne = Campagne.objects.last()
    if last_campagne is not None:
        campagne_id_max = str(last_campagne.Campagne)
    else:
        campagne_id_max = None

    region_id = request.session.get('region_id')
    departement_id = request.session.get('departement_id')

    if not region_id:
        objectifs = ObjectifVaccination.objects.all()
    elif region_id and not departement_id:
        objectifs = ObjectifVaccination.objects.filter(region=region_id)
    elif region_id and departement_id:
        objectifs = ObjectifVaccination.objects.filter(region=region_id, departement=departement_id)

    selected_maladie = request.POST.get('maladie')
    selected_campagne = request.POST.get('campagne')

    if selected_maladie:
        objectifs = objectifs.filter(maladie__id=selected_maladie)
    if selected_campagne:
        objectifs = objectifs.filter(campagne__id=selected_campagne)

    # Calculer les totaux après filtrage
    total_effectif_eligible = objectifs.aggregate(Sum('effectif_eligible'))['effectif_eligible__sum'] or 0
    total_objectif = objectifs.aggregate(Sum('objectif'))['objectif__sum'] or 0

    # Passer les options de maladies et campagnes pour le formulaire de sélection
    subquery = Maladie.objects.filter(id=OuterRef('id')).annotate(especes=ArrayAgg('Espece__Espece', distinct=True)).values('especes')
    maladies = Maladie.objects.annotate(especes=Subquery(subquery[:1])).values('id', 'Maladie', 'Type', 'especes')

    campagnes = Campagne.objects.all()

    context = {
        'objectifs': objectifs,
        'total_effectif_eligible': total_effectif_eligible,
        'total_objectif': total_objectif,
        'maladies': maladies,
        'campagnes': campagnes,
        'selected_maladie': selected_maladie,
        'selected_campagne': selected_campagne,
        'campagne_id_max': campagne_id_max,
    }

    return render(request, 'ObjectifVaccination/objectif_vaccination_list.html', context)


@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def objectif_vaccination_create(request):
    last_campagne = Campagne.objects.last()
    if last_campagne is not None:
        campagne_id_max = str(last_campagne.Campagne)
        campagne_id = str(last_campagne.id)
    else:
        campagne_id_max = None
        campagne_id = None

    if request.method == 'POST':
        form = ObjectifVaccinationForm(request.POST, user=request.user, session=request.session)
        if form.is_valid():
            form.save()
            return redirect('objectif_vaccination_list')
    else:
        form = ObjectifVaccinationForm(user=request.user, session=request.session)
    
    return render(request, 'ObjectifVaccination/objectif_vaccination_form.html', {
        'form': form,
        'campagne_id_max': campagne_id_max,
        'campagne_id': campagne_id
    })
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def objectif_vaccination_update(request, pk):
    objectif = get_object_or_404(ObjectifVaccination, pk=pk)
    if request.method == 'POST':
        form = ObjectifVaccinationForm(request.POST, instance=objectif,user=request.user, session=request.session)
        if form.is_valid():
            form.save()
            return redirect('objectif_vaccination_list')
    else:
        form = ObjectifVaccinationForm(instance=objectif,user=request.user, session=request.session)
    return render(request, 'ObjectifVaccination/objectif_vaccination_form.html', {'form': form})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def objectif_vaccination_delete(request, pk):
    objectif = get_object_or_404(ObjectifVaccination, pk=pk)
    if request.method == 'POST':
        objectif.delete()
        return redirect('objectif_vaccination_list')
    return render(request, 'ObjectifVaccination/objectif_vaccination_confirm_delete.html', {'objectif': objectif})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def detail_objectif_vaccination(request, pk):
   objectif = get_object_or_404(ObjectifVaccination, pk=pk)

   return render(request, 'ObjectifVaccination/objectif_vaccination_detail.html', {'objectif': objectif})



# Filtrage dynamique
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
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
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def get_communes(request):
    departement_id = request.session.get('departement_id')
    if not departement_id:
      departement_id = request.GET.get('departement_id')
    communes = Commune.objects.filter(DepartementID_id=departement_id).values('id', 'Nom')
    return JsonResponse(list(communes), safe=False)
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def get_maladies(request):
    espece_id = request.GET.get('Espece_id')
    if espece_id:
        # Filtrer les maladies liées à l'espèce spécifique
        maladies = Maladie.objects.filter(Espece__id=espece_id).values('id', 'Maladie')
        return JsonResponse(list(maladies), safe=False)
    else:
        # Retourner une réponse vide si aucun espece_id n'est fourni
        return JsonResponse([], safe=False)