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
import os
from django.conf import settings  
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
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
    user = request.user
    user_groups = set(user.groups.values_list('name', flat=True))

    # Champs ForeignKey à optimiser
    related_fields = [
        'region', 'departement', 'commune', 'maladie', 'espece',
        'laboratoire', 'type_test_labo', 'maladie_vaccination'
    ]

    if user_groups & {'Administrateur Système', 'Animateur de la Surveillance', 'Directeur de la Santé Animale'}:
        foyers = Foyer.objects.select_related(*related_fields)
    elif 'Administrateur Régional' in user_groups:
        region_id = request.session.get('region_id')
        if not region_id:
            return HttpResponseForbidden("La région de l'utilisateur n'est pas définie.")
        foyers = Foyer.objects.filter(region_id=region_id).select_related(*related_fields)
    elif 'Administrateur Départemental' in user_groups:
        departement_id = request.session.get('departement_id')
        if not departement_id:
            return HttpResponseForbidden("Le département de l'utilisateur n'est pas défini.")
        foyers = Foyer.objects.filter(departement_id=departement_id).select_related(*related_fields)
    else:
        return HttpResponseForbidden("Vous n'avez pas la permission d'accéder à cette page.")

    context = {'foyers': foyers}
    return render(request, 'Foyer/foyer_list.html', context)


