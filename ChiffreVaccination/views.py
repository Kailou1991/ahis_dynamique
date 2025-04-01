
from django.contrib import messages
import plotly.express as px
import matplotlib
matplotlib.use('Agg')
import pandas as pd
import datetime
import io
import base64
from io import BytesIO
from collections import Counter
import matplotlib.pyplot as plt
from django.db.models import Count
from django.db.models.functions import TruncMonth
import math
import folium
import uuid
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from django.db.models import Sum,Func

import matplotlib.cm as cm
from django.views.decorators.csrf import csrf_exempt
import plotly.express as px
from django.db.models import Sum, F, ExpressionWrapper, FloatField,Q
from .models import Espece,ChiffreVaccination
from .form import ChiffreVaccinationForm
from django.shortcuts import render, redirect, get_object_or_404
from rest_framework import viewsets
from .serializers import ChiffreVaccinationSerializer
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from data_initialization.decorators import group_required
from django.db.models import Sum, F, ExpressionWrapper, FloatField
import plotly.express as px
import plotly.graph_objects as go
from .models import ChiffreVaccination,Departement
from ObjectifVaccination.models import ObjectifVaccination
from Maladie.models import Maladie
from Espece.models import Espece
from Region.models import Region
from Campagne.models import Campagne
import json
import pandas as pd
import matplotlib.pyplot as plt
import io
import base64
import urllib.parse
import openpyxl
from django.http import HttpResponse
from django.shortcuts import get_object_or_404





#from django.contrib.auth.decorators import login_required
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def ajouter_chiffre_vaccination(request):
   traiter_donnees_kobo(request)

   data_list, fetch_messages = fetch_data_from_kobo(request)  # Récupérer les données et les messages
   messages=None
   messages= fetch_messages if fetch_messages else []

   if data_list:
    insertion_messages = inserer_donnees_vaccination(data_list)  # Récupérer les messages de la fonction
    messages.extend(insertion_messages)

    if request.method == 'POST':
        form = ChiffreVaccinationForm(request.POST, user=request.user, session=request.session)
        if form.is_valid():
            form.save()
            return redirect('list_chiffre_vaccination') 
        else:
            messages.append(form.errors)  # Ajouter les erreurs du formulaire aux messages
    else:
        form = ChiffreVaccinationForm(user=request.user, session=request.session)
    
    return render(request, 'chiffreVaccination/ajout_chiffre.html', {'form': form, 'messages': messages})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Animateur de la Surveillance')

class ChiffreVaccinationViewSet(viewsets.ModelViewSet):
    queryset = ChiffreVaccination.objects.all()
    serializer_class = ChiffreVaccinationSerializer
#####################calcul des taux #############################################################
def calculer_taux_realisationDP(maladie, region_id=None, campagne=None):
    try:
        filters = {}

        if campagne:
            filters["campagne"] = campagne
        if maladie:
            filters["maladie"] = maladie
        if region_id:
            filters["region"] = region_id

        total_objectifs = ObjectifVaccination.objects.filter(**filters).aggregate(Sum("objectif"))["objectif__sum"] or 0
        
        total_vaccinations = ChiffreVaccination.objects.filter(**filters).aggregate(Sum("effectif_vacciné"))["effectif_vacciné__sum"] or 0

        return round((total_vaccinations / total_objectifs * 100), 2) if total_objectifs > 0 else 0
    
    except ZeroDivisionError:
        return 0
    except Exception as e:
        print(f"❌ Erreur lors du calcul du taux de réalisation : {e}")
        return 0
    

def taux_rapport_kbt(request, campagne=None, region=None, maladie=None, espece=None):
    # Filtrer les données en fonction des paramètres
    vaccinations = ChiffreVaccination.objects.all()
    
    if campagne:
        vaccinations = vaccinations.filter(campagne=campagne)
    if region:
        vaccinations = vaccinations.filter(region=region)
    if maladie:
        vaccinations = vaccinations.filter(maladie=maladie)
    if espece:
        vaccinations = vaccinations.filter(espece=espece)
    
    # Filtrer par departement_id et region_id de la session
    departement_id = request.session.get('departement_id')
    region_id = request.session.get('region_id')
    
    if departement_id:
        vaccinations = vaccinations.filter(departement=departement_id)
    if region_id:
        vaccinations = vaccinations.filter(region=region_id)

    # Calculer le taux de rapport KBT
    total_vaccinations = vaccinations.count()
    total_reports = vaccinations.filter(chiffre_kbt=True).count()
    
    taux_kbt = (total_reports / total_vaccinations) * 100 if total_vaccinations > 0 else 0

    return taux_kbt



import pandas as pd

