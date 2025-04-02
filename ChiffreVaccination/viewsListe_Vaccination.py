from django.db.models import Sum
from django.shortcuts import render, get_object_or_404
from .models import ChiffreVaccination
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from data_initialization.decorators import group_required
from .models import Maladie,Campagne
from django.contrib.postgres.aggregates import ArrayAgg
from django.db.models import Subquery, OuterRef
from django.core.paginator import Paginator

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def list_chiffre_vaccination(request):

    # Vérification de l'existence de campagnes avant de récupérer l'ID max
    last_campagne = Campagne.objects.last()
    campagne_id_max = str(last_campagne.Campagne) if last_campagne else None

    #campagne_id_max = str(Campagne.objects.last().Campagne)  # ✅ Récupération directe de l'ID max

    selected_maladie = request.POST.get('maladie')  # ✅ Utilisation de GET pour la pagination
    selected_campagne = request.POST.get('campagne')

    # ✅ Préchargement intelligent des relations pour éviter les requêtes en cascade
    chiffres_vaccination = ChiffreVaccination.objects.select_related(
        "maladie", "espece", "campagne", "region", "departement", "commune"
    ).only(
        "maladie_id", "espece_id", "effectif_vacciné", "effectif_marqué", "region_id",
        "departement_id", "commune_id", "campagne_id"
    )

    # ✅ Filtrage par groupe d'utilisateur
    user_groups = request.user.groups.values_list('name', flat=True)
    
    if "Administrateur Système" in user_groups or "Superviseur de Campagne" in user_groups or "Directeur de la Santé Animale" in user_groups:
        pass  # Accès total
    elif "Administrateur Régional" in user_groups:
        region_id = request.session.get('region_id')
        if not region_id:
            return HttpResponseForbidden("La région de l'utilisateur n'est pas définie.")
        chiffres_vaccination = chiffres_vaccination.filter(region_id=region_id)
    elif "Administrateur Départemental" in user_groups:
        departement_id = request.session.get('departement_id')
        if not departement_id:
            return HttpResponseForbidden("Le département de l'utilisateur n'est pas défini.")
        chiffres_vaccination = chiffres_vaccination.filter(departement_id=departement_id)
    else:
        return HttpResponseForbidden("Vous n'avez pas la permission d'accéder à cette page.")

    # ✅ Application des filtres
    if selected_maladie:
        chiffres_vaccination = chiffres_vaccination.filter(maladie_id=selected_maladie)
    if selected_campagne:
        chiffres_vaccination = chiffres_vaccination.filter(campagne_id=selected_campagne)

    # ✅ Calcul des totaux en une seule requête
    totals = chiffres_vaccination.aggregate(
        total_vaccine=Sum("effectif_vacciné", default=0),
        total_marked=Sum("effectif_marqué", default=0)
    )

    # ✅ Optimisation de la récupération des maladies avec espèces
    subquery = Maladie.objects.filter(id=OuterRef('id')).annotate(
        especes=ArrayAgg('Espece__Espece', distinct=True)
    ).values('especes')

   # maladies = Maladie.objects.annotate(especes=Subquery(subquery[:1])).values('id', 'Maladie', 'Type', 'especes')
    maladies = Maladie.objects.filter(id__in=ChiffreVaccination.objects.values('maladie')).distinct()
    
    # ✅ Pagination pour éviter de surcharger la mémoire
    paginator = Paginator(chiffres_vaccination, 50)  # Charge 50 enregistrements par page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'chiffres_vaccination': page_obj,
        'total_vaccine': totals['total_vaccine'],
        'total_marked': totals['total_marked'],
        'maladies': maladies,
        'campagnes': Campagne.objects.values("id", "Campagne","type_campagne"),  # ✅ Récupération minimale
        'selected_maladie': selected_maladie,
        'selected_campagne': selected_campagne,
        'campagne_id_max': campagne_id_max,
    }

    return render(request, 'chiffreVaccination/liste_chiffre_vaccination.html', context)

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def detail_chiffre_vaccination(request, pk):
       
    chiffres_vaccination= get_object_or_404(ChiffreVaccination, pk=pk)
    context = {
            'chiffres_vaccination': chiffres_vaccination,
            
        }
    return render(request, 'chiffreVaccination/chiffre_vaccination_detail.html',context)



