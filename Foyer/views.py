from django.shortcuts import render, get_object_or_404, redirect
from reportlab.lib.pagesizes import landscape, A4
from django.db.models import Avg, F, ExpressionWrapper, fields
from datetime import timedelta
from reportlab.platypus import Spacer
import datetime
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import requests
from datetime import datetime
import folium
from collections import defaultdict
from openpyxl import Workbook
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from django.db.models import Count, Sum,Q
from django.db.models.functions import TruncMonth
from .models import Region, Departement, Maladie, Commune  # Assurez-vous d'importer vos modèles
import random  # Pour générer des couleurs aléatoires
from django.http import HttpResponse
from .models import Foyer
from .form import FoyerForm
from django.db.models import Count
import matplotlib.pyplot as plt
import io
import base64
from .formPeriode import PeriodeRapportForm
from io import BytesIO
from django.http import JsonResponse
from .models import Foyer, Maladie, Region, Departement, Commune, Laboratoire, TypeTestLabo
from Espece.models import Espece
from django.db.models import Sum
import pandas as pd
from .formExcel import FoyerImportForm
from datetime import datetime
from django.db import transaction
from django.core.exceptions import ValidationError
from django.contrib import messages
from rest_framework import viewsets
from .serializers import FoyerSerializer
from django.contrib.auth import authenticate, login as auth_login
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import user_passes_test
from data_initialization.decorators import group_required
from datetime import date
from reportlab.pdfgen import canvas
from .models import Foyer
import datetime
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
import plotly.express as px
import pandas as pd
import datetime
import io
import base64
import random
from collections import Counter
import matplotlib.pyplot as plt
from django.db.models import Count
from django.db.models.functions import TruncMonth
import math
from datetime import date


@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def foyer_list(request):
    #create_fictitious_foyers(num_entries=1000)
    print('request.user:::::::::::::::::::::')
    print(request.user)
    if (request.user.groups.filter(name='Administrateur Système').exists() or 
        request.user.groups.filter(name='Animateur de la Surveillance').exists() or 
        request.user.groups.filter(name='Directeur de la Santé Animale').exists()):
        foyers = Foyer.objects.all()
    elif request.user.groups.filter(name='Administrateur Régional').exists():
        region_id = request.session.get('region_id')
        if region_id is None:
            return HttpResponseForbidden("La région de l'utilisateur n'est pas définie.")
        foyers = Foyer.objects.filter(region_id=region_id)
    elif request.user.groups.filter(name='Administrateur Départemental').exists():
        departement_id = request.session.get('departement_id')
        if departement_id is None:
            return HttpResponseForbidden("Le département de l'utilisateur n'est pas défini.")
        foyers = Foyer.objects.filter(departement_id=departement_id)
    else:
        return HttpResponseForbidden("Vous n'avez pas la permission d'accéder à cette page.")
    
    context = {'foyers': foyers}
    return render(request, 'Foyer/foyer_list.html', context)



##create
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def foyer_create(request):
    ##process_kobo_data()
    messages = None
    
    if request.method == 'POST':
        form = FoyerForm(request.POST, request.FILES)

        if form.is_valid():
            errors = []
            cd = form.cleaned_data
            today = date.today()

            # 1. Vérification des dates
            if cd['date_rapportage'] and cd['date_rapportage'] > today:
                errors.append("❌ La date de rapportage ne peut pas être postérieure à aujourd’hui.")
            if cd['date_rapportage'] and cd['date_envoi_prelevement'] and cd['date_rapportage'] > cd['date_envoi_prelevement']:
                errors.append("❌ La date de rapportage ne peut pas être après l'envoi des prélèvements.")
            if cd['date_envoi_prelevement'] and cd['date_reception_prelevement'] and cd['date_envoi_prelevement'] > cd['date_reception_prelevement']:
                errors.append("❌ L'envoi des prélèvements ne peut pas être après la réception.")
            if cd['date_reception_prelevement'] and cd['date_resultat'] and cd['date_reception_prelevement'] > cd['date_resultat']:
                errors.append("❌ La réception des prélèvements ne peut pas être après la date des résultats.")

            # 2. Vérification effectifs et échantillons (si pas d’erreurs précédentes)
            if not errors:
                effectif = cd.get('effectif_troupeau') or 0

                # Échantillons
                if not (
                    (cd.get('nbre_echant_positif') or 0) <= (cd.get('nbre_echant_recu') or 0) and
                    (cd.get('nbre_echant_inexploitable') or 0) <= (cd.get('nbre_echant_recu') or 0) and
                    ((cd.get('nbre_echant_positif') or 0) + (cd.get('nbre_echant_inexploitable') or 0)) <= (cd.get('nbre_echant_recu') or 0)
                ):
                    errors.append("❌ Les échantillons reçus doivent couvrir les positifs et les inexploités.")

                # Sujets animaux
                total_sujets = sum([
                    cd.get('nbre_sujets_malade') or 0,
                    cd.get('nbre_sujets_morts') or 0,
                    cd.get('nbre_sujets_vaccines') or 0,
                    cd.get('nbre_sujets_traites') or 0,
                    cd.get('nbre_sujets_abattus') or 0,
                    cd.get('nbre_sujets_en_quarantaine') or 0
                ])

                if total_sujets > effectif:
                    errors.append("❌ Le total des sujets (malades, morts, vaccinés, etc.) ne doit pas dépasser l’effectif du troupeau.")

            # 3. Traitement final
            if errors:
                for error in errors:
                    form.add_error(None, error)
            else:
                foyer = form.save(commit=False)
                foyer.user = request.user
                foyer.save()
                return redirect('foyer_list')
    else:
        form = FoyerForm()


    return render(request, 'Foyer/foyer_form.html', {'form': form, 'messages': messages})

##"update"
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def foyer_update(request, pk):
    foyer = get_object_or_404(Foyer, pk=pk)
    if request.method == 'POST':
        form = FoyerForm(request.POST, instance=foyer, user=request.user, session=request.session)
        
        if form.is_valid():
            # Récupération des champs de date
            date_rapportage = form.cleaned_data.get('date_rapportage')
            date_envoi_prelevement = form.cleaned_data.get('date_envoi_prelevement')
            date_reception_prelevement = form.cleaned_data.get('date_reception_prelevement')
            date_resultat = form.cleaned_data.get('date_resultat')
            date_du_jour = date.today()

            # Initialiser une liste d'erreurs
            errors = []

            # Vérification des dates
            if date_rapportage and date_rapportage > date_du_jour:
                errors.append("La date de rapportage ne peut pas être postérieure à aujourd'hui.")
            if date_rapportage and date_envoi_prelevement and date_rapportage > date_envoi_prelevement:
                errors.append("La date de rapportage ne peut pas être postérieure à la date d'envoi des prélèvements.")
            if date_envoi_prelevement and date_reception_prelevement and date_envoi_prelevement > date_reception_prelevement:
                errors.append("La date d'envoi des prélèvements ne peut pas être postérieure à la date de réception des prélèvements.")
            if date_reception_prelevement and date_resultat and date_reception_prelevement > date_resultat:
                errors.append("La date de réception des prélèvements ne peut pas être postérieure à la date des résultats.")

            # Vérifications des quantités
            if not errors:
                effectif = form.cleaned_data.get('effectif_troupeau') or 0
                nbre_sujets_malade = form.cleaned_data.get('nbre_sujets_malade') or 0
                nbre_sujets_morts = form.cleaned_data.get('nbre_sujets_morts') or 0
                nbre_sujets_vaccines = form.cleaned_data.get('nbre_sujets_vaccines') or 0
                nbre_sujets_abattus = form.cleaned_data.get('nbre_sujets_abattus') or 0
                nbre_sujets_traites = form.cleaned_data.get('nbre_sujets_traites') or 0
                nbre_sujets_quarantaines = form.cleaned_data.get('nbre_sujets_quarantaine') or 0
                nbre_echant_recu = form.cleaned_data.get('nbre_echant_recu') or 0
                nbre_echant_positif = form.cleaned_data.get('nbre_echant_positif') or 0
                nbre_echant_inexploitable = form.cleaned_data.get('nbre_echant_inexploitable') or 0

                # Vérification des contraintes sur les échantillons
                if not (
                    nbre_echant_positif <= nbre_echant_recu and
                    nbre_echant_inexploitable <= nbre_echant_recu and
                    nbre_echant_recu >= (nbre_echant_positif + nbre_echant_inexploitable)
                ):
                    errors.append("Erreur : le nombre total d'échantillons reçus doit être suffisant pour chaque catégorie d'échantillons. "
                                  "Le nombre d'échantillons positifs et inexploités doit être inférieur ou égal au nombre total d'échantillons reçus. "
                                  "De plus, la somme des échantillons positifs et inexploités ne doit pas dépasser le nombre d'échantillons reçus.")

                # Vérification des contraintes sur les sujets
                if not (
                    nbre_sujets_malade <= effectif and
                    nbre_sujets_morts <= effectif and
                    nbre_sujets_vaccines <= effectif and
                    nbre_sujets_traites <= effectif and
                    nbre_sujets_abattus <= effectif and
                    nbre_sujets_quarantaines <= effectif and
                    effectif >= (nbre_sujets_vaccines + nbre_sujets_traites + nbre_sujets_abattus + nbre_sujets_quarantaines) and
                    effectif >= (nbre_sujets_malade + nbre_sujets_morts)
                ):
                    errors.append("Erreur : l'effectif total du troupeau doit être suffisant pour chaque catégorie de sujets. "
                                  "Le nombre de sujets malades, morts, vaccinés, traités, abattus, et en quarantaine doit être inférieur ou égal à l'effectif total. "
                                  "De plus, la somme des sujets vaccinés, traités, abattus et en quarantaine ainsi que celle des sujets malades et morts "
                                  "ne doivent pas dépasser l'effectif total.")

            # Afficher les erreurs s'il y en a
            if errors:
                for error in errors:
                    form.add_error(None, error)
            else:
                # Si toutes les validations passent, on sauvegarde le formulaire
                sauvegarde = form.save(commit=False)
                sauvegarde.user = request.user
                sauvegarde.save()
                return redirect('foyer_list')
        
    else:
        form = FoyerForm(instance=foyer, user=request.user, session=request.session)

    if form.errors:
        form.add_error(None, "Veuillez corriger les erreurs ci-dessus.")

    return render(request, 'Foyer/foyer_form.html', {'form': form, 'foyer': foyer})

###delete
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def foyer_delete(request, pk):
    foyer = get_object_or_404(Foyer, pk=pk)
    if request.method == 'POST':
        foyer.delete()
        return redirect('foyer_list')
    return render(request, 'Foyer/foyer_confirm_delete.html', {'foyer': foyer})