def generate_synthese(campagne=None, maladie=None, espece=None, region=None):
    # Récupérer les données de la base de données
    vaccinations = ChiffreVaccination.objects.values(
        'campagne__Campagne', 'maladie__Maladie', 'espece__Espece', 
        'region__Nom', 'departement__Nom', 'code_equipe', 
        'effectif_vacciné', 'effectif_marqué', 'nombre_eleveur', 
        'doses_perdus_PPR', 'doses_perdus_PPCB'
    )

    # Appliquer les filtres si des paramètres sont passés
    if campagne:
        vaccinations = vaccinations.filter(campagne=campagne)
    if maladie:
        vaccinations = vaccinations.filter(maladie=maladie)
    if espece:
        vaccinations = vaccinations.filter(espece=espece)
    if region:
        vaccinations = vaccinations.filter(region=region)

    # Vérifier si la requête retourne des résultats
    if not vaccinations.exists():
        return pd.DataFrame()  # Retourner un DataFrame vide pour éviter KeyError

    # Convertir les données en DataFrame
    df_vaccinations = pd.DataFrame(list(vaccinations))

    # Vérifier que les colonnes attendues existent bien
    expected_columns = {
        'campagne__Campagne', 'maladie__Maladie', 'espece__Espece',
        'region__Nom', 'departement__Nom', 'code_equipe',
        'effectif_vacciné', 'effectif_marqué', 'nombre_eleveur',
        'doses_perdus_PPR', 'doses_perdus_PPCB'
    }

    if not expected_columns.issubset(df_vaccinations.columns):
        print("Colonnes manquantes:", expected_columns - set(df_vaccinations.columns))
        return pd.DataFrame()  # Retourner un DataFrame vide si les colonnes sont absentes

    # Grouper les données par Campagne, Maladie, Espèce, Région, Département et Équipe
    df_synthese = df_vaccinations.groupby([
        'campagne__Campagne', 'maladie__Maladie', 'espece__Espece', 
        'region__Nom', 'departement__Nom', 'code_equipe'
    ]).agg({
        'effectif_vacciné': 'sum',
        'effectif_marqué': 'sum',
        'nombre_eleveur': 'sum',
        'doses_perdus_PPR': 'sum',
        'doses_perdus_PPCB': 'sum'
    }).reset_index()

    return df_synthese




# Charger les données
def load_vaccination_data(request, campagne=None, region=None, maladie=None, espece=None):
    departement_id = request.session.get('departement_id')
    region_id = request.session.get('region_id')
    
    objectifs = ObjectifVaccination.objects.values(
        'campagne', 'maladie', 'region', 'espece', 'objectif'
    )
    vaccinations = ChiffreVaccination.objects.values(
        'date_vaccination', 'maladie', 'region', 'espece', 'effectif_vacciné'
    )

    if campagne:
        objectifs = objectifs.filter(campagne=campagne)
        vaccinations = vaccinations.filter(campagne=campagne)
    if region:
        objectifs = objectifs.filter(region=region)
        vaccinations = vaccinations.filter(region=region)
    if maladie:
        objectifs = objectifs.filter(maladie=maladie)
        vaccinations = vaccinations.filter(maladie=maladie)
    if espece:
        objectifs = objectifs.filter(espece=espece)
        vaccinations = vaccinations.filter(espece=espece)
    
    # Filtrer par departement_id et region_id de la session
    if departement_id:
        objectifs = objectifs.filter(departement=departement_id)
        vaccinations = vaccinations.filter(departement=departement_id)
    if region_id:
        objectifs = objectifs.filter(region=region_id)
        vaccinations = vaccinations.filter(region=region_id)

    df_objectifs = pd.DataFrame(list(objectifs))
    df_vaccinations = pd.DataFrame(list(vaccinations))

    # Convertir la colonne 'date_vaccination' en datetime
    if not df_vaccinations.empty:
        df_vaccinations['date_vaccination'] = pd.to_datetime(df_vaccinations['date_vaccination'], errors='coerce')

    return df_objectifs, df_vaccinations


def fig_to_base64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    buf.seek(0)
    return 'data:image/png;base64,' + urllib.parse.quote(base64.b64encode(buf.read()).decode())

def get_tendance_mensuelle(df_vaccinations):
    df_vaccinations['month'] = df_vaccinations['date_vaccination'].dt.to_period('M')
    monthly_vaccinations = df_vaccinations.groupby('month')['effectif_vacciné'].sum()

    fig, ax = plt.subplots()
    monthly_vaccinations.plot(ax=ax)
    ax.set_title('Tendance Mensuelle des Vaccinations')
    ax.set_xlabel('Mois')
    ax.set_ylabel('')
    for i, value in enumerate(monthly_vaccinations):
        ax.text(i, value, str(value), ha='center')

    return fig_to_base64(fig)



import matplotlib.cm as cm
import numpy as np

import matplotlib.pyplot as plt
from matplotlib import cm