######## Fake Data ####################################################################
import random
from datetime import timedelta
from django.utils import timezone
from Campagne.models import Campagne
from Espece.models import Espece
from Maladie.models import Maladie
from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
from ObjectifVaccination.models import ObjectifVaccination

# Fonction pour générer des objectifs de vaccination fictifs avec les ajustements
def create_fictitious_objectifs_vaccination(n=200):
    # Plages des ID
    communes = Commune.objects.filter(id__range=[1, 264])
    departements = Departement.objects.filter(id__range=[1, 50])
    # Mise à jour maladie_id pour être 12 ou 100
    maladies = Maladie.objects.filter(id__in=[12, 100])
    regions = Region.objects.filter(id__range=[1, 8])
    campagne = Campagne.objects.get(id=1)

    for _ in range(n):
        commune = random.choice(communes)
        departement = random.choice(departements)
        maladie = random.choice(maladies)
        region = random.choice(regions)

        # Sélection de l'espece en fonction de la maladie
        if maladie.id == 12:
            especes = Espece.objects.filter(id__in=[2, 3])  # Espece 2 ou 3 pour maladie 12
        else:
            especes = Espece.objects.filter(id=1)  # Espece 1 pour maladie 100

        espece = random.choice(especes)

        # Objectif de vaccination
        effectif_eligible = random.randint(5000, 20000)
        objectif = random.randint(1000, effectif_eligible)

        # Créer l'enregistrement
        objectif_vaccination = ObjectifVaccination.objects.create(
            campagne=campagne,
            effectif_eligible=effectif_eligible,
            objectif=objectif,
            espece=espece,
            maladie=maladie,
            region=region,
            departement=departement,
            commune=commune,
            user=None  # user_id est NULL
        )
        print(f"Objectif de vaccination ajouté: {espece} contre {maladie} pour {objectif} individus.")

# Fonction pour générer des chiffres de vaccination fictifs avec les ajustements
def create_fictitious_chiffres_vaccination(n=200):
    # Plages des ID
    communes = Commune.objects.filter(id__range=[1, 264])
    departements = Departement.objects.filter(id__range=[1, 50])
    # Mise à jour maladie_id pour être 12 ou 100
    maladies = Maladie.objects.filter(id__in=[12, 100])
    regions = Region.objects.filter(id__range=[1, 8])
    campagne = Campagne.objects.get(id=1)

    for _ in range(n):
        commune = random.choice(communes)
        departement = random.choice(departements)
        maladie = random.choice(maladies)  # maladie_id soit 12 soit 100
        region = random.choice(regions)

        # Sélection de l'espece en fonction de la maladie
        if maladie.id == 12:
            especes = Espece.objects.filter(id__in=[2, 3])  # Espece 2 ou 3 pour maladie 12
        else:
            especes = Espece.objects.filter(id=1)  # Espece 1 pour maladie 100

        espece = random.choice(especes)

        # Trouver l'objectif de vaccination existant pour la même campagne, maladie, espèce, région, etc.
        objectif_vaccination = ObjectifVaccination.objects.filter(
            campagne__id=1, maladie=maladie, espece=espece, region=region, departement=departement, commune=commune
        ).first()

        if objectif_vaccination:
            # Assurez-vous que le nombre de vaccinés ne dépasse pas l'objectif
            effectif_vacciné = random.randint(0, objectif_vaccination.objectif)
            effectif_marqué = random.randint(0, effectif_vacciné)

            # Date de vaccination aléatoire dans l'année écoulée
            date_vaccination = timezone.now() - timedelta(days=random.randint(0, 365))

            # Créer l'enregistrement
            ChiffreVaccination.objects.create(
                campagne=campagne,
                date_vaccination=date_vaccination,
                maladie=maladie,
                espece=espece,
                effectif_vacciné=effectif_vacciné,
                effectif_marqué=effectif_marqué,
                region=region,
                departement=departement,
                commune=commune,
                user=None,  # user_id est NULL
            )
            print(f"Chiffre de vaccination ajouté: {effectif_vacciné} vaccinés pour {maladie} le {date_vaccination.strftime('%Y-%m-%d')}.")

