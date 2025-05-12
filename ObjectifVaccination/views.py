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
from ChiffreVaccination.models import ChiffreVaccination
from django.contrib.postgres.aggregates import ArrayAgg
from django.db.models import Subquery, OuterRef
from django.core.exceptions import ObjectDoesNotExist
import io
import pandas as pd
from django.http import HttpResponse
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import ObjectifVaccination
from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
from Espece.models import Espece
from Maladie.models import Maladie
from Campagne.models import Campagne

@login_required
def telecharger_modele_objectif(request):
    output = io.BytesIO()
    columns = ["Campagne", "Type_Campagne", "Effectif_Eligible", "Objectif", "Espece", "Maladie", "Region", "Departement"]
    df = pd.DataFrame(columns=columns)
    df.to_excel(output, index=False)
    output.seek(0)

    response = HttpResponse(output.read(), content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=modele_objectif_vaccination.xlsx'
    return response


@login_required
def importer_objectifs_excel(request):
    if request.method == "POST" and request.FILES.get("excel_file"):
        excel_file = request.FILES["excel_file"]

        try:
            df = pd.read_excel(excel_file)
        except Exception as e:
            messages.error(request, f"Erreur de lecture du fichier : {e}")
            return redirect('objectif_vaccination_list')

        # Vérification des colonnes attendues
        colonnes_attendues = {
            "Campagne", "Type_Campagne", "Effectif_Eligible", "Objectif",
            "Espece", "Maladie", "Region", "Departement"
        }

        colonnes_fichier = set(df.columns.str.strip())  # Trim les noms de colonnes
        colonnes_manquantes = colonnes_attendues - colonnes_fichier

        if colonnes_manquantes:
            messages.error(
                request,
                f"Le fichier Excel est invalide. Colonnes manquantes : {', '.join(colonnes_manquantes)}"
            )
            return redirect('objectif_vaccination_list')

        # Traitement des lignes
        for _, row in df.iterrows():
            campagne, _ = Campagne.objects.get_or_create(
                Campagne__iexact=row["Campagne"].strip(),
                defaults={"Campagne": row["Campagne"], "type_campagne": row["Type_Campagne"]}
            )
            espece, _ = Espece.objects.get_or_create(
                Espece__iexact=row["Espece"].strip(),
                defaults={"Espece": row["Espece"]}
            )
            maladie, _ = Maladie.objects.get_or_create(
                Maladie__iexact=row["Maladie"].strip(),
                defaults={"Maladie": row["Maladie"]}
            )
            region, _ = Region.objects.get_or_create(
                Nom__iexact=row["Region"].strip(),
                defaults={"Nom": row["Region"]}
            )
            departement, _ = Departement.objects.get_or_create(
                Nom__iexact=row["Departement"].strip(),
                Region=region,
                defaults={"Nom": row["Departement"], "Region": region}
            )
           

            ObjectifVaccination.objects.update_or_create(
                campagne=campagne,
                espece=espece,
                maladie=maladie,
                region=region,
                departement=departement,
                defaults={
                    "effectif_eligible": int(row["Effectif_Eligible"]),
                    "objectif": int(row["Objectif"]),
                    "user": request.user,
                }
            )

        messages.success(request, "Objectifs importés avec succès.")
    else:
        messages.error(request, "Aucun fichier valide soumis.")

    return redirect('objectif_vaccination_list')

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def objectif_vaccination_list(request):
    # Récupérer les paramètres de filtre
    last_campagne = Campagne.objects.last()
    campagne_id_max = str(last_campagne.Campagne) if last_campagne else None

    region_id = request.session.get('region_id')
    departement_id = request.session.get('departement_id')

    # Filtrer les objectifs en fonction de la région et du département
    if not region_id:
        objectifs = ObjectifVaccination.objects.all()
    elif region_id and not departement_id:
        objectifs = ObjectifVaccination.objects.filter(region=region_id)
    else:
        objectifs = ObjectifVaccination.objects.filter(region=region_id, departement=departement_id)

    # Appliquer les filtres supplémentaires
    selected_maladie = request.POST.get('maladie')
    selected_campagne = request.POST.get('campagne')

    if selected_maladie:
        objectifs = objectifs.filter(maladie__id=selected_maladie)
    if selected_campagne:
        objectifs = objectifs.filter(campagne__id=selected_campagne)

    # Calculer les totaux après filtrage
    total_effectif_eligible = objectifs.aggregate(Sum('effectif_eligible'))['effectif_eligible__sum'] or 0
    total_objectif = objectifs.aggregate(Sum('objectif'))['objectif__sum'] or 0

    # Récupérer les IDs des maladies présentes dans ObjectifVaccination et ChiffreVaccination
    maladies_objectif_ids = ObjectifVaccination.objects.values_list('maladie_id', flat=True).distinct()
    maladies_chiffre_ids = ChiffreVaccination.objects.values_list('maladie_id', flat=True).distinct()
    maladies_ids = set(maladies_objectif_ids).union(set(maladies_chiffre_ids))

    # Filtrer les maladies en fonction des IDs récupérés
    maladies = Maladie.objects.filter(id__in=maladies_ids).annotate(
        especes=ArrayAgg('Espece__Espece', distinct=True)
    ).values('id', 'Maladie', 'Type', 'especes')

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