def get_vaccination_par_region(df_vaccinations):
    # Vérifier si 'region' contient des IDs et faire une jointure pour récupérer les noms des régions
    if 'region' in df_vaccinations.columns and df_vaccinations['region'].dtype == 'int64':
        region_mapping = pd.DataFrame(list(Region.objects.values('id', 'Nom')))
        df_vaccinations = df_vaccinations.merge(region_mapping, left_on='region', right_on='id', how='left')
        df_vaccinations.drop(columns=['region', 'id'], inplace=True)  # Supprimer les colonnes inutiles

    # Grouper par nom de région et sommer les effectifs vaccinés
    region_vaccinations = df_vaccinations.groupby('Nom')['effectif_vacciné'].sum()

    # Générer des couleurs différentes pour chaque barre
    colors = cm.get_cmap('tab10', len(region_vaccinations))  # Palette de couleurs

    # Création du graphique avec les dimensions spécifiées
    fig, ax = plt.subplots(figsize=(12, 8))  # Taille de la figure (width=12, height=8)
    bars = ax.bar(region_vaccinations.index, region_vaccinations, color=[colors(i) for i in range(len(region_vaccinations))])

    # Personnalisation du graphique
    ax.set_title('Vaccination par Région')
    ax.set_xlabel('Région')
    ax.set_ylabel('')  # Supprimer le label de l'axe Y
    ax.yaxis.set_visible(False)  # Masquer l'axe Y

    # Ajustement des étiquettes de l'axe X pour éviter le chevauchement
    ax.set_xticklabels(region_vaccinations.index, rotation=45, ha='right', fontsize=10)  # Rotation de 45° et alignement à droite
    plt.xticks(rotation=45, ha='right')  # Rotation et alignement

    # Ajouter les valeurs au-dessus des barres avec séparateurs de milliers (espace)
    for bar, value in zip(bars, region_vaccinations):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), f"{value:,.0f}".replace(",", " "), 
                ha='center', va='bottom', fontsize=9, fontweight='bold')

    plt.tight_layout()  # Ajuster les espacements pour éviter le chevauchement

    return fig_to_base64(fig)



def get_repartition_espece(df_vaccinations):
    try:
        # Vérifier si 'espece' est présent et contient des IDs numériques
        if 'espece' in df_vaccinations.columns and pd.api.types.is_integer_dtype(df_vaccinations['espece']):
            espece_mapping = pd.DataFrame(list(Espece.objects.values('id', 'Espece')))
            
            # Vérifier si la table Espece n'est pas vide
            if espece_mapping.empty:
                raise ValueError("La table Espece est vide, impossible de faire la jointure.")

            df_vaccinations = df_vaccinations.merge(espece_mapping, left_on='espece', right_on='id', how='left')
            df_vaccinations.drop(columns=['espece', 'id'], inplace=True)  # Supprimer les colonnes inutiles

        # Vérifier si la colonne 'Espece' existe après la jointure
        if 'Espece' not in df_vaccinations.columns:
            raise KeyError("La colonne 'Espece' est absente après la jointure.")

        # Grouper par nom d'espèce et sommer les effectifs vaccinés
        espece_vaccinations = df_vaccinations.groupby('Espece')['effectif_vacciné'].sum().fillna(0)

        # Vérifier si le DataFrame est vide après le groupby
        if espece_vaccinations.empty:
            raise ValueError("Aucune donnée disponible pour la répartition par espèce.")

        # Création du graphique en camembert
        fig, ax = plt.subplots()

        espece_vaccinations.plot(kind='pie', ax=ax, autopct='%1.1f%%', startangle=90, cmap='tab10')

        # Personnalisation du graphique
        ax.set_title('Répartition par Espèce')
        ax.set_ylabel('')  # Supprimer le label de l'axe Y
        ax.set_xlabel('')  # Supprimer le label de l'axe X

        return fig_to_base64(fig)
    
    except KeyError as ke:
        print(f"Erreur : Colonne manquante - {ke}")
    except ValueError as ve:
        print(f"Erreur : {ve}")
    except Exception as e:
        print(f"Erreur inattendue : {e}")

    return None  # Retourner None en cas d'erreur pour éviter un crash



def get_performance_region(maladie_id, campagne_id):
    try:
        # Récupérer les noms complets de la maladie et de la campagne
        maladie_obj = Maladie.objects.get(id=maladie_id)
        campagne_obj = Campagne.objects.get(id=campagne_id)
        maladie_nom = maladie_obj.Maladie
        campagne_nom = campagne_obj.Campagne

        # Récupération des objectifs par région
        objectifs = (
            ObjectifVaccination.objects.filter(maladie_id=maladie_id, campagne_id=campagne_id)
            .values("region__Nom")  # Utilisation du nom de la région
            .annotate(total_objectif=Sum("objectif"))
        )

        # Récupération des vaccinations par région
        vaccinations = (
            ChiffreVaccination.objects.filter(maladie_id=maladie_id, campagne_id=campagne_id)
            .values("region__Nom")  # Utilisation du nom de la région
            .annotate(total_vacciné=Sum("effectif_vacciné"))
        )

        # Conversion en DataFrame pandas
        df_objectifs = pd.DataFrame(list(objectifs)).rename(columns={"region__Nom": "region"})
        df_vaccinations = pd.DataFrame(list(vaccinations)).rename(columns={"region__Nom": "region"})

        # Fusionner les résultats
        df_merged = df_objectifs.merge(df_vaccinations, on="region", how="left").fillna(0)

        # Calcul du taux de réalisation par région
        df_merged["taux_réalisation"] = (
            df_merged["total_vacciné"] / df_merged["total_objectif"] * 100
        ).round(2)

        # Tri des données par taux de réalisation décroissant
        df_merged = df_merged.sort_values(by="taux_réalisation", ascending=False)

        # Création du graphique avec une couleur unique par région
        fig, ax = plt.subplots(figsize=(12, 6))
        colors = sns.color_palette("husl", len(df_merged))  # Générer des couleurs uniques
        bars = ax.bar(df_merged["region"], df_merged["taux_réalisation"], color=colors, edgecolor="black")

        # Ajout des valeurs sur les barres
        for bar in bars:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1,
                f"{bar.get_height():.1f}%",
                ha="center",
                va="bottom",
                fontsize=10,
            )

        # Titres et labels
        ax.set_title(f"Taux de Réalisation par Région ({maladie_nom} - {campagne_nom})", fontsize=14)
        ax.set_xlabel("Région", fontsize=12)
        ax.set_ylabel("Taux de Réalisation (%)", fontsize=12)
        ax.set_ylim(0, 100)

        # Rotation des labels pour lisibilité
        plt.xticks(rotation=45, ha="right")

        return fig_to_base64(fig)

    except Exception as e:
        print(f"❌ Erreur lors de la génération du graphique : {e}")
        return None