##create
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')
def foyer_create(request):
   
    messages = None
    #data_list, fetch_messages = fetch_data_from_kobo()  # Récupérer les données et les messages
    
    #messages= fetch_messages if fetch_messages else []

    #if data_list:
       #insertion_messages = inserer_donnees_foyer(data_list)  # Récupérer les messages de la fonction
      # messages.extend(insertion_messages)
       #messages=None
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
        maladies = Maladie.objects.filter(Espece=espece_id).values('id', 'Maladie')
        print("maladies:",maladies)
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
        'nbre_echant_inexploitable', 'recommandations'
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
                            'recommandations': safe_str(row.get('recommandations')),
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
def generer_contenu_pdf_bulletin(buffer, foyers, start_date, end_date, periode_type, region_id, departement_id):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from django.conf import settings
    from .models import Region, Departement
    from django.db.models import Sum, Count
    import matplotlib.pyplot as plt
    import pandas as pd
    from io import BytesIO
    import os

    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    content = []

    drapeau = os.path.join(settings.BASE_DIR, 'static/img/drapeau_niger.png')
    armoirie = os.path.join(settings.BASE_DIR, 'static/img/armoirie_niger.jpeg')
    images_header = Table([
        [Image(drapeau, width=60, height=40),
         Paragraph("<b>REPUBLIQUE DU NIGER<br/>FRATERNITE – TRAVAIL – PROGRES</b>", styles['Title']),
         Image(armoirie, width=60, height=60)]
    ], colWidths=[70, 400, 70])
    content.extend([images_header, Spacer(1, 12)])

    content.append(Paragraph("MINISTERE DE L'AGRICULTURE ET DE L’ELEVAGE", styles['Title']))
    content.append(Paragraph("DIRECTION GENERALE DES SERVICES VETERINAIRES", styles['Title']))
    content.append(Spacer(1, 12))

    titre = "Rapport {} sur la situation zoosanitaire".format(periode_type)
    if region_id:
        region_nom = Region.objects.filter(id=region_id).values_list('Nom', flat=True).first()
        titre += f" de la région de {region_nom}"
    if departement_id:
        departement_nom = Departement.objects.filter(id=departement_id).values_list('Nom', flat=True).first()
        titre += f" du département de {departement_nom}"
    content.append(Paragraph(titre, styles['Title']))

    periode_txt = f"Du {start_date.strftime('%d/%m/%Y')} au {end_date.strftime('%d/%m/%Y')}"
    content.append(Paragraph(periode_txt, styles['Normal']))
    content.append(Spacer(1, 6))

    maladies = foyers.values_list('maladie__Maladie', flat=True).distinct()
    if maladies:
        liste = "<br/>" + "<br/> ".join(["-> " + m for m in maladies])
        content.append(Paragraph("Suspicion des maladies suivantes :", styles['Normal']))
        content.append(Paragraph(liste, styles['Normal']))

    foyers_oui = foyers.filter(resultat_laboratoire__in=["OUI", "Oui", "oui"]).count()
    foyers_non = foyers.filter(resultat_laboratoire__in=["NON", "Non", "non"]).count()
    content.append(Paragraph(
        f"<br/><b><font color='red'>{foyers_oui} foyers avec résultat labo, {foyers_non} sans résultat.</font></b>",
        styles['Normal']))

    content.append(Spacer(1, 12))
    content.append(Paragraph("1. Statistiques par maladie :", styles['Heading2']))

    stats_data = [["Maladie", "Foyers", "Sensibles", "Malades", "Morts", "Vaccinés", "Traites", "T. Morbidité %", "T. Létalité %"]]
    stats = foyers.values('maladie__Maladie').annotate(
        n=Count('id'), s=Sum('effectif_troupeau'), m=Sum('nbre_sujets_malade'),
        morts=Sum('nbre_sujets_morts'), v=Sum('nbre_sujets_vaccines'), t=Sum('nbre_sujets_traites')
    )
    for row in stats:
        attaque = (row['m'] or 0) / (row['s'] or 1) * 100
        letalite = (row['morts'] or 0) / (row['m'] or 1) * 100
        stats_data.append([
            Paragraph(row['maladie__Maladie'], styles['Normal']), row['n'], row['s'] or 0, row['m'] or 0, row['morts'] or 0,
            row['v'] or 0, row['t'] or 0, f"{attaque:.1f}", f"{letalite:.1f}"
        ])

    table = Table(stats_data, colWidths=[75]*9, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.darkblue),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
    ]))
    content.extend([table, PageBreak()])

    try:
        df = pd.DataFrame([[cell.text if hasattr(cell, 'text') else cell for cell in row] for row in stats_data[1:]], columns=stats_data[0])
        df.set_index("Maladie", inplace=True)
        df[df.columns[1:7]] = df[df.columns[1:7]].apply(pd.to_numeric)

        fig, ax = plt.subplots(figsize=(12, 5))
        df_plot = df[df.columns[1:6]]
        df_plot.plot(kind="bar", ax=ax, width=0.8)
        ax.set_title("Effectifs par maladie")
        ax.set_ylabel("Nombre")
        ax.set_xlabel("")
        ax.legend(loc='upper left', bbox_to_anchor=(0, -0.15), ncol=3)

        for container in ax.containers:
            ax.bar_label(container, fmt='%d', label_type='edge', fontsize=7)

        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()

        img = BytesIO()
        fig.savefig(img, format='PNG')
        img.seek(0)
        content.append(Image(img, width=600, height=300))
    except Exception as e:
        content.append(Paragraph(f"Erreur graphique : {e}", styles['Normal']))

    content.append(PageBreak())

    foyers_avec_resultat = foyers.filter(resultat_laboratoire__in=["OUI", "Oui", "oui"])
    if foyers_avec_resultat.exists():
        content.append(Paragraph("2. Détail des foyers avec résultats laboratoire :", styles['Heading2']))

        headers = [
            "Localité (Commune)", "Maladie", "Prélèvement", "Éch. reçus",
            "Éch. positifs", "Non conformes", "Type Test", "Service Labo", "Com.Labo"
        ]

        rows = [headers]
        for f in foyers_avec_resultat:
            localisation = f"{f.localite}\n({f.commune.Nom})"
            rows.append([
                Paragraph(localisation, styles['Normal']),
                Paragraph(f.maladie.Maladie, styles['Normal']),
                Paragraph(f.nature_prelevement or "-", styles['Normal']),
                Paragraph(str(f.nbre_echant_recu or 0), styles['Normal']),
                Paragraph(str(f.nbre_echant_positif or 0), styles['Normal']),
                Paragraph(str(f.nbre_echant_nonconforme or 0), styles['Normal']),
                Paragraph(f.type_test_labo.test if f.type_test_labo else "-", styles['Normal']),
                Paragraph(f.service_labo or "-", styles['Normal']),
                Paragraph(f.recommandations or "-", styles['Normal'])
            ])

        table2 = Table(rows, colWidths=[4*cm, 3*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 3*cm, 3*cm, 5*cm], repeatRows=1)
        table2.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.grey),
            ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 7),
            ('GRID', (0,0), (-1,-1), 0.5, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ]))
        content.extend([Spacer(1, 12), table2, PageBreak()])

    content.append(Paragraph("3. Détail par localité et par maladies :", styles['Heading2']))

    details = [[
        "Localité (Commune)", "Maladie", "Sensibles", "Malades", "Morts", "Vaccinés", "Traités",
        "Quarantaines", "Abattus", "Mesures"
    ]]

    for f in foyers:
        localisation = f"{f.localite}\n({f.commune.Nom})"
        details.append([
            Paragraph(localisation, styles['Normal']),
            Paragraph(f.maladie.Maladie, styles['Normal']),
            f.effectif_troupeau, f.nbre_sujets_malade, f.nbre_sujets_morts,
            f.nbre_sujets_vaccines, f.nbre_sujets_traites,
            f.nbre_sujets_en_quarantaine, f.nbre_sujets_abattus,
            Paragraph(", ".join(f.mesure_controle or []), styles['Normal']),
           
        ])

    table3 = Table(details, colWidths=[4*cm, 3*cm, 2*cm, 2*cm, 2*cm, 2*cm, 2*cm, 2*cm, 2*cm, 4*cm, 3*cm], repeatRows=1)
    table3.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.darkgrey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 7),
        ('GRID', (0,0), (-1,-1), 0.5, colors.black),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    content.append(table3)
        # ✅ Ajouter la carte des foyers (via folium + selenium)
    from reportlab.platypus import Paragraph, Spacer, Image, PageBreak, KeepTogether
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import A4, landscape
    from PyPDF2 import PdfReader, PdfWriter
    import tempfile
    import os
    import time

    try:
        # ✅ Générer la carte HTML avec folium
        carte_html = generer_carte_foyers(foyers)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as f:
            f.write(carte_html.encode("utf-8"))
            f.flush()

            options = Options()
            options.headless = True
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--window-size=1400,700")

            driver = webdriver.Chrome(options=options)
            driver.get(f"file://{f.name}")
            time.sleep(3)

            png_path = os.path.join(tempfile.gettempdir(), "carte_foyers.png")
            driver.save_screenshot(png_path)
            driver.quit()

        # ✅ Création du bloc carte avec titre + image + légende sur une seule page
        carte_title = Paragraph("Carte des foyers zoosanitaires (Niger, {:%d/%m/%Y})".format(end_date), styles['Heading2'])
        carte_image = Image(png_path, width=800, height=400)
        carte_legend = Paragraph("Légende : chaque cercle correspond à un foyer, coloré par maladie. L’échelle est fixe.", styles['Normal'])

        bloc_carte = KeepTogether([
            carte_title,
            Spacer(1, 6),
            carte_image,
            Spacer(1, 6),
            carte_legend
        ])

        content.append(bloc_carte)
        content.append(PageBreak())

    except Exception as e:
        content.append(Paragraph(f"Erreur lors de la génération de la carte : {e}", styles['Normal']))

        

    doc.build(content)