# Filtrage dynamique
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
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
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def get_communes(request):
    departement_id = request.session.get('departement_id')
    if not departement_id:
      departement_id = request.GET.get('departement_id')
    communes = Commune.objects.filter(DepartementID_id=departement_id).values('id', 'Nom')
    return JsonResponse(list(communes), safe=False)

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def get_maladie_type(request):
    maladie_id = request.GET.get('maladie_id')  # Récupérer le paramètre depuis la requête
    try:
        maladie = Maladie.objects.get(id=maladie_id)
        data = {'Maladie': maladie.Maladie}  # Assurez-vous que 'Type' est bien le champ correct
        return JsonResponse(data)
    except Maladie.DoesNotExist:
        return JsonResponse({'error': 'Maladie non trouvée'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)  # Gestion des autres exceptions


def get_maladies(request):
    espece_id = request.GET.get('espece_id')
    if espece_id:
        # Filtrer les maladies liées à l'espèce spécifique
        maladies = Maladie.objects.filter(espece__id=espece_id).values('id', 'Maladie')
        return JsonResponse(list(maladies), safe=False)
    else:
        # Retourner une réponse vide si aucun espece_id n'est fourni
        return JsonResponse([], safe=False)

####importation fichier excel
def convert_date(date_str):
    if isinstance(date_str, str):
        try:
            return datetime.strptime(date_str, '%d/%m/%Y').date()
        except ValueError:
            return None  # Retourne None si la date ne peut pas être convertie
    return None  # Retourne None si date_str n'est pas une chaîne de caractères



##import excel
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def import_foyer_data(request):
    errors = []
    espece = None

    expected_columns = {
        'maladie', 'region', 'departement', 'commune', 'laboratoire', 'type_test_labo',
        'date_rapportage', 'localite', 'lieu_suspicion', 'nom_lieu_suspicion', 'longitude',
        'latitude', 'effectif_troupeau', 'nbre_sujets_malade', 'nbre_sujets_morts',
        'nbre_sujets_traites', 'nbre_sujets_vaccines', 'nbre_sujets_en_quarantaine',
        'nbre_sujets_abattus', 'nbre_humains_atteints', 'mesure_controle', 'prelevement_envoye',
        'date_envoi_prelevement', 'nature_prelevement', 'nbre_echantillon_prev', 'vaccinations_recentes',
        'maladie_vaccination', 'date_vaccination', 'resultat_laboratoire',
        'date_reception_prelevement', 'date_resultat', 'nbre_echant_recu', 'nbre_echant_positif',
        'nbre_echant_inexploitable', 'recommandations_suivi'
    }

    if request.method == 'POST':
        form = FoyerImportForm(request.POST, request.FILES)
        if form.is_valid():
            excel_file = request.FILES['file']
            df = pd.read_excel(excel_file)
            
            df = df.fillna('')

            actual_columns = set(df.columns)
            missing_columns = expected_columns - actual_columns
            extra_columns = actual_columns - expected_columns

            if missing_columns or extra_columns:
                errors.append("Le fichier Excel ne respecte pas la nomenclature des colonnes attendues.")
                if missing_columns:
                    errors.append(f"Colonnes manquantes : {', '.join(missing_columns)}")
                if extra_columns:
                    errors.append(f"Colonnes supplémentaires : {', '.join(extra_columns)}")
                return render(request, 'Foyer/import_foyer_data.html', {'form': form, 'errors': errors})

            for idx, row in df.iterrows():
                try:
                    with transaction.atomic():
                        maladie = None
                        region = None
                        departement = None
                        commune = None
                        laboratoire = None
                        type_test_labo = None
                        # Vérification ou création de l'espèce
                        if row.get('espece'):
                            espece, _ = Espece.objects.get_or_create(
                                Espece=row.get('espece')
                            )

                        # Vérification ou création de la maladie
                        if row.get('maladie'):
                            maladie, _ = Maladie.objects.get_or_create(
                                Maladie=row.get('maladie'),
                                Espece=espece  # Liez l'espèce à la maladie
                            )
                            
                        if row.get('region'):
                            region, _ = Region.objects.get_or_create(
                                Nom=row.get('region')
                            )
                            
                        if row.get('departement'):
                            departement, _ = Departement.objects.get_or_create(
                                Nom=row.get('departement'),
                                Region=region
                            )
                            
                        if row.get('commune'):
                            commune, _ = Commune.objects.get_or_create(
                                Nom=row.get('commune'),
                                DepartementID=departement
                            )
                            
                        if row.get('laboratoire'):
                            laboratoire, _ = Laboratoire.objects.get_or_create(
                                laboratoire=row.get('laboratoire')
                            )
                            
                        if row.get('type_test_labo'):
                            type_test_labo, _ = TypeTestLabo.objects.get_or_create(
                                test=row.get('type_test_labo')
                            )

                        def safe_int(val):
                            return int(val) if val != '' else 0

                        def safe_str(val):
                            return str(val) if val != '' else ''

                        def safe_date(val):
                            try:
                                return pd.to_datetime(val).date() if val != '' else None
                            except ValueError:
                                return None

                        # Vérifier si vaccinations_recentes est vide ou égal à "Non"
                        if row.get('vaccinations_recentes') in ['', 'Non']:
                            maladie_vaccination = ''
                            date_vaccination = None
                        else:
                            maladie_vaccination = maladie
                            date_vaccination = safe_date(row.get('date_vaccination'))

                        foyer_data = {
                            'date_rapportage': safe_date(row.get('date_rapportage')),
                            'maladie': maladie,
                            'region': region,
                            'departement': departement,
                            'commune': commune,
                            'localite': safe_str(row.get('localite')),
                            'lieu_suspicion': safe_str(row.get('lieu_suspicion')),
                            'nom_lieu_suspicion': safe_str(row.get('nom_lieu_suspicion')),
                            'longitude': safe_str(row.get('longitude')),
                            'latitude': safe_str(row.get('latitude')),
                            'effectif_troupeau': safe_int(row.get('effectif_troupeau')),
                            'nbre_sujets_malade': safe_int(row.get('nbre_sujets_malade')),
                            'nbre_sujets_morts': safe_int(row.get('nbre_sujets_morts')),
                            'nbre_sujets_traites': safe_int(row.get('nbre_sujets_traites')),
                            'nbre_sujets_vaccines': safe_int(row.get('nbre_sujets_vaccines')),
                            'nbre_sujets_en_quarantaine': safe_int(row.get('nbre_sujets_en_quarantaine')),
                            'nbre_sujets_abattus': safe_int(row.get('nbre_sujets_abattus')),
                            'nbre_humains_atteints': safe_int(row.get('nbre_humains_atteints')),
                            'mesure_controle': safe_str(row.get('mesure_controle')).split(','),
                            'prelevement_envoye': safe_str(row.get('prelevement_envoye')),
                            'date_envoi_prelevement': safe_date(row.get('date_envoi_prelevement')),
                            'nature_prelevement': safe_str(row.get('nature_prelevement')).split(','),
                            'nbre_echantillon_prev': safe_int(row.get('nbre_echantillon_prev')),
                            'vaccinations_recentes': safe_str(row.get('vaccinations_recentes')),
                            'maladie_vaccination': maladie_vaccination,
                            'date_vaccination': date_vaccination,
                            'resultat_laboratoire': safe_str(row.get('resultat_laboratoire')),
                            'date_reception_prelevement': safe_date(row.get('date_reception_prelevement')),
                            'date_resultat': safe_date(row.get('date_resultat')),
                            'nbre_echant_recu': safe_int(row.get('nbre_echant_recu')),
                            'nbre_echant_positif': safe_int(row.get('nbre_echant_positif')),
                            'nbre_echant_inexploitable': safe_int(row.get('nbre_echant_inexploitable')),
                            'laboratoire': laboratoire,
                            'type_test_labo': type_test_labo,
                            'recommandations_suivi': safe_str(row.get('recommandations_suivi')),
                        }

                        foyer_data = {k: v for k, v in foyer_data.items() if v is not None and v != ''}

                        Foyer.objects.create(**foyer_data)

                except (ValidationError, ValueError, TypeError) as e:
                    errors.append(f"Erreur lors de l'importation de la ligne {idx + 1}: {e}")
                    continue

            if not errors:
                messages.success(request, "Les données ont été importées avec succès.")

            return render(request, 'Foyer/import_foyer_data.html', {'form': form, 'errors': errors})
    
    else:
        form = FoyerImportForm()
    
    return render(request, 'Foyer/import_foyer_data.html', {'form': form, 'errors': errors})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def detail_foyer(request, pk):
    foyer = get_object_or_404(Foyer, pk=pk)  # Récupère l'enregistrement Foyer avec la clé primaire (pk)

    context = {
        'foyer': foyer,
    }
    return render(request, 'Foyer/foyer_detail.html', context) 





########################################################################
#                      Bulletin 
######################################################################""
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def generer_bulletin(request):
    form = PeriodeRapportForm(request.POST or None)
    foyers = None
    start_date = None
    end_date = None
    error_message = None
    data = None

    if request.method == 'POST' and form.is_valid():
        periode_type = form.cleaned_data['periode_type']
        annee = int(form.cleaned_data['annee'])
        today = date.today()
        region_id = request.session.get('region_id')
        departement_id = request.session.get('departement_id')
        RegionNom = None
        DepartementNom = None

        if periode_type == 'Hebdomadaire' and form.cleaned_data['semaine']:
            semaine_num = form.cleaned_data['semaine']
            start_date = datetime.strptime(f'{annee}-W{semaine_num}-1', "%Y-W%U-%w").date()
            end_date = start_date + timedelta(days=6)
            if end_date > today:
                end_date = today
            if not region_id or (not region_id and not departement_id):
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date))
            elif region_id and not departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id)
            elif region_id and departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id, departement=departement_id)

        elif periode_type == 'Mensuel' and form.cleaned_data['mois']:
            mois_num = int(form.cleaned_data['mois'])
            start_date = date(annee, mois_num, 1)
            end_date = (start_date + timedelta(days=31)).replace(day=1) - timedelta(days=1)
            if end_date > today:
                end_date = today
            if not region_id or (not region_id and not departement_id):
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date))
            elif region_id and not departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id)
            elif region_id and departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id, departement=departement_id)

        elif periode_type == 'Trimestriel' and form.cleaned_data['trimestre']:
            trimestre_num = int(form.cleaned_data['trimestre'])

            if trimestre_num == 1:
                start_date = date(annee, 1, 1)
                end_date = date(annee, 3, 31)
            elif trimestre_num == 2:
                start_date = date(annee, 4, 1)
                end_date = date(annee, 6, 30)
            elif trimestre_num == 3:
                start_date = date(annee, 7, 1)
                end_date = date(annee, 9, 30)
            elif trimestre_num == 4:
                start_date = date(annee, 10, 1)
                end_date = date(annee, 12, 31)
            
            if end_date > today:
                end_date = today

            if not region_id or (not region_id and not departement_id):
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date))
            elif region_id and not departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id)
            elif region_id and departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id, departement=departement_id)

        elif periode_type == 'Semestriel' and form.cleaned_data['semestre']:
            semestre_num = int(form.cleaned_data['semestre'])

            if semestre_num == 1:
                start_date = date(annee, 1, 1)
                end_date = date(annee, 6, 30)
            elif semestre_num == 2:
                start_date = date(annee, 7, 1)
                end_date = date(annee, 12, 31)
            
            if end_date > today:
                end_date = today

            if not region_id or (not region_id and not departement_id):
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date))
            elif region_id and not departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id)
            elif region_id and departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id, departement=departement_id)

        elif periode_type == 'Annuel':
            start_date = date(annee, 1, 1)
            end_date = date(annee, 12, 31)
            if end_date > today:
                end_date = today
            if not region_id or (not region_id and not departement_id):
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date))
            elif region_id and not departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id)
            elif region_id and departement_id:
                foyers = Foyer.objects.filter(date_rapportage__range=(start_date, end_date), region=region_id, departement=departement_id)

        if start_date is None or end_date is None or start_date > today:
            error_message = "Erreur : Veuillez sélectionner une période valide."

        if error_message is None:
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="bulletin_{periode_type}_{start_date.strftime("%Y%m%d")}_{end_date.strftime("%Y%m%d")}.pdf"'

            buffer = BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
            styles = getSampleStyleSheet()
            content = []

            # En-tête
            header = Paragraph("REPUBLIQUE DU TCHAD<br/>UNITE –TRAVAIL – PROGRES<br/>----------", styles['Title'])
            ministere = Paragraph("MINISTERE DE L’ELEVAGE ET DE LA PRODUCTION ANIMALE<br/>-----------", styles['Title'])
            direction = Paragraph("DIRECTION GENERALE DES SERVICES VETERINAIRES", styles['Title'])
            content.extend([header, ministere, direction, Paragraph("<br/><br/>", styles['Normal'])])

            # Titre du rapport
            if not region_id or (not region_id and not departement_id):
                rapport_title = Paragraph(f"Rapport {periode_type} sur la situation zoosanitaire nationale", styles['Title'])
            elif region_id and not departement_id:
                RegionNom = Region.objects.filter(id=region_id).values('id', 'Nom')[0]['Nom']
                rapport_title = Paragraph(f"Rapport {periode_type} sur la situation zoosanitaire de la region de {RegionNom}", styles['Title'])
            elif region_id and departement_id:
                DepartementNom = Departement.objects.filter(id=departement_id).values('id', 'Nom')[0]['Nom']
                rapport_title = Paragraph(f"Rapport {periode_type} sur la situation zoosanitaire du departement de {DepartementNom}", styles['Title'])
            
            content.append(rapport_title)

            # Description période
            periode_info = Paragraph(f"Durant la période du {start_date.strftime('%d/%m/%Y')} au {end_date.strftime('%d/%m/%Y')}, dans le cadre des activités du REPIMAT et au titre de la surveillance passive, les délégués en charge de l’Elevage et des Productions animales ont rapporté des cas de suspicion de :", styles['Normal'])
            content.append(periode_info)

            # Liste des maladies
            maladies = foyers.values_list('maladie__Maladie', flat=True).distinct() if foyers else []
            if maladies:
                maladie_list = Paragraph("<br/>" + "<br/> ".join(["-> " + maladie for maladie in maladies]), styles['Normal'])
                content.append(maladie_list)

            # Statistiques foyers
            foyers_filteredOUI = foyers.filter(resultat_laboratoire='OUI')
            total_foyers = foyers_filteredOUI.count() if foyers_filteredOUI else 0
            foyers_filteredNON = foyers.filter(resultat_laboratoire='NON')
            total_foyersNON = foyers_filteredNON.count() if foyers_filteredNON else 0

            total_info = Paragraph(
                f"<br/><b><font color='red'>Au total, {total_foyers} foyers de maladies avec résultat labo </font></b>"
                f"<b><font color='red'>et {total_foyersNON} foyers de maladies sans résultat.</font></b>",
                styles['Normal']
            )
            content.append(total_info)
            content.append(Paragraph("<br/><br/>", styles['Normal']))

            # Tableau statistiques
            stats_data = [["Maladie", "Nbre Foyers", "Sensibles", "Malades", "Morts", "Vaccinés", "Traités", "Taux Attaque (%)", "Taux Létalité (%)"]]
            maladies_stats = foyers.values('maladie__Maladie').annotate(
                foyers_count=Count('id'),
                sensibles=Sum('effectif_troupeau'),
                malades=Sum('nbre_sujets_malade'),
                morts=Sum('nbre_sujets_morts'),
                vaccines=Sum('nbre_sujets_vaccines'),
                traites=Sum('nbre_sujets_traites')
            )

            for entry in maladies_stats:
                attaque = (entry['malades'] or 0) / (entry['sensibles'] or 1) * 100
                letalite = (entry['morts'] or 0) / (entry['malades'] or 1) * 100
                stats_data.append([
                    Paragraph(entry['maladie__Maladie'], styles['Normal']),
                    Paragraph(str(entry['foyers_count']), styles['Normal']),
                    Paragraph(str(entry['sensibles'] or 0), styles['Normal']),
                    Paragraph(str(entry['malades'] or 0), styles['Normal']),
                    Paragraph(str(entry['morts'] or 0), styles['Normal']),
                    Paragraph(str(entry['vaccines'] or 0), styles['Normal']),
                    Paragraph(str(entry['traites'] or 0), styles['Normal']),
                    Paragraph(f"{attaque:.1f}", styles['Normal']),
                    Paragraph(f"{letalite:.1f}", styles['Normal']),
                ])

            table_stats = Table(stats_data, colWidths=[90]*9)
            table_stats.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.grey),
                ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('GRID', (0,0), (-1,-1), 1, colors.black),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('BACKGROUND', (0,1), (-1,-1), colors.lightgrey),
                ('FONTSIZE', (0,0), (-1,-1), 7),
            ]))
            content.append(Paragraph("<br/><b>1. Statistiques par maladie :</b><br/><br/>", styles['Normal']))
            content.append(table_stats)
            content.append(Paragraph("<br/><br/>", styles['Normal']))

            # Tableau résultats labo
            labo_data = [["Maladie", "Date_resultat","Nature prelev","Ech reçus", "Positifs", "Non conformes","Commentaire","Labo", "service_labo","Type test"]]
            labo_stats = foyers.filter(prelevement_envoye='OUI').values(
                'maladie__Maladie',
                'date_resultat',
                'recommandations_suivi',
                'service_labo',
                'laboratoire__laboratoire',
                'type_test_labo__test',
                'nbre_echant_recu',
                'nbre_echant_positif',
                'nbre_echant_nonconforme',
                'nature_prelevement'
            )

            for e in labo_stats:
             labo_data.append([
        Paragraph(e.get('maladie__Maladie', '-') or "-", styles['Normal']),
        Paragraph(e.get('date_resultat').strftime('%d/%m/%Y') if e.get('date_resultat') else "-", styles['Normal']),
        Paragraph(e.get('nature_prelevement', '-') or "-", styles['Normal']),
        Paragraph(str(e.get('nbre_echant_recu') or 0), styles['Normal']),
        Paragraph(str(e.get('nbre_echant_positif') or 0), styles['Normal']),
        Paragraph(str(e.get('nbre_echant_nonconforme') or 0), styles['Normal']),
        Paragraph(str(e.get('nbre_echant_inexploitable') or 0), styles['Normal']),
        Paragraph(e.get('recommandations_suivi', '-') or "-", styles['Normal']),
        Paragraph(e.get('laboratoire__laboratoire', '-') or "-", styles['Normal']),
        Paragraph(e.get('service_labo', '-') or "-", styles['Normal']),
        Paragraph(e.get('type_test_labo__test', '-') or "-", styles['Normal']),
    ])

            table_labo = Table(labo_data, colWidths=[80]*9)
            table_labo.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.darkblue),
                ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('GRID', (0,0), (-1,-1), 1, colors.black),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('BACKGROUND', (0,1), (-1,-1), colors.whitesmoke),
                ('FONTSIZE', (0,0), (-1,-1), 7),
            ]))
            content.append(Paragraph("<br/><b>2. Résultats des laboratoires :</b><br/><br/>", styles['Normal']))
            
            nb_total = foyers.count()
            nb_sans_resultat = foyers.filter(resultat_laboratoire='NON', prelevement_envoye='OUI').count()
            nb_sans_recommandation = foyers.filter(recommandations_suivi__isnull=True).count()
            content.append(Paragraph(
                f"<b><font color='orange'>Complétude : </font></b> "
                f"{nb_sans_resultat} foyers ont des prélèvements envoyés mais sans résultats de labo.<br/>"
                f"{nb_sans_recommandation} foyers sans recommandations de suivi renseignées.",
                styles['Normal']
            ))
            content.append(Paragraph("<br/><br/><br/>", styles['Normal']))
            content.append(table_labo)
            content.append(Spacer(1, 12))

            # Tableau récapitulatif
            content.append(Paragraph("<br/><b>3.Situation par localité :</b><br/><br/>", styles['Normal']))
         
            if foyers is not None:
                if not region_id or (not region_id and not departement_id):
                    data = [["Régions","Localisations","Maladies", "Sensibles", "Malades", "Morts","Vaccinés","Traités","Quarantaines", "Abattus","Mesures prises","Resultat Labo","Com. Labo"]]
                    for foyer in foyers:
                        data.append([
                            Paragraph(foyer.region.Nom, styles['Normal']),
                            Paragraph(f"{foyer.localite} ({foyer.lieu_suspicion})", styles['Normal']),
                            Paragraph(foyer.maladie.Maladie, styles['Normal']),
                            Paragraph(str(foyer.effectif_troupeau), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_malade), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_morts), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_vaccines), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_traites), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_en_quarantaine), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_abattus), styles['Normal']),
                            Paragraph(", ".join(foyer.mesure_controle), styles['Normal']),
                            Paragraph(str(foyer.resultat_laboratoire), styles['Normal']),
                            Paragraph(str(foyer.recommandations_suivi), styles['Normal'])
                        ])
                elif region_id and not departement_id:
                    data = [["Départements","Localisations","Maladies", "Sensibles", "Malades", "Morts","Vaccinés","Traités","Quarantaines", "Abattus","Mesures prises","Resultat Labo","Com.Labo"]]
                    for foyer in foyers:
                        data.append([
                            Paragraph(foyer.departement.Nom, styles['Normal']),
                            Paragraph(f"{foyer.localite} ({foyer.lieu_suspicion})", styles['Normal']),
                            Paragraph(foyer.maladie.Maladie, styles['Normal']),
                            Paragraph(str(foyer.effectif_troupeau), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_malade), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_morts), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_vaccines), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_traites), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_en_quarantaine), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_abattus), styles['Normal']),
                            Paragraph(", ".join(foyer.mesure_controle), styles['Normal']),
                            Paragraph(str(foyer.resultat_laboratoire), styles['Normal']),
                            Paragraph(str(foyer.recommandations_suivi), styles['Normal'])
                        ])
                elif region_id and departement_id:
                    data = [["Communes","Localisations","Maladies", "Sensibles", "Malades", "Morts","Vaccinés","Traités","Quarantaines", "Abattus","Mesures prises","Resultat Labo","Com.Labo"]]
                    for foyer in foyers:
                        data.append([
                            Paragraph(foyer.commune.Nom(), styles['Normal']),
                            Paragraph(f"{foyer.localite} ({foyer.lieu_suspicion})", styles['Normal']),
                            Paragraph(foyer.maladie.Maladie, styles['Normal']),
                            Paragraph(str(foyer.effectif_troupeau), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_malade), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_morts), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_vaccines), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_traites), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_en_quarantaine), styles['Normal']),
                            Paragraph(str(foyer.nbre_sujets_abattus), styles['Normal']),
                            Paragraph(", ".join(foyer.mesure_controle), styles['Normal']),
                            Paragraph(str(foyer.resultat_laboratoire), styles['Normal']),
                            Paragraph(str(foyer.recommandations_suivi), styles['Normal'])
                        ])

            table = Table(data, colWidths=[60, 60, 80, 80, 50, 50, 50, 50, 50, 50, 60, 100,80])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.grey),
                ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
                ('ALIGN', (0,0), (-1,-1), 'CENTER'),
                ('GRID', (0,0), (-1,-1), 1, colors.black),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('BACKGROUND', (0,1), (-1,-1), colors.beige),
                ('FONTSIZE', (0,0), (-1,-1), 8),
            ]))
            content.append(table)

            # Génération finale du PDF
            doc.build(content)
            pdf = buffer.getvalue()
            buffer.close()
            response.write(pdf)
            return response

    return render(request, 'Foyer/bulletin.html', {
        'form': form,
        'error_message': error_message
    })