from django.db.models import Q

def get_totals(request, selected_campagne=None, selected_region=None, selected_maladie=None, selected_espece=None):
    filters = Q()
    
    if selected_campagne:
        filters &= Q(campagne=selected_campagne)
    if selected_region:
        filters &= Q(region=selected_region)
    if selected_maladie:
        filters &= Q(maladie=selected_maladie)
    if selected_espece:
        filters &= Q(espece=selected_espece)
    
    # Filtrer par departement_id et region_id de la session
    departement_id = request.session.get('departement_id')
    region_id = request.session.get('region_id')
    
    if departement_id:
        filters &= Q(departement=departement_id)
    if region_id:
        filters &= Q(region=region_id)
   
    total_vaccine = ChiffreVaccination.objects.filter(filters).aggregate(Sum('effectif_vacciné'))['effectif_vacciné__sum'] or 0
    total_marked = ChiffreVaccination.objects.filter(filters).aggregate(Sum('effectif_marqué'))['effectif_marqué__sum'] or 0
    total_eleveur=ChiffreVaccination.objects.filter(filters).aggregate(Sum('nombre_eleveur'))['nombre_eleveur__sum'] or 0
    dose_perdu_PPR=ChiffreVaccination.objects.filter(filters).aggregate(Sum('doses_perdus_PPR'))['doses_perdus_PPR__sum'] or 0
    dose_perdu_PPCB=ChiffreVaccination.objects.filter(filters).aggregate(Sum('doses_perdus_PPCB'))['doses_perdus_PPCB__sum'] or 0
 
    return total_vaccine, total_marked,dose_perdu_PPR,total_eleveur,dose_perdu_PPCB