def generer_bulletin(request):
    form = PeriodeRapportForm(request.POST or None)
    foyers = None
    start_date = None
    end_date = None
    error_message = None

    if request.method == 'POST' and form.is_valid():
        periode_type = form.cleaned_data['periode_type']
        annee = int(form.cleaned_data['annee'])
        today = date.today()
        region_id = request.session.get('region_id')
        departement_id = request.session.get('departement_id')

        def get_date_range():
            if periode_type == 'Hebdomadaire' and form.cleaned_data.get('semaine'):
                semaine = int(form.cleaned_data['semaine'])
                start = datetime.strptime(f'{annee}-W{semaine}-1', "%Y-W%U-%w").date()
                end = min(start + timedelta(days=6), today)
                return start, end

            elif periode_type == 'Mensuel' and form.cleaned_data.get('mois'):
                mois = int(form.cleaned_data['mois'])
                start = date(annee, mois, 1)
                end = (start + timedelta(days=31)).replace(day=1) - timedelta(days=1)
                return start, min(end, today)

            elif periode_type == 'Trimestriel' and form.cleaned_data.get('trimestre'):
                trimestre = int(form.cleaned_data['trimestre'])
                start_end_map = {
                    1: (date(annee, 1, 1), date(annee, 3, 31)),
                    2: (date(annee, 4, 1), date(annee, 6, 30)),
                    3: (date(annee, 7, 1), date(annee, 9, 30)),
                    4: (date(annee, 10, 1), date(annee, 12, 31)),
                }
                start, end = start_end_map.get(trimestre, (None, None))
                return start, min(end, today)

            elif periode_type == 'Semestriel' and form.cleaned_data.get('semestre'):
                semestre = int(form.cleaned_data['semestre'])
                start = date(annee, 1, 1) if semestre == 1 else date(annee, 7, 1)
                end = date(annee, 6, 30) if semestre == 1 else date(annee, 12, 31)
                return start, min(end, today)

            elif periode_type == 'Annuel':
                return date(annee, 1, 1), min(date(annee, 12, 31), today)

            return None, None

        def get_filtered_foyers(start, end):
            queryset = Foyer.objects.filter(date_rapportage__range=(start, end))
            if region_id:
                queryset = queryset.filter(region=region_id)
            if departement_id:
                queryset = queryset.filter(departement=departement_id)
            return queryset

        # Calcul de la période et filtrage
        start_date, end_date = get_date_range()

        if start_date and end_date and start_date <= today:
            foyers = get_filtered_foyers(start_date, end_date)
        else:
            error_message = "Erreur : Veuillez sélectionner une période valide."

        # Génération du PDF si tout est OK
        if error_message is None:
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'inline; filename="bulletin_{periode_type}_{start_date.strftime("%Y%m%d")}_{end_date.strftime("%Y%m%d")}.pdf"'
            buffer = BytesIO()

            # Appel à la fonction qui construit le contenu du PDF
            generer_contenu_pdf_bulletin(
                buffer=buffer,
                foyers=foyers,
                start_date=start_date,
                end_date=end_date,
                periode_type=periode_type,
                region_id=region_id,
                departement_id=departement_id
            )

            pdf = buffer.getvalue()
            buffer.close()
            response.write(pdf)
            return response

    return render(request, 'Foyer/bulletin.html', {
        'form': form,
        'error_message': error_message
    })

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance','Directeur de la Santé Animale')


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
    region_session = request.session.get('region_id')
    departement_session = request.session.get('departement_id')
    filtres = get_filtre_session(region_session, departement_session) if region_session or departement_session else Q()

    foyers = Foyer.objects.filter(filtres).select_related(
        'region', 'departement', 'commune', 'maladie', 'espece',
        'laboratoire', 'type_test_labo', 'maladie_vaccination'
    )

    start_date = end_date = error_message = None
    maladieSelectione = regionSelectione = 0

    form = PeriodeRapportForm(request.POST or None, region_session=region_session)
    if request.method == 'POST' and form.is_valid():
        periode_type = form.cleaned_data['periode_type']
        annee = int(form.cleaned_data['annee'])
        maladieSelectione = form.cleaned_data.get('maladie') or 0
        regionSelectione = form.cleaned_data.get('region') or 0
        start_date, end_date = calculate_date_range(periode_type, annee, form, date.today())
        foyers = apply_filters(foyers, start_date, end_date, maladieSelectione, regionSelectione)

    # Graphiques serveur uniquement si foyers présents
    chart_data = generate_foyers_by_commune_chart(foyers) if foyers.exists() else None
    chart_data2 = generate_foyers_by_maladie_chart(foyers) if foyers.exists() else None
    chart_data3 = generate_monthly_trend_chart(foyers) if foyers.exists() else None
    chart_data4 = generate_histogram_by_month_chart(foyers) if foyers.exists() else None
    chart_data5 = generate_foyer_per_departement(foyers) if foyers.exists() else None
    char_region_radar = generate_foyers_by_region_radar_chart(foyers) if foyers.exists() else None
    char_region_donut_chart = generate_foyers_by_region_donut_chart(foyers) if foyers.exists() else None
    char_depart_stacked = generate_foyer_per_departement_stacked_area_chart(foyers) if foyers.exists() else None

    maladie_summary = generate_maladie_summary_table(foyers)
    maladie_summary_commune = generate_maladie_summary_commune(foyers)

    # Agrégats
    aggregates = foyers.aggregate(
        total_troupeau=Sum('effectif_troupeau'),
        total_malades=Sum('nbre_sujets_malade'),
        total_morts=Sum('nbre_sujets_morts'),
        total_traite=Sum('nbre_sujets_traites'),
    )

    total_foyers = foyers.count()
    nbre_kbt = foyers.filter(chiffre_kbt=True).count()
    nbre_foyer_prev = foyers.filter(prelevement_envoye__in=['OUI', 'oui']).count()
    nbre_foyer_resultat = foyers.filter(resultat_laboratoire__in=['OUI', 'oui']).count()
    total_troupeau = aggregates['total_troupeau'] or 0
    total_malades = aggregates['total_malades'] or 0
    total_morts = aggregates['total_morts'] or 0
    total_traite = aggregates['total_traite'] or 0

    TauxKBT = math.ceil((nbre_kbt / total_foyers) * 100) if total_foyers else 0
    TauxPrev = math.ceil((nbre_foyer_prev / total_foyers) * 100) if total_foyers else 0
    TauxResultat = math.ceil((nbre_foyer_resultat / total_foyers) * 100) if total_foyers else 0

    taux_letalite = (total_morts / total_malades) * 100 if total_malades else 0
    taux_morbidite = (total_malades / total_troupeau) * 100 if total_troupeau else 0
    taux_mortalite = (total_morts / total_troupeau) * 100 if total_troupeau else 0

    # Graphe taux (matplotlib)
    labels = ['Létalité', 'Morbidité', 'Mortalité']
    values = [taux_letalite, taux_morbidite, taux_mortalite]

    plt.figure(figsize=(6.5, 4))
    plt.bar(labels, values, color=['red', 'blue', 'green'])
    plt.xlabel('Taux')
    plt.ylabel('Pourcentage')
    plt.title('Situation épidémiologique de la maladie')
    plt.ylim(0, 100)
    for i, value in enumerate(values):
        plt.text(i, value + 1, f'{value:.2f}%', ha='center')

    buf = io.BytesIO()
    plt.savefig(buf, format='png')
    plt.close()
    buf.seek(0)
    Graph_taux = base64.b64encode(buf.read()).decode('utf-8')
    buf.close()

    # Délais moyens
    foyers_with_delivery_dates = foyers.filter(date_envoi_prelevement__isnull=False, date_reception_prelevement__isnull=False)
    avg_delivery = foyers_with_delivery_dates.annotate(
        delivery_delay=ExpressionWrapper(F('date_reception_prelevement') - F('date_envoi_prelevement'), output_field=DurationField())
    ).aggregate(avg=Avg('delivery_delay'))['avg'] or timedelta(0)

    foyers_with_result_dates = foyers.filter(date_reception_prelevement__isnull=False, date_resultat__isnull=False)
    avg_result = foyers_with_result_dates.annotate(
        result_delay=ExpressionWrapper(F('date_resultat') - F('date_reception_prelevement'), output_field=DurationField())
    ).aggregate(avg=Avg('result_delay'))['avg'] or timedelta(0)

    average_delivery_delay = f"{avg_delivery.days} jours et {avg_delivery.seconds // 3600} heures"
    average_result_delay = f"{avg_result.days} jours et {avg_result.seconds // 3600} heures"

    from Region.models import Region
    region = Region.objects.filter(id=region_session)
    map_html = generer_carte_foyers(foyers)
    resultats = calcul_indicateurs_foyers(foyers)

    context = {
        'form': form,
        'foyers': foyers,
        'map_html': map_html,
        'resultats': resultats,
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
        'TauxResultat': TauxResultat,
        'taux_letalite': taux_letalite,
        'taux_morbidite': taux_morbidite,
        'taux_mortalite': taux_mortalite,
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
            'Nb Échantillons Non conformes', 'Absence de Réactifs','Recommandations', 'Fichier Résultat', 'Chiffre KBT', 'ID Kobo'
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
                foyer.recommandations,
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

    # ✅ Centrage automatique sur les foyers ou défaut Niger
    if coords:
        moyenne_lat = sum(lat for lat, lon in coords) / len(coords)
        moyenne_lon = sum(lon for lat, lon in coords) / len(coords)
        m = Map(location=[moyenne_lat, moyenne_lon], zoom_start=6, control_scale=True)
    else:
        m = Map(location=[17.6078, 8.0817], zoom_start=6, control_scale=True)

    # ✅ Fond clair avec noms de villes
    TileLayer(
        tiles='https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png',
        attr='&copy; <a href="https://carto.com/">CartoDB</a>',
        name='CartoDB Positron (Labels)',
        control=False
    ).add_to(m)

    # ✅ Ajouter GeoJSON contour Niger
    countries_path = os.path.join('static', 'geo', 'countries.geojson')
    if os.path.exists(countries_path):
        with open(countries_path, 'r', encoding='utf-8') as f:
            geo_data = json.load(f)

        niger_feature = next(
            (feature for feature in geo_data['features']
             if feature['properties'].get('ADMIN') == 'Niger' or feature['properties'].get('name') == 'Niger'),
            None
        )

        if niger_feature:
            GeoJson(
                niger_feature,
                name='Niger',
                style_function=lambda x: {
                    'fillColor': '#ffffff',
                    'color': '#000000',
                    'weight': 2,
                    'fillOpacity': 0.1
                }
            ).add_to(m)

    # ✅ Couleurs par maladie
    unique_maladies = list(foyers_par_maladie.keys())
    colormap = cm.get_cmap('tab20', len(unique_maladies))
    maladie_colors = {
        maladie: mcolors.to_hex(colormap(i)) for i, maladie in enumerate(unique_maladies)
    }

    # ✅ Légende HTML
    legend_html = '<div style="position: fixed; bottom: 300px; left: 50px; width: 230px; background-color: white; z-index:9999; font-size:14px; border:2px solid grey; padding: 10px;">'
    legend_html += '<b>Légende des Maladies</b><br>'
    for maladie, color in maladie_colors.items():
        nombre_foyers = len(foyers_par_maladie[maladie])
        legend_html += f'<i style="background:{color};width:16px;height:16px;display:inline-block;margin-right:5px;"></i> {maladie} ({nombre_foyers})<br>'
    legend_html += '</div>'
    m.get_root().html.add_child(Element(legend_html))

    # ✅ Cercles foyers avec rayon amélioré
    for maladie, foyers_list in foyers_par_maladie.items():
        for foyer in foyers_list:
            if foyer.latitude and foyer.longitude:
                commune_nom = foyer.commune.Nom if hasattr(foyer.commune, 'Nom') else foyer.commune
                region_nom = foyer.region.Nom if hasattr(foyer.region, 'Nom') else foyer.region
                Circle(
                    location=[foyer.latitude, foyer.longitude],
                    radius=15000,
                    color=maladie_colors[maladie],
                    fill=True,
                    fill_color=maladie_colors[maladie],
                    popup=(f"<b>Maladie :</b> {maladie}<br>"
                           f"<b>Localisation :</b> {foyer.localite} ({commune_nom}, {region_nom})<br>"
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