#dashbord

def get_filtre_session(region_id, departement_id):
    filtres = Q()
    if region_id:
        filtres &= Q(region_id=region_id)
    if departement_id:
        filtres &= Q(departement_id=departement_id)
    if region_id and departement_id:
        filtres &= Q(departement_id=departement_id,region=region_id)
    return filtres

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def dashboardFoyer(request):
    # Initialisation des variables
    region_session = request.session.get('region_id')
    departement_session = request.session.get('departement_id')
    filtres = get_filtre_session(region_session, departement_session) if region_session or departement_session else Q()
    foyers = Foyer.objects.filter(filtres)  # Charger toutes les données par défaut
    start_date = None
    end_date = None
    error_message = None
    maladieSelectione = 0
    regionSelectione = 0
    region_session_id = region_session

    # Initialiser le formulaire
    form = PeriodeRapportForm(request.POST or None, region_session=region_session_id)
    
    # Appliquer les filtres si le formulaire est soumis
    if request.method == 'POST' and form.is_valid():
        periode_type = form.cleaned_data['periode_type']
        annee = int(form.cleaned_data['annee'])
        maladieSelectione = form.cleaned_data['maladie']
        regionSelectione = form.cleaned_data['region']
        if maladieSelectione is None:
            maladieSelectione = 0
        if regionSelectione is None:
            regionSelectione = 0
        today = date.today()

        # Calcul des dates de début et de fin en fonction de la période choisie
        start_date, end_date = calculate_date_range(periode_type, annee, form, today)

        # Filtrage des foyers
        foyers = apply_filters(foyers, start_date, end_date, maladieSelectione, regionSelectione)

    # Générer les graphiques
    if foyers.exists():
        chart_data = generate_foyers_by_commune_chart(foyers)
        chart_data2 = generate_foyers_by_maladie_chart(foyers)
        chart_data3 = generate_monthly_trend_chart(foyers)
        chart_data4 = generate_histogram_by_month_chart(foyers)
        chart_data5 = generate_foyer_per_departement(foyers)
        char_region_radar = generate_foyers_by_region_radar_chart(foyers)
        char_region_donut_chart = generate_foyers_by_region_donut_chart(foyers)
        char_depart_stacked = generate_foyer_per_departement_stacked_area_chart(foyers)
    else:
        char_depart_stacked = char_region_donut_chart = char_region_radar = chart_data = chart_data2 = chart_data3 = chart_data4 = chart_data5 = None

    maladie_summary = generate_maladie_summary_table(foyers)
    maladie_summary_commune = generate_maladie_summary_commune(foyers)
    total_foyers = foyers.count()
    nbre_kbt = foyers.filter(chiffre_kbt=True).count()
    nbre_foyer_prev = foyers.filter(prelevement_envoye='OUI').count()
    nbre_foyer_resultat = foyers.filter(resultat_laboratoire='OUI').count()
    total_troupeau = foyers.aggregate(Sum('effectif_troupeau'))['effectif_troupeau__sum'] or 0
    total_malades = foyers.aggregate(Sum('nbre_sujets_malade'))['nbre_sujets_malade__sum'] or 0
    total_morts = foyers.aggregate(Sum('nbre_sujets_morts'))['nbre_sujets_morts__sum'] or 0
    total_traite = foyers.aggregate(Sum('nbre_sujets_traites'))['nbre_sujets_traites__sum'] or 0

    if total_foyers > 0:
        TauxKBT = math.ceil((nbre_kbt / total_foyers) * 100)
        TauxPrev = math.ceil((nbre_foyer_prev / total_foyers) * 100)
        TauxResultat = math.ceil((nbre_foyer_resultat / total_foyers) * 100)
    else:
        TauxKBT = TauxPrev = TauxResultat = 0

    # Calcul des taux
    taux_letalite = (total_morts / total_malades) * 100 if total_malades > 0 else 0
    taux_morbidite = (total_malades / total_troupeau) * 100 if total_troupeau > 0 else 0
    taux_mortalite = (total_morts / total_troupeau) * 100 if total_troupeau > 0 else 0

    # Données pour le graphique
    labels = ['Létalité', 'Morbidité', 'Mortalité']
    values = [taux_letalite, taux_morbidite, taux_mortalite]

    # Création du graphique à barres
    plt.figure(figsize=(6.5, 4))
    plt.bar(labels, values, color=['red', 'blue', 'green'])
    plt.xlabel('Taux')
    plt.ylabel('Pourcentage')
    plt.title('Situation épidémiologique de la maladie')
    plt.ylim(0, 100)

    # Ajouter des étiquettes de valeur au-dessus des barres
    for i, value in enumerate(values):
        plt.text(i, value + 1, f'{value:.2f}%', ha='center')

    # Sauvegarder le graphique dans un objet BytesIO
    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)

    # Encoder l'image en chaîne base64
    Graph_taux = base64.b64encode(buf.read()).decode('utf-8')

    # Fermer le buffer
    buf.close()
    
    # Calcul du délai moyen d'acheminement des prélèvements
    foyers_with_delivery_dates = foyers.filter(date_envoi_prelevement__isnull=False, date_reception_prelevement__isnull=False)
    average_delivery_delay = foyers_with_delivery_dates.annotate(
        delivery_delay=ExpressionWrapper(F('date_reception_prelevement') - F('date_envoi_prelevement'), output_field=fields.DurationField())
    ).aggregate(Avg('delivery_delay'))['delivery_delay__avg'] or timedelta(0)

    # Calcul du délai moyen de rendu de résultat
    foyers_with_result_dates = foyers.filter(date_reception_prelevement__isnull=False, date_resultat__isnull=False)
    average_result_delay = foyers_with_result_dates.annotate(
        result_delay=ExpressionWrapper(F('date_resultat') - F('date_reception_prelevement'), output_field=fields.DurationField())
    ).aggregate(Avg('result_delay'))['result_delay__avg'] or timedelta(0)

    # Affichage des résultats en français
    average_delivery_delay = f"{average_delivery_delay.days} jours et {average_delivery_delay.seconds // 3600} heures"
    average_result_delay = f"{average_result_delay.days} jours et {average_result_delay.seconds // 3600} heures"
    
    region = Region.objects.filter(id=region_session)
    map_html = generer_carte_foyers(foyers)
    resultats = calcul_indicateurs_foyers(foyers)
    context = {
        'form': form,
        'foyers': foyers,
        'map_html':map_html,
        'resultats':resultats,
        'Graph_taux': Graph_taux,
        'chart_data': chart_data,
        'chart_data2': chart_data2,
        'chart_data3': chart_data3,
        'chart_data4': chart_data4,
        'chart_data5': chart_data5,
        'char_region_radar': char_region_radar,
        'char_region_donut_chart': char_region_donut_chart,
        'char_depart_stacked': char_depart_stacked,
        'maladie_summary': maladie_summary,
        'maladie_summary_commune': maladie_summary_commune,
        'total_foyers': total_foyers,
        'total_malades': total_malades,
        'total_morts': total_morts,
        'total_traite': total_traite,
        'nbre_foyer_resultat': nbre_foyer_resultat,
        'average_delivery_delay': average_delivery_delay,
        'average_result_delay': average_result_delay,
        'TauxKBT': TauxKBT,
        'TauxPrev': TauxPrev,
        'taux_letalite': taux_letalite,
        'taux_morbidite': taux_morbidite,
        'taux_mortalite': taux_mortalite,
        'TauxResultat': TauxResultat,
        'maladieSelectione': maladieSelectione,
        'regionSelectione': regionSelectione,
        'error_message': error_message,
        'region_session': region_session,
        'region': region
    }
    return render(request, 'Foyer/dashbordFoyer.html', context)