# 📌 **Vue du Tableau de Bord**
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def tableau_de_bord(request):
    selected_campagne = request.POST.get('campagne')
    selected_maladie = request.POST.get('maladie')
    selected_region = request.POST.get('region')
    selected_espece = request.POST.get('espece')
    region_id = request.session.get('region_id')
    departement_id = request.session.get('departement_id')

    if region_id:
         selected_region=region_id

    df_objectifs, df_vaccinations = load_vaccination_data(request,
        campagne=selected_campagne,
        region=selected_region,
        maladie=selected_maladie,
        espece=selected_espece
    )

    # Calculer le taux de rapport KBT avec les filtres
    taux_kbt = taux_rapport_kbt(request,
        campagne=selected_campagne,
        region=selected_region,
        maladie=selected_maladie,
        espece=selected_espece
    )
    ###synthese par equipe
    syntheseDepartement=generate_synthese(campagne=selected_campagne, maladie=selected_maladie, region=selected_region)
    
    # Convertir le DataFrame en une liste de dictionnaires
    data = syntheseDepartement.to_dict(orient='records')

    # Renommer les clés pour éviter les "__"
    for row in data:
        row["Campagne"] = row.pop("campagne__Campagne", "")
        row["Maladie"] = row.pop("maladie__Maladie", "")
        row["Espèce"] = row.pop("espece__Espece", "")
        row["Région"] = row.pop("region__Nom", "")
        row["Département"] = row.pop("departement__Nom", "")
        row["Équipe"] = row.pop("code_equipe", "")
        row["EffectifVaccine"] = row.pop("effectif_vacciné", 0)
        row["EffectifMarque"] = row.pop("effectif_marqué", 0)
        row["Nombreeleveurs"] = row.pop("nombre_eleveur", 0)
        row["DosesPerduesPPR"] = row.pop("doses_perdus_PPR", 0)
        row["DosesPerduesPPCB"] = row.pop("doses_perdus_PPCB", 0)
    
    ppr_record = Maladie.objects.filter(Maladie="PPR").values('id').first()
    if ppr_record:
        ppr_id = ppr_record['id']
    else:
        ppr_id = None
    
   
    ppcb_record = Maladie.objects.filter(Maladie="PPCB").values('id').first()
    if ppcb_record:
        ppcb_id = ppcb_record['id']
    else:
        ppcb_id = None
    Taux_realisation_PPR=calculer_taux_realisationDP(ppr_id,region_id=selected_region,campagne=selected_campagne)
    Taux_realisation_PPCB=calculer_taux_realisationDP(ppcb_id,region_id=selected_region,campagne=selected_campagne)
    context = {
        'selected_campagne': selected_campagne,
        'selected_maladie': selected_maladie,
        'selected_region': selected_region,
        'selected_espece': selected_espece,
        'syntheseDepartement':data,
        'Taux_realisation_PPR':Taux_realisation_PPR,
        'Taux_realisation_PPCB':Taux_realisation_PPCB,
        'campagnes': Campagne.objects.all(),
        'maladies':Maladie.objects.filter(id__in=ChiffreVaccination.objects.values('maladie')).distinct(),
        'especes': Espece.objects.filter(id__in=ChiffreVaccination.objects.values('espece')).distinct(),
       
        'regions': Region.objects.filter(id=region_id) if region_id else Region.objects.all(),
        'nomcampagne':Campagne.objects.filter(id=selected_campagne or None).values('Campagne').first(),
        'nomregion':Region.objects.filter(id=selected_region or None).values('Nom').first(),
        'nommaladie':Maladie.objects.filter(id=selected_maladie or None).values('Maladie').first(),
        'nomespece':Espece.objects.filter(id=selected_espece or None).values('Espece').first(),
        'departement_nom':Departement.objects.filter(id=departement_id or None).values('Nom').first(),
        'taux_kbt': taux_kbt,  # Ajout du taux KBT au contexte
    }

    if not df_vaccinations.empty:
        total_vaccine, total_marked,dose_perdu_PPR,total_eleveur,dose_perdu_PPCB = get_totals(request, selected_campagne or None, selected_region or None, selected_maladie or None, selected_espece or None)
        marking_rate = (total_marked / total_vaccine * 100) if total_vaccine > 0 else 0
        context.update({
            'graph_tendance_mensuelle': get_tendance_mensuelle(df_vaccinations),
            'graph_vaccination_par_region': get_vaccination_par_region(df_vaccinations),
            'graph_repartition_espece': get_repartition_espece(df_vaccinations),
            'total_vaccine':total_vaccine or 0,
            'total_marked':total_marked or 0,
            'marking_rate':marking_rate or 0,
            'dose_perdu_PPR':dose_perdu_PPR or 0,
            'dose_perdu_PPCB':dose_perdu_PPCB or 0,
            'total_eleveur':total_eleveur or  0

            

        })

    
        context['graph_performance_campagne'] = get_performance_region(selected_maladie, selected_campagne)
        

    # Générer la synthèse
    if not df_vaccinations.empty:
        df_synthese = generate_synthese(selected_campagne,selected_maladie,selected_espece)
        context['table_synthese'] = df_synthese.to_dict(orient='records')

    return render(request, 'chiffreVaccination/vaccination_dashboard.html', context)


@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def vaccination_export(request):
    if request.method == "POST":
        # Récupération des filtres envoyés par POST
        campagne_id = request.POST.get("campagne")
        region_id = request.POST.get("region")

        # Récupération des valeurs de session
        session_departement_id = request.session.get("departement_id")
        session_region_id = request.session.get("region_id")

        # Filtrage efficace avec select_related pour optimiser les requêtes SQL
        queryset = ChiffreVaccination.objects.select_related(
            "campagne", "maladie", "espece", "region", "departement", "commune"
        )

        # Appliquer les filtres sans requêtes supplémentaires
        filters = {}
        if campagne_id:
            filters["campagne_id"] = campagne_id
        if region_id:
            filters["region_id"] = region_id
        if session_region_id:
            filters["region_id"] = session_region_id
        if session_departement_id:
            filters["departement_id"] = session_departement_id

        queryset = queryset.filter(**filters)

        # Extraction des données en une seule requête optimisée
        data = queryset.values_list(
            "id", "campagne__Campagne", "date_vaccination", "maladie__Maladie",
            "espece__Espece", "effectif_vacciné", "effectif_marqué",
            "region__Nom", "departement__Nom", "commune__Nom",
            "created_date", "updated_date", "deleted_date", "chiffre_kbt", "idkobo"
        )

        # Création du classeur Excel
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Vaccination Data"

        # Définition des en-têtes
        headers = [
            "ID", "Campagne", "Date de Vaccination", "Maladie", "Espèce",
            "Effectif Vacciné", "Effectif Marqué", "Région", "Département",
            "Commune", "Date de Création", "Date de Mise à Jour",
            "Date de Suppression", "Chiffre KBT", "ID Kobo"
        ]
        ws.append(headers)

        # Ajout des données optimisées en une seule boucle
        for row in data:
            ws.append([
                row[0], row[1] or "", row[2].strftime("%Y-%m-%d") if row[2] else "",
                row[3] or "", row[4] or "", row[5], row[6], row[7] or "",
                row[8] or "", row[9] or "",
                row[10].strftime("%Y-%m-%d %H:%M:%S") if row[10] else "",
                row[11].strftime("%Y-%m-%d %H:%M:%S") if row[11] else "",
                row[12].strftime("%Y-%m-%d %H:%M:%S") if row[12] else "",
                "Oui" if row[13] else "Non", row[14] or ""
            ])

        # Création de la réponse HTTP pour le téléchargement du fichier Excel
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="vaccination_data.xlsx"'

        # Enregistrement du fichier dans la réponse
        wb.save(response)
        return response

    else:
        # Chargement des campagnes et régions disponibles
        session_region_id = request.session.get("region_id")
        context = {
            'campagnes': Campagne.objects.only("id", "Campagne"),
            'regions': Region.objects.filter(id=session_region_id).only("id", "Nom") if session_region_id else Region.objects.only("id", "Nom"),
            'campagne_id': request.POST.get("campagne"),
            'region_id': request.POST.get("region"),
        }
        return render(request, 'chiffreVaccination/export_excel_vaccination.html', context)
    






###############################Fake data objectif et chiffre#########################""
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

# Fonction pour générer des objectifs de vaccination fictifs
def create_fictitious_objectifs_vaccination(n=200):
    campagne = Campagne.objects.get(id=1)
    maladies = Maladie.objects.all()
    
    for _ in range(n):
        maladie = random.choice(maladies)
        especes = maladie.Espece.all()  # Sélection des espèces associées à la maladie
        if not especes:
            continue
        espece = random.choice(especes)
        region = random.choice(Region.objects.all())
        departements = Departement.objects.filter(Region=region)
        if not departements:
            continue
        departement = random.choice(departements)
        communes = Commune.objects.filter(DepartementID=departement)
        if not communes:
            continue
        commune = random.choice(communes)
        
        effectif_eligible = random.randint(5000, 200000)
        objectif = random.randint(1000, effectif_eligible)

        ObjectifVaccination.objects.create(
            campagne=campagne,
            effectif_eligible=effectif_eligible,
            objectif=objectif,
            espece=espece,
            maladie=maladie,
            region=region,
            departement=departement,
            commune=commune,
            user=None
        )
        print(f"Objectif de vaccination ajouté: {espece} contre {maladie} pour {objectif} individus.")

# Fonction pour générer des chiffres de vaccination fictifs
def create_fictitious_chiffres_vaccination(n=200):
    campagne = Campagne.objects.get(id=1)
    maladies = Maladie.objects.all()
    
    for _ in range(n):
        maladie = random.choice(maladies)
        especes = maladie.Espece.all()  # Sélection des espèces associées à la maladie
        if not especes:
            continue
        espece = random.choice(especes)
        region = random.choice(Region.objects.all())
        departements = Departement.objects.filter(Region=region)
        if not departements:
            continue
        departement = random.choice(departements)
        communes = Commune.objects.filter(DepartementID=departement)
        if not communes:
            continue
        commune = random.choice(communes)
        
        date_vaccination = timezone.now() - timedelta(days=random.randint(0, 365))
        effectif_vacciné = random.randint(1000, 200000)
        effectif_marqué = random.randint(0, effectif_vacciné)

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
            user=None,
        )
        print(f"Chiffre de vaccination ajouté: {effectif_vacciné} vaccinés pour {maladie} le {date_vaccination.strftime('%Y-%m-%d')}.")

############################inserer des données de kobo########################################


from django.utils.dateparse import parse_date
import requests
from django.db import transaction

import requests
from data_initialization.models import*
def get_kobo_credentials(user):
    """Récupère les URLs et tokens pour tous les formulaires KoboToolbox d'un utilisateur donné."""
    try:
        config = KoboToolboxConfig.objects.get(user=user)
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
                 "objectif": {
                    "api_url": f"{config.kobo_url}/assets/{config.uid_form_objectif_vaccination}/submissions/?format=json",
                    "token": config.token_form_objectif_vaccination,
                },
            }
        }
    except KoboToolboxConfig.DoesNotExist:
        return None
#####################vaccination###################################### 
def fetch_data_from_kobo(request):
    # Exemple d'utilisation
    KOBO_API_URL=None
    KOBO_TOKEN=None
    user = user = request.user
    credentials = get_kobo_credentials(user)
    print('credentials:::::::')
    print(user)
    if credentials:
        KOBO_API_URL = credentials["forms"]["vaccination"]["api_url"]
        KOBO_TOKEN = credentials["forms"]["vaccination"]["token"]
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


def get_or_create_campagne(date_vaccination):
    year = date_vaccination.year
    if date_vaccination.month >= 12:  
        campagne_name = f"{year}-{year + 1}"
    else:
        campagne_name = f"{year - 1}-{year}"
    
    campagne, created = Campagne.objects.get_or_create(Campagne=campagne_name)
    return campagne

from django.db import transaction
import re
import unicodedata