def calculate_date_range(periode_type, annee, form, today):
    # Détermine les dates de début et de fin en fonction du type de période
    start_date, end_date = None, None
    
    if periode_type == 'Hebdomadaire' and form.cleaned_data.get('semaine'):
        semaine_num = form.cleaned_data['semaine']
        start_date = datetime.strptime(f'{annee}-W{semaine_num}-1', "%Y-W%U-%w").date()
        end_date = start_date + timedelta(days=6)
    
    elif periode_type == 'Mensuel' and form.cleaned_data.get('mois'):
        mois_num = int(form.cleaned_data['mois'])
        start_date = date(annee, mois_num, 1)
        end_date = (start_date + timedelta(days=31)).replace(day=1) - timedelta(days=1)
    
    elif periode_type == 'Trimestriel' and form.cleaned_data.get('trimestre'):
        trimestre_num = int(form.cleaned_data['trimestre'])
        start_date, end_date = get_quarter_dates(annee, trimestre_num)
    
    elif periode_type == 'Semestriel' and form.cleaned_data.get('semestre'):
        semestre_num = int(form.cleaned_data['semestre'])
        start_date, end_date = get_semester_dates(annee, semestre_num)
    
    elif periode_type == 'Annuel':
        start_date = date(annee, 1, 1)
        end_date = date(annee, 12, 31)
    
    if end_date:
        end_date = min(end_date, today)
    
    return start_date, end_date