# Dictionnaire de correspondance des noms de maladies
MALADIE_MAPPING = {
    "fi_vre_de_la_vall_e_du_rift": "FIÈVRE DE LA VALLÉE DU RIFT",
    "ppr": "PPR",
    "ppcb": "PPCB",
    "charbon_bact_ridien": "CHARBON BACTÉRIDEN",
    "charbon_sympto": "CHARBON SYMPTOMATIQUE",
    "dncb": "DNCB",
    "Dermatose nodulaire":"DNCB",
    "Dermatose":"DNCB",
    "Variole caprine":"Variole",
    "Variole":"Variole",
    'PeripneumonieContagieuseBovine':"PPCB",
    'PeripneumonieContagieuseOvine':'PPCB',
    'PeripneumonieContagieuseCaprine': 'PPCB',
    'PestePetitsRuminantsCaprine':'PPR',
    'PestePetitsRuminantsOvine':'PPR',
    'PasteurelloseCaprine':'Pasteurellose',
    'PasteurelloseOvine': 'Pasteurellose',
    'PasteurelloseBovine': 'Pasteurellose',
    'CharbonBactéridienOvine': 'Charbon Bactéridien',
    'CharbonBactéridienCaprine' : 'Charbon Bactéridien',
    'CharbonBactéridienBovine': 'Charbon Bactéridien',
    
}

def normalize_text(text):
    """ Supprime les accents et normalise les espaces/underscores """
    text = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode("utf-8")
    return text.lower().strip().replace(" ", "_")

def format_maladie(nom):
    if not nom:
        return "Inconnue"

    # Vérifier si le nom est dans le dictionnaire
    if nom in MALADIE_MAPPING:
        return MALADIE_MAPPING[nom]

    # Par défaut, retourner le nom en majuscules
    return nom.upper()


# Fonction pour formater les noms des espèces (pluriel et première lettre en majuscule)
def format_espece(nom):
    nom = nom.strip().lower()
    return nom.capitalize() + "s" if not nom.endswith("s") else nom.capitalize()


from datetime import datetime
from django.utils.dateparse import parse_date
from django.db import transaction

from django.db import transaction
from datetime import datetime
from django.utils.dateparse import parse_date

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

def inserer_donnees_vaccination(data_list):
    messages = []

    if not data_list:
        messages.append("⛔ Serveur inaccessible, aucune donnée récupérée. L'insertion est annulée.")
        return messages

    chiffres_vaccination = []

    for data in data_list:
        try:
            idkobo = str(data.get("_id", ""))
            submission_time = data.get("_submission_time", "")

            if submission_time:
                date_obj = datetime.strptime(submission_time, "%Y-%m-%dT%H:%M:%S")
                date_vaccination = parse_date(date_obj.strftime("%Y-%m-%d"))
            else:
                date_vaccination = None

            # Vérifier si l'idkobo existe déjà dans la base
            if ChiffreVaccination.objects.filter(idkobo=idkobo).exists():
                continue  # Ignorer l’entrée si elle existe déjà
            
            campagne = get_or_create_campagne(date_vaccination)

            # Utilisation du mapping pour normaliser les noms des régions
            nom_region = data.get("LieuVaccination_nature/Delegation", " ").upper()
            nom_region = region_mapping.get(nom_region, nom_region)

            region, _ = Region.objects.get_or_create(Nom=nom_region)

            # Récupérer le département en majuscules
            nom_departement = data.get("LieuVaccination_nature/Secteur", "").upper()
            departement, _ = Departement.objects.get_or_create(Nom=nom_departement, Region=region)

            # Récupérer la commune en majuscules
            nom_commune = data.get("LieuVaccination_nature/Secteur", "").upper()
            commune, _ = Commune.objects.get_or_create(Nom=nom_commune, DepartementID=departement)

            code_equipe = data.get("LieuVaccination_nature/equipe", "")

            for vaccination in data.get("TroupeauVaccine", []):  
                espece_nom = format_espece(vaccination.get("TroupeauVaccine/ESPECE", "Inconnue")).upper()
                maladie_nom = format_maladie(vaccination.get("TroupeauVaccine/MALADIE", "Inconnue")).upper()

                maladie, _ = Maladie.objects.get_or_create(Maladie=maladie_nom)
                espece, _ = Espece.objects.get_or_create(Espece=espece_nom)

                if not maladie.Espece.filter(id=espece.id).exists():
                    maladie.Espece.add(espece)

                effectif_vaccine = int(vaccination.get("TroupeauVaccine/AnimauxVaccines", 0) or 0)
                effectif_marque = int(vaccination.get("TroupeauVaccine/AnimauxMarques", 0) or 0)
                nombre_eleveur = int(vaccination.get("TroupeauVaccine/NbreEleveur", 0) or 0)

                doses_perdus_PPR = int(vaccination.get("TroupeauVaccine/PPR_Perdue", 0) or 0)
                doses_perdus_PPCB = int(vaccination.get("TroupeauVaccine/PPCB_Perdue", 0) or 0)

                chiffre_vaccination = ChiffreVaccination(
                    date_vaccination=date_vaccination,
                    campagne=campagne,
                    maladie=maladie,
                    espece=espece,
                    effectif_vacciné=effectif_vaccine,
                    effectif_marqué=effectif_marque,
                    nombre_eleveur=nombre_eleveur,
                    doses_perdus_PPR=doses_perdus_PPR,
                    doses_perdus_PPCB=doses_perdus_PPCB,
                    code_equipe=code_equipe,
                    region=region,
                    departement=departement,
                    commune=commune,
                    idkobo=idkobo,
                    chiffre_kbt=True
                )

                chiffres_vaccination.append(chiffre_vaccination)

        except Exception as e:
            messages.append(f"⚠️ Erreur lors du traitement de l'enregistrement {idkobo} : {e}")
            continue

    try:
        with transaction.atomic():
            ChiffreVaccination.objects.bulk_create(chiffres_vaccination, batch_size=1000)
        messages.append(f"✅ {len(chiffres_vaccination)} enregistrements insérés avec succès.")
    
    except Exception as e:
        messages.append(f"❌ Erreur lors de l'insertion en base de données : {e}")

    return messages


#####################################"objectif de vaccination"########################

def fetch_data_from_kobo_objectif(request):
    KOBO_API_URL, KOBO_TOKEN = None, None
    user = request.user
    credentials = get_kobo_credentials(user)

    if credentials:
        KOBO_API_URL = credentials["forms"]["objectif"]["api_url"]
        KOBO_TOKEN = credentials["forms"]["objectif"]["token"]
    
    headers = {"Authorization": f"Token {KOBO_TOKEN}"}
    messages = []

    try:
        response = requests.get(KOBO_API_URL, headers=headers, verify=False, timeout=60)
        response.raise_for_status()
        messages.append("✅ Données récupérées avec succès.")
        return response.json(), messages
    
    except requests.ConnectionError:
        messages.append("🚨 Erreur : Le serveur Kobo est inaccessible. Vérifiez votre connexion réseau.")
    except requests.Timeout:
        messages.append("⏳ Erreur : La requête a expiré. Le serveur Kobo met trop de temps à répondre.")
    except requests.HTTPError as e:
        messages.append(f"❌ Erreur HTTP {response.status_code} : {e}")
    except Exception as e:
        messages.append(f"⚠️ Erreur inconnue : {e}")

    return None, messages

from django.db import transaction
def inserer_donnees_kobo_objectif(kobo_data):
    if isinstance(kobo_data, tuple):
        kobo_data = kobo_data[0]  # Extraire uniquement les données

    if not isinstance(kobo_data, list):
        print("❌ Erreur : kobo_data doit être une liste de dictionnaires !")
        return

    maladie_espece_map = {
        "PPR": ["Caprines"],
        "PPCB": ["Bovines"]
    }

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

    with transaction.atomic():
        campagnes_existantes = {c.Campagne: c for c in Campagne.objects.all()}
        regions_existantes = {r.Nom: r for r in Region.objects.all()}
        especes_existantes = {e.Espece: e for e in Espece.objects.all()}
        maladies_existantes = {m.Maladie: m for m in Maladie.objects.all()}

        for entry in kobo_data:
            if not isinstance(entry, dict):
                print("⚠️ Entrée ignorée car ce n'est pas un dictionnaire :", entry)
                continue  

            try:
                annee = entry.get("Vaccins/Annee")
                province = entry.get("Vaccins/Province", "").strip()
                province_upper = province.upper()
                region_nom = region_mapping.get(province_upper, province.title())

                if not annee or not region_nom:
                    print("⚠️ Données incomplètes, entrée ignorée :", entry)
                    continue  

                annee = str(annee).strip()
                campagne_nom = f"{int(annee)-1}-{annee}"
                campagne = campagnes_existantes.get(campagne_nom) or Campagne.objects.create(Campagne=campagne_nom)
                campagnes_existantes[campagne_nom] = campagne

                region = regions_existantes.get(region_nom) or Region.objects.create(Nom=region_nom)
                regions_existantes[region_nom] = region

                for maladie_nom, especes in maladie_espece_map.items():
                    maladie = maladies_existantes.get(maladie_nom) or Maladie.objects.create(Maladie=maladie_nom)
                    maladies_existantes[maladie_nom] = maladie

                    for espece_nom in especes:
                        espece = especes_existantes.get(espece_nom) or Espece.objects.create(Espece=espece_nom)
                        especes_existantes[espece_nom] = espece

                        dose_key = f"Vaccins/Doses_{maladie_nom}"
                        objectif = int(entry.get(dose_key, "0") or 0)

                        if objectif > 0:
                            obj_vacc, created = ObjectifVaccination.objects.get_or_create(
                                campagne=campagne,
                                espece=espece,
                                maladie=maladie,
                                region=region,
                                defaults={"effectif_eligible": objectif, "objectif": objectif}
                            )

                            if not created:
                                print(f"⚠️ Enregistrement déjà existant pour {maladie_nom} - {espece_nom} en {campagne_nom} ({region_nom})")

            except Exception as e:
                print(f"❌ Erreur lors de l'insertion des données : {e}")

    print("✅ Données insérées avec succès (sans doublons) !")

# Exécution complète
def traiter_donnees_kobo(request):
    data_objectif, messages = fetch_data_from_kobo_objectif(request)

    for msg in messages:
        print(msg)  # Afficher les messages de récupération

    if data_objectif:
        inserer_donnees_kobo_objectif(data_objectif)