def apply_filters(foyers, start_date, end_date, maladie, region):
    # Applique les filtres sur les foyers
    filters = {'date_rapportage__range': (start_date, end_date)}
    if maladie:
        filters['maladie'] = maladie
    if region:
        filters['region'] = region
    return foyers.filter(**filters)

def generate_foyers_by_region_chart(foyers):
    # Génère un graphique du nombre de foyers par région
    foyers_by_region = foyers.values('region').annotate(count=Count('id'))
    region_names = [Region.objects.get(id=foyer['region']).Region for foyer in foyers_by_region]
    counts = [foyer['count'] for foyer in foyers_by_region]

    fig, ax = plt.subplots()
    ax.bar(region_names, counts, color='skyblue')
    ax.set_xlabel("Région")
    ax.set_ylabel("Nombre de foyers")
    ax.set_title("Nombre de foyers par région")
    plt.xticks(rotation=45)
    return convert_plot_to_base64(fig)



def generate_foyer_per_departement(foyers):
    # Génère un graphique du nombre de foyers par maladie et par département
    foyers_by_departement = foyers.values('departement', 'maladie').annotate(count=Count('id'))
    
    # Préparer les données pour le graphique
    departement_names = [Departement.objects.get(id=foyer['departement']).Nom for foyer in foyers_by_departement]
    maladie_names = [Maladie.objects.get(id=foyer['maladie']).Maladie for foyer in foyers_by_departement]
    counts = [foyer['count'] for foyer in foyers_by_departement]

    # Créer un DataFrame pour faciliter le traçage
    data = pd.DataFrame({
        'Département': departement_names,
        'Maladie': maladie_names,
        'Nombre de foyers': counts
    })

    # Pivot the data to get a grouped bar chart format
    pivot_data = data.pivot(index='Département', columns='Maladie', values='Nombre de foyers').fillna(0)

    # Créer le graphique
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Utiliser des couleurs différentes pour chaque maladie
    bars = pivot_data.plot(kind='bar', ax=ax, colormap='tab20', width=0.6)

    ax.set_xlabel("Département")
    ax.set_ylabel("")
    ax.set_title("Nombre de foyers par maladie et par département")
    
    # Supprimer l'axe Y
    ax.yaxis.set_visible(False)
    
    # Afficher les étiquettes de données sur les barres
    for container in bars.containers:
        bars.bar_label(container)
    
    # Diminuer l'espace entre les barres de deux départements distincts
    plt.xticks(rotation=45, ha='right')
    ax.set_xticks(range(len(pivot_data.index)))
    ax.set_xticklabels(pivot_data.index, rotation=45, ha='right')
    
    # Mettre la légende à l'intérieur du graphique en haut à droite avec un espace pour une bonne visibilité
    ax.legend(title='Maladie', loc='upper right', bbox_to_anchor=(1.1, 1))
    
    return convert_plot_to_base64(fig)

def generate_maladie_summary_table(foyers):
    # Aggréger les données par maladie
    maladie_summary = foyers.values('maladie', 'region').annotate(
        nb_sujets_malades=Sum('nbre_sujets_malade'),
        nb_foyer =Count('maladie'),
        nb_sujets_morts=Sum('nbre_sujets_morts'),
        effectif_troupeau=Sum('effectif_troupeau'),
    )

    # Créer une liste de dictionnaires pour le tableau
    summary_data = []
    for entry in maladie_summary:
        maladie_name = Maladie.objects.get(id=entry['maladie']).Maladie
        region_name = Region.objects.get(id=entry['region']).Nom  # Assuming you have a Region model

        summary_data.append({
            'maladie': maladie_name,
            'region': region_name,
            'nb_foyer': entry['nb_foyer'],
            'nb_sujets_malades': entry['nb_sujets_malades'],
            'nb_sujets_morts': entry['nb_sujets_morts'],
            'effectif_troupeau': entry['effectif_troupeau']
        })
    summary_data.sort(key=lambda x: x['nb_foyer'], reverse=True)
    return summary_data

def generate_maladie_summary_commune(foyers):
    # Aggréger les données par maladie
    maladie_summary = foyers.values('maladie', 'commune').annotate(
        nb_sujets_malades=Sum('nbre_sujets_malade'),
        nb_foyer =Count('maladie'),
        nb_sujets_morts=Sum('nbre_sujets_morts'),
        effectif_troupeau=Sum('effectif_troupeau'),
    )

    # Créer une liste de dictionnaires pour le tableau
    summary_data = []
    for entry in maladie_summary:
        maladie_name = Maladie.objects.get(id=entry['maladie']).Maladie
        commune_name = Commune.objects.get(id=entry['commune']).Nom  # Assuming you have a Region model

        summary_data.append({
            'maladie': maladie_name,
            'commune': commune_name,
            'nb_foyer': entry['nb_foyer'],
            'nb_sujets_malades': entry['nb_sujets_malades'],
            'nb_sujets_morts': entry['nb_sujets_morts'],
            'effectif_troupeau': entry['effectif_troupeau']
        })
    summary_data.sort(key=lambda x: x['nb_foyer'], reverse=True)
    return summary_data


def generate_foyers_by_commune_chart(foyers):
    # Génère un graphique du nombre de foyers par commune
    foyers_by_commune = foyers.values('commune').annotate(count=Count('id'))
    commune_ids = [foyer['commune'] for foyer in foyers_by_commune]
    communes = Commune.objects.filter(id__in=commune_ids).values('Nom')
    commune_names = [commune['Nom'] for commune in communes]
    counts = [foyer['count'] for foyer in foyers_by_commune]
    colors = ['#%06X' % random.randint(0, 0xFFFFFF) for _ in range(len(commune_names))]
    fig, ax = plt.subplots()
    bars = ax.bar(commune_names, counts, color=colors)
    # Ajouter les étiquettes de données sur chaque barre
    for bar in bars:
        yval = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2.0, yval, int(yval), va='bottom', ha='center') # va: vertical alignment, ha: horizontal alignment
    # Supprimer la graduation de l'axe Y
    ax.yaxis.set_ticks([])
    ax.set_xlabel('Commune')
    ax.set_ylabel('Nombre de foyers')
    ax.set_title('Nombre de foyers par commune')
    return convert_plot_to_base64(fig)


def generate_foyers_by_maladie_chart(foyers):
    # Génère un diagramme circulaire de répartition des foyers par maladie
    foyers_by_maladie = foyers.values('maladie').annotate(count=Count('id'))
    maladie_names = [Maladie.objects.get(id=foyer['maladie']).Maladie for foyer in foyers_by_maladie]
    counts_maladie = [foyer['count'] for foyer in foyers_by_maladie]
    
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.pie(counts_maladie, labels=maladie_names, startangle=100, shadow=True, radius=1.2, autopct='%1.1f%%')
    
    # Ajouter un titre avec un espacement supplémentaire
    ax.set_title("Répartition des foyers par maladie", pad=40)  # `pad` ajoute un espace entre le titre et le graphique
    
    # Ajuster la disposition pour éviter les chevauchements
    fig.tight_layout()
    
    return convert_plot_to_base64(fig)

def generate_monthly_trend_chart(foyers):
    # Génère un graphique de tendance mensuelle des foyers
    foyers_by_mois = foyers.annotate(month=TruncMonth('date_rapportage')).values('month').annotate(count=Count('id')).order_by('month')
    months = [foyer['month'].strftime("%b %Y") for foyer in foyers_by_mois]
    counts_month = [foyer['count'] for foyer in foyers_by_mois]

    # Créer un DataFrame pour faciliter le traçage
    data = pd.DataFrame({
        'Mois': months,
        'Nombre de foyers': counts_month
    })

    # Créer le Line Chart Boundaries
    fig, ax = plt.subplots()
    
    ax.plot(data['Mois'], data['Nombre de foyers'], marker='o', color="Slateblue", alpha=0.6, linewidth=2)
    ax.fill_between(data['Mois'], data['Nombre de foyers'], color="skyblue", alpha=0.4)

    ax.set_xlabel("Mois")
    ax.set_title("Tendance mensuelle des foyers")
    
    # Afficher les abscisses horizontalement
    plt.xticks(rotation=15)
    
    # Afficher le nombre de foyers sur le graphique avec un rectangle plus grand
    for i, txt in enumerate(data['Nombre de foyers']):
        ax.annotate(txt, (data['Mois'][i], data['Nombre de foyers'][i]), textcoords="offset points", xytext=(0,10), ha='center', bbox=dict(boxstyle="round,pad=0.3", edgecolor="black", facecolor="white"))
    
    # Supprimer l'axe Y
    ax.yaxis.set_visible(False)
    
    return convert_plot_to_base64(fig)



def generate_histogram_by_month_chart(foyers):
    # Génère un histogramme des foyers par mois
    months = [foyer.date_rapportage.month for foyer in foyers]
    month_counts = Counter(months)
    month_names = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre"]
    colors = ['#%06X' % random.randint(0, 0xFFFFFF) for _ in range(len(month_names))]
    fig, ax = plt.subplots()
    ax.bar(month_names, [month_counts[i+1] for i in range(12)], color=colors, edgecolor="black")
    ax.set_xlabel("Mois de rapportage")
    ax.set_ylabel("Nombre de foyers")
    ax.set_title("Histogramme des foyers par mois de rapportage")
    plt.xticks(rotation=45)
    return convert_plot_to_base64(fig)

##########################################################
##########################################################
def generate_foyers_by_region_donut_chart(foyers):
    # Génère un graphique en anneau du nombre de foyers par région
    foyers_by_region = foyers.values('region').annotate(count=Count('id'))
    region_names = [Region.objects.get(id=foyer['region']).Nom for foyer in foyers_by_region]
    counts = [foyer['count'] for foyer in foyers_by_region]

    fig, ax = plt.subplots()
    ax.pie(counts, labels=region_names, autopct='%1.1f%%', startangle=140, pctdistance=0.85, colors=plt.cm.Paired.colors)
    centre_circle = plt.Circle((0,0),0.70,fc='white')
    fig.gca().add_artist(centre_circle)
    ax.set_title("Répartition des foyers par région")
    return convert_plot_to_base64(fig)

def generate_foyer_per_departement_stacked_area_chart(foyers):
    # Génère un graphique en aires empilées du nombre de foyers par maladie et par département
    foyers_by_departement = foyers.values('departement', 'maladie').annotate(count=Count('id'))
    
    # Préparer les données pour le graphique
    departement_names = [Departement.objects.get(id=foyer['departement']).Nom for foyer in foyers_by_departement]
    maladie_names = [Maladie.objects.get(id=foyer['maladie']).Maladie for foyer in foyers_by_departement]
    counts = [foyer['count'] for foyer in foyers_by_departement]

    # Créer un DataFrame pour faciliter le traçage
    data = pd.DataFrame({
        'Département': departement_names,
        'Maladie': maladie_names,
        'Nombre de foyers': counts
    })

    # Pivot the data to get a stacked area chart format
    pivot_data = data.pivot(index='Département', columns='Maladie', values='Nombre de foyers').fillna(0)

    # Créer le graphique
    fig, ax = plt.subplots(figsize=(10, 6))
    pivot_data.plot(kind='area', stacked=True, ax=ax, colormap='tab20')

    ax.set_xlabel("Département")
    ax.set_ylabel("Nombre de foyers")
    ax.set_title("Nombre de foyers par maladie et par département")
    plt.xticks(rotation=45, ha='right')
    
    return convert_plot_to_base64(fig)


def generate_foyers_by_region_radar_chart(foyers):
    # Génère un graphique en radar du nombre de foyers par région
    foyers_by_region = foyers.values('region').annotate(count=Count('id'))
    region_names = [Region.objects.get(id=foyer['region']).Nom for foyer in foyers_by_region]  # Utiliser l'attribut correct pour le nom de la région
    counts = [foyer['count'] for foyer in foyers_by_region]

    # Préparer les données pour le graphique
    labels = region_names
    stats = counts

    # Créer le graphique
    angles = np.linspace(0, 2 * np.pi, len(labels), endpoint=False).tolist()
    stats += stats[:1]
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
    ax.fill(angles, stats, color='skyblue', alpha=0.25)
    ax.plot(angles, stats, color='Slateblue', linewidth=2)
    ax.set_yticklabels([])
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    ax.set_title("Comparaison des foyers par région")
    
    # Ajouter une légende pour mieux comprendre le graphique
    legend_labels = [f"{label}: {count}" for label, count in zip(labels, counts)]
    ax.legend(legend_labels, loc='upper right', bbox_to_anchor=(1.1, 1.1))
    
    return convert_plot_to_base64(fig)


def generate_foyers_by_commune_scatter_plot(foyers):
    # Génère un graphique en nuage de points du nombre de foyers par commune et par maladie
    foyers_by_commune = foyers.values('commune', 'maladie').annotate(count=Count('id'))
    commune_names = [Commune.objects.get(id=foyer['commune']).Nom for foyer in foyers_by_commune]
    maladie_names = [Maladie.objects.get(id=foyer['maladie']).Maladie for foyer in foyers_by_commune]
    counts = [foyer['count'] for foyer in foyers_by_commune]

    fig, ax = plt.subplots()
    scatter = ax.scatter(commune_names, counts, c=maladie_names, cmap='viridis', alpha=0.6, edgecolors='w', linewidth=0.5)
    ax.set_xlabel("Commune")
    ax.set_ylabel("Nombre de foyers")
    ax.set_title("Nombre de foyers par commune et par maladie")
    plt.xticks(rotation=45, ha='right')
    legend1 = ax.legend(*scatter.legend_elements(), title="Maladie")
    ax.add_artist(legend1)
    
    return convert_plot_to_base64(fig)



def convert_plot_to_base64(fig):
    # Convertit un graphique matplotlib en base64 pour l'affichage dans le template
    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    buf.seek(0)
    chart_data = base64.b64encode(buf.read()).decode('utf-8')
    buf.close()
    return chart_data


def get_quarter_dates(annee, trimestre_num):
    # Retourne les dates de début et de fin pour un trimestre donné
    if trimestre_num == 1:
        return date(annee, 1, 1), date(annee, 3, 31)
    elif trimestre_num == 2:
        return date(annee, 4, 1), date(annee, 6, 30)
    elif trimestre_num == 3:
        return date(annee, 7, 1), date(annee, 9, 30)
    elif trimestre_num == 4:
        return date(annee, 10, 1), date(annee, 12, 31)


def get_semester_dates(annee, semestre_num):
    # Retourne les dates de début et de fin pour un semestre donné
    if semestre_num == 1:
        return date(annee, 1, 1), date(annee, 6, 30)
    elif semestre_num == 2:
        return date(annee, 7, 1), date(annee, 12, 31)




##################################export et map data
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def export_foyer_excel(request):
    region_session = request.session.get('region_id')
    departement_session = request.session.get('departement_id')
    filtres = get_filtre_session(region_session, departement_session) if region_session or departement_session else Q()
    
    foyers = Foyer.objects.filter(filtres)
    form = PeriodeRapportForm(request.POST or None, region_session=region_session)

    if request.method == 'POST' and form.is_valid():
        periode_type = form.cleaned_data['periode_type']
        annee = int(form.cleaned_data['annee'])
        maladieSelectione = form.cleaned_data.get('maladie', 0)
        regionSelectione = form.cleaned_data.get('region', 0)
        today = date.today()
        start_date, end_date = calculate_date_range(periode_type, annee, form, today)
        foyers = apply_filters(foyers, start_date, end_date, maladieSelectione, regionSelectione)

        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename=foyers.xlsx'
        wb = Workbook()
        ws = wb.active
        ws.title = "Foyers"

        # En-têtes
        columns = [
            'ID', 'Date de Rapportage', 'Espèce', 'Maladie', 'Région', 'Département', 'Commune', 'Localité',
            'Lieu de Suspicion', 'Nom du Lieu', 'Longitude', 'Latitude', 'Effectif Troupeau',
            'Nb Sujets Malades', 'Nb Sujets Morts', 'Nb Cas Morsure Humains', 'Nb Cas Morsure Animaux',
            'Mesures de Contrôle', 'Nb Sujets Traités', 'Nb Sujets Vaccinés', 'Nb Sujets en Quarantaine',
            'Nb Sujets Abattus', 'Vaccinations Récentes', 'Maladie de Vaccination', 'Date de Vaccination',
            'Nature Prélèvement', 'Prélèvement Envoyé', 'Date Envoi Prélèvement', 'Date Réception Prélèvement',
            'Date Résultat', 'Résultat Labo', 'Laboratoire', 'Service Labo', 'Type de Test Labo',
            'Nb Échantillons Reçus', 'Nb Échantillons Positifs', 'Nb Échantillons Inexploitables',
            'Nb Échantillons Non conformes', 'Absence de Réactifs', 'Résultats Non Conformes',
            'Recommandations / Suivi', 'Fichier Résultat', 'Chiffre KBT', 'ID Kobo'
        ]
        ws.append(columns)

        for foyer in foyers:
            ws.append([
                foyer.id,
                foyer.date_rapportage,
                str(foyer.espece),
                str(foyer.maladie),
                str(foyer.region),
                str(foyer.departement),
                str(foyer.commune),
                foyer.localite,
                foyer.get_lieu_suspicion_display() if foyer.lieu_suspicion else '',
                foyer.nom_lieu_suspicion,
                foyer.longitude,
                foyer.latitude,
                foyer.effectif_troupeau,
                foyer.nbre_sujets_malade,
                foyer.nbre_sujets_morts,
                foyer.nbre_des_cas_de_morsure_humains,
                foyer.nbre_des_cas_de_morsure_animaux,
                ', '.join(foyer.mesure_controle or []),
                foyer.nbre_sujets_traites,
                foyer.nbre_sujets_vaccines,
                foyer.nbre_sujets_en_quarantaine,
                foyer.nbre_sujets_abattus,
                foyer.vaccinations_recentes,
                str(foyer.maladie_vaccination) if foyer.maladie_vaccination else '',
                foyer.date_vaccination,
                ', '.join(foyer.nature_prelevement or []),
                foyer.prelevement_envoye,
                foyer.date_envoi_prelevement,
                foyer.date_reception_prelevement,
                foyer.date_resultat,
                foyer.resultat_laboratoire,
                str(foyer.laboratoire) if foyer.laboratoire else '',
                foyer.get_service_labo_display() if foyer.service_labo else '',
                str(foyer.type_test_labo) if foyer.type_test_labo else '',
                foyer.nbre_echant_recu,
                foyer.nbre_echant_positif,
                foyer.nbre_echant_inexploitable,
                foyer.nbre_echant_nonconforme,
                'OUI' if foyer.absence_reactifs else 'NON',
                'OUI' if foyer.resultats_nonconformes else 'NON',
                foyer.recommandations_suivi,
                foyer.fichier_resultat.url if foyer.fichier_resultat else '',
                'OUI' if foyer.chiffre_kbt else 'NON',
                foyer.idkobo
            ])
        
        wb.save(response)
        return response
    
    map_html = generer_carte_foyers(foyers)
    return render(request, 'Foyer/export_foyer_maladies.html', {'form': form, 'map_html': map_html})
############################################################################################
# Map pour les foyers
############################################################################################
import os
import json
from collections import defaultdict
from folium import Map, Circle, Element, TileLayer, GeoJson
import matplotlib.cm as cm
import matplotlib.colors as mcolors

def generer_carte_foyers(foyers_queryset):
    foyers_par_maladie = defaultdict(list)
    coords = []

    for foyer in foyers_queryset:
        if foyer.latitude and foyer.longitude:
            coords.append((foyer.latitude, foyer.longitude))
        if foyer.maladie:
            foyers_par_maladie[foyer.maladie.Maladie].append(foyer)

    # ✅ Centrage fixe sur le Tchad
    m = Map(location=[15.0, 18.5], zoom_start=6.2, control_scale=True)

    # ✅ Fond de carte moderne AVEC noms de villes
    TileLayer(
        tiles='https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
        attr='&copy; <a href="https://carto.com/">CartoDB</a>',
        name='CartoDB Positron (Labels)',
        control=False
    ).add_to(m)

    # ✅ Charger le fichier GeoJSON complet et extraire le Tchad uniquement
    countries_path = os.path.join('static', 'geo', 'countries.geojson')  # adapte selon ton projet
    if os.path.exists(countries_path):
        with open(countries_path, 'r', encoding='utf-8') as f:
            geo_data = json.load(f)

        tchad_feature = next(
            (feature for feature in geo_data['features']
             if feature['properties'].get('ADMIN') == 'Chad' or feature['properties'].get('name') == 'Chad'),
            None
        )

        if tchad_feature:
            GeoJson(
                tchad_feature,
                name='Tchad',
                style_function=lambda x: {
                    'fillColor': '#ffffff',
                    'color': '#000000',
                    'weight': 2,
                    'fillOpacity': 0.05
                }
            ).add_to(m)

    # ✅ Attribution des couleurs par maladie
    unique_maladies = list(foyers_par_maladie.keys())
    colormap = cm.get_cmap('tab20', len(unique_maladies))
    maladie_colors = {
        maladie: mcolors.to_hex(colormap(i)) for i, maladie in enumerate(unique_maladies)
    }

    # ✅ Légende HTML personnalisée
    legend_html = '<div style="position: fixed; bottom: 50px; left: 50px; width: 230px; background-color: white; z-index:9999; font-size:14px; border:2px solid grey; padding: 10px;">'
    legend_html += '<b>Légende des Maladies</b><br>'
    for maladie, color in maladie_colors.items():
        nombre_foyers = len(foyers_par_maladie[maladie])
        legend_html += f'<i style="background:{color};width:16px;height:16px;display:inline-block;margin-right:5px;"></i> {maladie} ({nombre_foyers})<br>'
    legend_html += '</div>'
    m.get_root().html.add_child(Element(legend_html))

    # ✅ Ajouter les cercles des foyers
    for maladie, foyers_list in foyers_par_maladie.items():
        for foyer in foyers_list:
            if foyer.latitude and foyer.longitude:
                Circle(
                    location=[foyer.latitude, foyer.longitude],
                    radius=10000,
                    color=maladie_colors[maladie],
                    fill=True,
                    fill_color=maladie_colors[maladie],
                    popup=(f"<b>Maladie :</b> {maladie}<br>"
                           f"<b>Localisation :</b> {foyer.localite} ({foyer.commune}, {foyer.region})<br>"
                           f"<b>Effectif :</b> {foyer.effectif_troupeau}<br>"
                           f"<b>Malades :</b> {foyer.nbre_sujets_malade}<br>"
                           f"<b>Morts :</b> {foyer.nbre_sujets_morts}")
                ).add_to(m)

    return m._repr_html_()

################################################################################
################Calcul des indicateurs sur les delais###########################
################################################################################
from django.db.models import F, ExpressionWrapper, DurationField, FloatField, Case, When, Value
from django.db.models.functions import Cast
from django.db.models import Avg
def calcul_indicateurs_foyers(foyers_queryset):
    """
    Calcule les indicateurs de délais et de qualité des foyers à partir d'un queryset Foyer.
    Retourne un dictionnaire contenant les foyers annotés et les délais moyens en jours.
    """
    foyers_annotes = foyers_queryset.annotate(
        delai_prelevement_reception=ExpressionWrapper(
            F('date_reception_prelevement') - F('date_rapportage'),
            output_field=DurationField()
        ),
        delai_envoi_resultat=ExpressionWrapper(
            F('date_resultat') - F('date_envoi_prelevement'),
            output_field=DurationField()
        ),
        delai_total=ExpressionWrapper(
            F('date_resultat') - F('date_rapportage'),
            output_field=DurationField()
        ),
        taux_positif=ExpressionWrapper(
            Cast(F('nbre_echant_positif'), FloatField()) * 100.0 / Case(
                When(nbre_echant_recu__gt=0, then=F('nbre_echant_recu')),
                default=Value(1)
            ),
            output_field=FloatField()
        ),
        taux_nonconforme=ExpressionWrapper(
            Cast(F('nbre_echant_nonconforme'), FloatField()) * 100.0 / Case(
                When(nbre_echant_recu__gt=0, then=F('nbre_echant_recu')),
                default=Value(1)
            ),
            output_field=FloatField()
        ),
        taux_inexploitable=ExpressionWrapper(
            Cast(F('nbre_echant_inexploitable'), FloatField()) * 100.0 / Case(
                When(nbre_echant_recu__gt=0, then=F('nbre_echant_recu')),
                default=Value(1)
            ),
            output_field=FloatField()
        )
    )

    moyennes = foyers_annotes.aggregate(
        moy_delai_prelevement_reception=Avg('delai_prelevement_reception'),
        moy_delai_envoi_resultat=Avg('delai_envoi_resultat'),
        moy_delai_total=Avg('delai_total'),
    )

    def to_days(td):
        return round(td.total_seconds() / 86400, 2) if td else None

    return {
        'foyers': foyers_annotes,
        'moy_delai_prelevement_reception': to_days(moyennes['moy_delai_prelevement_reception']),
        'moy_delai_envoi_resultat': to_days(moyennes['moy_delai_envoi_resultat']),
        'moy_delai_total': to_days(moyennes['moy_delai_total']),
    }


class FoyerViewSet(viewsets.ModelViewSet):
    queryset = Foyer.objects.all()
    serializer_class = FoyerSerializer


#############################insertion des données depuis kobo####################################

import requests
from django.db import transaction


from data_initialization.models import*
def get_kobo_credentials():
    """Récupère les URLs et tokens pour tous les formulaires KoboToolbox d'un utilisateur donné."""
    try:
        config = KoboToolboxConfig.objects.first()
        return {
            "kobo_url": config.kobo_url,  # URL de base Kobo
            "forms": {
                "vaccination": {
                    "api_url": f"{config.kobo_url}/assets/{config.uid_form_vaccination}/submissions/?format=json",
                    "token": config.token_form_vaccination,
                },
                "surveillance": {
                    "api_url": f"{config.kobo_url}/assets/{config.uid_form_surveillance}/submissions/?format=json",
                    "token": config.token_form_surveillance,
                },
                "mobilite": {
                    "api_url": f"{config.kobo_url}/assets/{config.uid_form_mobilite}/submissions/?format=json",
                    "token": config.token_form_mobilite,
                },
                "infrastructure": {
                    "api_url": f"{config.kobo_url}/assets/{config.uid_form_infrastructure}/submissions/?format=json",
                    "token": config.token_form_infrastructure,
                },
            }
        }
    except KoboToolboxConfig.DoesNotExist:
        return None
    
def fetch_data_from_kobo():
    # Exemple d'utilisation
    
   
    credentials = get_kobo_credentials()

    if credentials:
        KOBO_API_URL = credentials["forms"]["surveillance"]["api_url"]
        KOBO_TOKEN = credentials["forms"]["surveillance"]["token"]
    headers = {"Authorization": f"Token {KOBO_TOKEN}"}
    messages = []

    try:
        response = requests.get(KOBO_API_URL, headers=headers, verify=False, timeout=60)
        response.raise_for_status()  # Lève une exception pour les erreurs HTTP
        messages.append("✅ Données récupérées avec succès.")
        return response.json(), messages  # Retourne les données et les messages
    
    except requests.ConnectionError:
        messages.append("🚨 Erreur : Le serveur Kobo est inaccessible. Vérifiez votre connexion réseau.")
        return None, messages
    
    except requests.Timeout:
        messages.append("⏳ Erreur : La requête a expiré. Le serveur Kobo met trop de temps à répondre.")
        return None, messages

    except requests.HTTPError as e:
        messages.append(f"❌ Erreur HTTP {response.status_code} : {e}")
        return None, messages

    except Exception as e:
        messages.append(f"⚠️ Erreur inconnue : {e}")
        return None, messages



# Fonction pour formater les noms des maladies
MALADIE_MAPPING = {
    "Pestedespetitsruminants": "PPR",
    "Peripneumoniecontagieusebovine": "PPCB",
    "Fievrevalleerift": "FVR",
    "Fievreaphteuse": "Fièvre aphteuse",
    "Pesteequine": "Peste équine",
    "Dermatosenodulairecontagieusebovine": "DNCB",
    "Pesteporcineafricaine": "PPA",
    "Influenzaaviairepathogene": "Influenza aviaire pathogène",
    "Tuberculosebovine": "Tuberculose bovine",
    "Charbonbactéridien": "CHARBON BACTÉRIDEN",
    "Charbonsymptomatique": "CHARBON SYMPTOMATIQUE",
    "Pasteurelloseproubovine": "Pasteurellose",
    "Botulisme": "Botulisme",
    "Gumboro": "Gumboro",
    "pleuropneumonie_contagieuse_caprine": "PPCC",
    "autre_maladie":"Autre",
    
}

# Ajout de la gestion des mots-clés
def format_maladie(nom):
    if not nom:
        return "Inconnue"
    
    nom = nom.strip().replace("_", "").replace(" ", "").capitalize()
    
    # Vérifier si le nom est dans le dictionnaire
    if nom in MALADIE_MAPPING:
        return MALADIE_MAPPING[nom]

    # Vérification de mots-clés spécifiques dans "autre maladie suspectée"
    if re.search(r"clav", nom, re.IGNORECASE):
        return "CLAVELEE"
    if re.search(r"pleur|ppcc", nom, re.IGNORECASE):
        return "PLEUROPNEUMONIE CONTAGIEUSE CAPRINE"
    if re.search(r"past", nom, re.IGNORECASE):
        return "Pasteurellose"
    if re.search(r"nodulaire", nom, re.IGNORECASE):
        return "DNCB"
    if re.search(r"\bdermatose\b", nom, re.IGNORECASE):
        return "DNCB"
    if re.search(r"\bdermatose nodulaire\b", nom, re.IGNORECASE):
        return "DNCB"
    if re.search(r"\bDERMATOSE\b", nom, re.IGNORECASE):
        return "DNCB"
    if re.search(r"\bVariole caprine\b", nom, re.IGNORECASE):
        return "Variole"
    if re.search(r"\bVariole\b", nom, re.IGNORECASE):
        return "Variole"
    # Par défaut, retourner le nom formaté
    return nom.upper()

# Fonction pour formater les noms des espèces
import re
def format_espece(nom):
    nom = nom.strip()
    nom_espece = re.sub(r'([a-z])([A-Z])', r'\1 \2', nom).split()[0].lower()
    return nom_espece.capitalize() + "s" if not nom_espece.endswith("s") else nom_espece.capitalize()

# Fonction optimisée d'insertion des données

region_mapping = {
    "OUADDAÏ": "Ouaddai", "OUADDAI": "Ouaddai", "ouaddai": "Ouaddai", "ouaddaï": "Ouaddai",
    "BATHA": "Batha", "batha": "Batha",
    "MOYEN-CHARI": "Moyen-Chari", "moyen-chari": "Moyen-Chari",
    "LOGONE-ORIENTAL": "Logone-Oriental", "logone-oriental": "Logone-Oriental", "LOGONE ORIENTAL": "Logone-Oriental",
    "KANEM": "Kanem", "kanem": "Kanem",
    "BORKOU": "Borkou", "borkou": "Borkou",
    "CHARI-BAGUIRMI": "Chari-Baguirmi", "CHARI BAGUIRMI": "Chari-Baguirmi", "chari-baguirmi": "Chari-Baguirmi",
    "LOGONE-OCCIDENTAL": "Logone-Occidental", "LOGONE OCCIDENTAL": "Logone-Occidental", "logone-occidental": "Logone-Occidental",
    "TANDJILE": "Tandjile", "tandjile": "Tandjile",
    "TIBESTI": "Tibesti", "tibesti": "Tibesti",
    "LAC": "Lac", "lac": "Lac",
    "SILA": "Sila", "sila": "Sila",
    "MAYO-KEBBI-EST": "Mayo-Kebbi-Est", "MAYO KEBBI EST": "Mayo-Kebbi-Est", "mayo-kebbi-est": "Mayo-Kebbi-Est", "MAYO-KEBBI EST": "Mayo-Kebbi-Est",
    "MAYO-KEBBI-OUEST": "Mayo-Kebbi-Ouest", "MAYO KEBBI OUEST": "Mayo-Kebbi-Ouest", "mayo-kebbi-ouest": "Mayo-Kebbi-Ouest",
    "SALAMAT": "Salamat", "salamat": "Salamat",
    "WADI-FIRA": "Wadi-Fira", "wadi-fira": "Wadi-Fira",
    "ENNEDI-OUEST": "Ennedi-Ouest", "ENNEDI OUEST": "Ennedi-Ouest", "ennedi-ouest": "Ennedi-Ouest",
    "ENNEDI-EST": "Ennedi-Est", "ENNEDI EST": "Ennedi-Est", "ennedi-est": "Ennedi-Est",
    "GUERA": "Guera", "guera": "Guera",
    "HADJER-LAMIS": "Hadjer-Lamis", "HADJER LAMIS": "Hadjer-Lamis", "hadjer-lamis": "Hadjer-Lamis",
    "MANDOUL": "Mandoul", "mandoul": "Mandoul",
    "N'DJAMENA": "N'Djamena", "n'djamena": "N'Djamena",
    "BARH-EL-GAZAL": "Bahr-El-Gazal", "BARH EL GAZEL": "Bahr-El-Gazal", "barh-el-gazal": "Bahr-El-Gazal"
}
@transaction.atomic  # Utilisation d'une transaction pour garantir la cohérence des données

def inserer_donnees_foyer(data_list):
    messages = []
    regions_cache = {}
    departements_cache = {}
    communes_cache = {}
    maladies_cache = {}
    especes_cache = {}

    for data in data_list:
        try:
            idkobo = data.get("_id", "")
            if Foyer.objects.filter(idkobo=idkobo).exists():
                continue

            # Utilisation du mapping pour normaliser les noms des régions
            region_nom = data.get("GrpLocalisationFoyer/province", "").upper()
            region_nom = region_mapping.get(region_nom, region_nom)

            if region_nom and region_nom not in regions_cache:
                region = Region.objects.filter(Nom=region_nom).first()
                if not region:
                    region = Region.objects.create(Nom=region_nom)
                regions_cache[region_nom] = region
            region = regions_cache.get(region_nom)

            departement_nom = data.get("GrpLocalisationFoyer/departement", "").upper()
            if departement_nom and departement_nom not in departements_cache:
                departement = Departement.objects.filter(Nom=departement_nom, Region=region).first()
                if not departement:
                    departement = Departement.objects.create(Nom=departement_nom, Region=region)
                departements_cache[departement_nom] = departement
            departement = departements_cache.get(departement_nom)

            commune_nom = data.get("GrpLocalisationFoyer/commune", "").upper()
            if commune_nom and commune_nom not in communes_cache:
                commune = Commune.objects.filter(Nom=commune_nom, DepartementID=departement).first()
                if not commune:
                    commune = Commune.objects.create(Nom=commune_nom, DepartementID=departement)
                communes_cache[commune_nom] = commune
            commune = communes_cache.get(commune_nom)

            maladie_nom = format_maladie(data.get("GrpMaladie/qMad1", "Inconnue")).upper()
            if maladie_nom not in maladies_cache:
                maladie = Maladie.objects.filter(Maladie=maladie_nom).first()
                if not maladie:
                    maladie = Maladie.objects.create(Maladie=maladie_nom)
                maladies_cache[maladie_nom] = maladie
            maladie = maladies_cache[maladie_nom]

            effectif_troupeau = 0
            nbre_sujets_malade = 0
            nbre_sujets_morts = 0
            nbre_sujets_vaccines = 0
            nbre_sujets_en_quarantaine = 0
            nbre_sujets_traites = 0
            nbre_sujets_abattus = 0

            for animal in data.get("GrpAnimaux", []):
                espece_nom = format_espece(animal.get("GrpAnimaux/liste_anisensibles", "Inconnue")).upper()
                if espece_nom and espece_nom not in especes_cache:
                    espece = Espece.objects.filter(Espece=espece_nom).first()
                    if not espece:
                        espece = Espece.objects.create(Espece=espece_nom)
                    especes_cache[espece_nom] = espece
                espece = especes_cache.get(espece_nom)

                if espece and not maladie.Espece.filter(id=espece.id).exists():
                    maladie.Espece.add(espece)

                effectif_troupeau += int(animal.get("GrpAnimaux/totaltroupeau", 0))                      
                nbre_sujets_malade += int(animal.get("GrpAnimaux/total_malade", 0))
                nbre_sujets_morts += int(animal.get("GrpAnimaux/calcul_animaux_morts", 0))
                nbre_sujets_vaccines += int(animal.get("GrpAnimaux/nbre_animaux_vaccines", 0))
                nbre_sujets_en_quarantaine += int(animal.get("GrpAnimaux/Nbre_animaux_mise_en_quarantai", 0))
                nbre_sujets_traites += int(animal.get("GrpAnimaux/Nbre_animaux_traites", 0))
                nbre_sujets_abattus += int(animal.get("GrpAnimaux/nbre_animaux_abattus", 0))

            foyer = Foyer(
                date_rapportage=data.get("Grp1/Date_rapportage"),
                espece=espece,
                maladie=maladie,
                region=region,
                departement=departement,
                commune=commune,
                localite=data.get("GrpLocalisationFoyer/Nom_du_village", "").upper(),
                lieu_suspicion=data.get("GrpLocalisationFoyer/lieuSuspicion", "AUTRE").upper(),
                longitude=float(data["GrpLocalisationFoyer/Geolocalisation_foyer"].split()[1]),
                latitude=float(data["GrpLocalisationFoyer/Geolocalisation_foyer"].split()[0]),
                effectif_troupeau=effectif_troupeau,
                nbre_sujets_malade=nbre_sujets_malade,
                nbre_sujets_morts=nbre_sujets_morts,
                nbre_sujets_vaccines=nbre_sujets_vaccines,
                nbre_sujets_en_quarantaine=nbre_sujets_en_quarantaine,
                nbre_sujets_traites=nbre_sujets_traites,
                nbre_sujets_abattus=nbre_sujets_abattus,
                idkobo=idkobo,
                chiffre_kbt=True,
            )
            foyer.save()
            messages.append(f"✅ Données pour l'enregistrement {idkobo} insérées avec succès.")
        
       
        except Exception as e:
            messages.append(f"⚠️ Erreur lors du traitement de l'enregistrement {idkobo} : {e}")
            continue
    return messages



def process_kobo_data():
    
    data_list, fetch_messages = fetch_data_from_kobo()  # Récupérer les données et les messages
    if data_list:
        insertion_messages = inserer_donnees_foyer(data_list)  # Récupérer les messages de la fonction
        fetch_messages.extend(insertion_messages)
    return fetch_messages

# Vous pouvez appeler la fonction process_kobo_data() pour récupérer et insérer les données

#########Fake foyers

import random
from datetime import datetime, timedelta
from django.utils import timezone
from .models import Foyer, Commune, Departement, Region, Espece, Maladie, Laboratoire, TypeTestLabo
from django.contrib.auth.models import User

def create_fictitious_foyers(num_entries=1000):
    # Récupérer tous les objets liés
    users = User.objects.all()
    regions = Region.objects.all()
    laboratoires = Laboratoire.objects.all()
    type_tests = TypeTestLabo.objects.all()

    # Définir les choix
    lieu_suspicion_choices = [choice[0] for choice in Foyer.LIEU_SUSPICION_CHOICES]
    mesure_controle_choices = [choice[0] for choice in Foyer.MESURE_CONTROLE_CHOICES]
    nature_prelevement_choices = [choice[0] for choice in Foyer.NATURE_PRELEVEMENT_CHOICES]
    vaccination_choices = [choice[0] for choice in Foyer.VACCINATION_CHOICES]
    resultat_labo_choices = [choice[0] for choice in Foyer.RESULTAT_LABO_CHOICES]

    for _ in range(num_entries):
        region = random.choice(regions)
        departements = Departement.objects.filter(Region=region)
        if not departements:
            continue
        departement = random.choice(departements)
        communes = Commune.objects.filter(DepartementID=departement)
        if not communes:
            continue
        commune = random.choice(communes)
        maladies = Maladie.objects.filter(Espece__in=Espece.objects.all())
        if not maladies:
            continue
        maladie = random.choice(maladies)
        especes = maladie.Espece.all()
        if not especes:
            continue
        espece = random.choice(especes)

        foyer = Foyer(
            user=random.choice(users) if users else None,
            date_rapportage=timezone.now().date() - timedelta(days=random.randint(0, 365)),
            espece=espece,
            maladie=maladie,
            region=region,
            departement=departement,
            commune=commune,
            localite=f"Localite{random.randint(1, 100)}",
            lieu_suspicion=random.choice(lieu_suspicion_choices),
            nom_lieu_suspicion=f"LieuSuspicion{random.randint(1, 100)}",
            longitude=random.uniform(-180, 180),
            latitude=random.uniform(-90, 90),
            effectif_troupeau=random.randint(50, 1000),
            nbre_sujets_malade=random.randint(0, 50),
            nbre_sujets_morts=random.randint(0, 20),
            nbre_sujets_traites=random.randint(0, 30),
            nbre_sujets_vaccines=random.randint(0, 100),
            nbre_sujets_en_quarantaine=random.randint(0, 10),
            nbre_sujets_abattus=random.randint(0, 5),
            nbre_des_cas_de_morsure_humains=random.randint(0, 3),
            nbre_des_cas_de_morsure_animaux=random.randint(0, 3),
            mesure_controle=random.choice(mesure_controle_choices),
            prelevement_envoye=random.choice(resultat_labo_choices),
            date_envoi_prelevement=timezone.now().date() - timedelta(days=random.randint(0, 365)),
            nature_prelevement=random.choice(nature_prelevement_choices),
            vaccinations_recentes=random.choice(vaccination_choices),
            maladie_vaccination=random.choice(maladies),
            date_vaccination=timezone.now().date() - timedelta(days=random.randint(0, 365)),
            resultat_laboratoire=random.choice(resultat_labo_choices),
            date_reception_prelevement=timezone.now().date() - timedelta(days=random.randint(0, 365)),
            date_resultat=timezone.now().date() - timedelta(days=random.randint(0, 365)),
            nbre_echant_recu=random.randint(0, 10),
            nbre_echant_positif=random.randint(0, 5),
            nbre_echant_inexploitable=random.randint(0, 2),
            laboratoire=random.choice(laboratoires),
            type_test_labo=random.choice(type_tests),
            recommandations_suivi=f"Commentaire{random.randint(1, 100)}",
            chiffre_kbt=random.choice([True, False])
        )
        foyer.save()

# Appeler la fonction pour créer 1000 foyers fictifs