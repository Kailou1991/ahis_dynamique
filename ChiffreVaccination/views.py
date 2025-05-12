
from django.contrib import messages
from django.db import transaction
from django.db.models import Sum, F, Q, Count, Func
from django.db.models.functions import TruncMonth
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required, user_passes_test
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import viewsets
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.cm as cm
import folium
import plotly.express as px
import plotly.graph_objects as go
import openpyxl
import base64
import io
import urllib.parse
import requests
import random
import unicodedata
from datetime import datetime, timedelta
from collections import Counter
from io import BytesIO
import json
import math
import uuid
import re
from .models import ChiffreVaccination, Espece, Departement
from .form import ChiffreVaccinationForm
from .serializers import ChiffreVaccinationSerializer
from ObjectifVaccination.models import ObjectifVaccination
from Maladie.models import Maladie
from Region.models import Region
from Campagne.models import Campagne
from Commune.models import Commune
from data_initialization.models import *
from data_initialization.decorators import group_required

#ajout d'un nouvel enregistrement
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def ajouter_chiffre_vaccination(request):
    messages = []  # Initialiser messages comme une liste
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

#########################A revoir 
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
    
####################calcul du tau de rapport kbt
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



#################graphes pour le tableau de bord

def generate_graph(x, y, title, xlabel, ylabel, chart_type='bar', y2=None):
    plt.switch_backend('Agg')
    fig, ax = plt.subplots()

    if chart_type == 'bar':
        colors = plt.cm.tab20.colors
        color_list = [colors[i % len(colors)] for i in range(len(x))]
        bars = ax.bar(x, y, color=color_list)
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height:,.0f}'.replace(',', ' '), 
                        xy=(bar.get_x() + bar.get_width() / 2, height), 
                        xytext=(0, 3), textcoords="offset points",
                        ha='center', va='bottom', fontsize=8)
        ax.yaxis.set_visible(False)

    elif chart_type == 'grouped_bar' and y2:
        bar_width = 0.35
        index = range(len(x))
        colors = plt.cm.tab10.colors
        bars1 = ax.bar([i - bar_width/2 for i in index], y, bar_width, label='Objectif', color=colors[0])
        bars2 = ax.bar([i + bar_width/2 for i in index], y2, bar_width, label='Vaccinés', color=colors[1])
        ax.set_xticks(index)
        ax.set_xticklabels(x, rotation=45, ha='right')

        for i, val in enumerate(y):
            ax.annotate(f'{val:,.0f}'.replace(',', ' '), 
                        xy=(i - bar_width/2, val), 
                        xytext=(0, 3), textcoords="offset points", ha='center', fontsize=8)
        for i, val in enumerate(y2):
            ax.annotate(f'{val:,.0f}'.replace(',', ' '), 
                        xy=(i + bar_width/2, val), 
                        xytext=(0, 3), textcoords="offset points", ha='center', fontsize=8)
        ax.legend()
        ax.yaxis.set_visible(False)

    elif chart_type == 'line':
        ax.plot(x, y, marker='o', linestyle='-', color='green')
        for i, val in enumerate(y):
            ax.annotate(f'{val:,.0f}'.replace(',', ' '), 
                        (x[i], y[i]), 
                        textcoords="offset points", xytext=(0, 5), ha='center', fontsize=8)

    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    fig.tight_layout()

    buffer = BytesIO()
    fig.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    plt.close(fig)
    return base64.b64encode(image_png).decode('utf-8')

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def tableau_de_bord(request):
    campagnes = Campagne.objects.all()
    maladies = Maladie.objects.all()
    regions = Region.objects.all()
    especes = Espece.objects.all()

    selected_campagne = request.POST.get('campagne')
    selected_maladie = request.POST.get('maladie')
    selected_region = request.POST.get('region')
    selected_espece = request.POST.get('espece')

    objectifs = ObjectifVaccination.objects.all()
    vaccins = ChiffreVaccination.objects.all()

    if selected_campagne:
        objectifs = objectifs.filter(campagne_id=selected_campagne)
        vaccins = vaccins.filter(campagne_id=selected_campagne)
    if selected_maladie:
        objectifs = objectifs.filter(maladie_id=selected_maladie)
        vaccins = vaccins.filter(maladie_id=selected_maladie)
    if selected_region:
        objectifs = objectifs.filter(region_id=selected_region)
        vaccins = vaccins.filter(region_id=selected_region)
    if selected_espece:
        objectifs = objectifs.filter(espece_id=selected_espece)
        vaccins = vaccins.filter(espece_id=selected_espece)

    total_objectif = objectifs.aggregate(Sum('objectif'))['objectif__sum'] or 0
    total_eligible = objectifs.aggregate(Sum('effectif_eligible'))['effectif_eligible__sum'] or 0
    total_vaccine = vaccins.aggregate(Sum('effectif_vacciné'))['effectif_vacciné__sum'] or 0

    taux_realisation = round((total_vaccine / total_objectif) * 100, 2) if total_objectif else 0
    taux_couverture = round((total_vaccine / total_eligible) * 100, 2) if total_eligible else 0
    taux_marquage = 0

    if selected_maladie:
        maladie = Maladie.objects.filter(id=selected_maladie).first()
        if maladie and maladie.Maladie.upper() == 'PPR':
            total_marque = vaccins.aggregate(Sum('effectif_marqué'))['effectif_marqué__sum'] or 0
            taux_marquage = round((total_marque / total_vaccine) * 100, 2) if total_vaccine else 0

    # Graphique par région : barres groupées
    regions_data = list(objectifs.values('region__Nom').annotate(obj=Sum('objectif')).order_by('region__Nom'))
    vaccins_data = list(vaccins.values('region__Nom').annotate(vac=Sum('effectif_vacciné')))
    vac_dict = {v['region__Nom']: v['vac'] for v in vaccins_data}

    x, y_obj, y_vac = [], [], []
    for r in regions_data:
        x.append(r['region__Nom'])
        y_obj.append(r['obj'])
        y_vac.append(vac_dict.get(r['region__Nom'], 0))

    graph_region_grouped = generate_graph(x, y_obj, 'Objectifs vs Vaccinés par région', 'Régions', 'Effectifs', chart_type='grouped_bar', y2=y_vac)

    # Graphique mensuel
    monthly = list(vaccins.annotate(month=F('date_vaccination__month')).values('month').annotate(
        total=Sum('effectif_vacciné')).order_by('month'))
    mois = ['Jan', 'Fev', 'Mar', 'Avr', 'Mai', 'Juin', 'Juil', 'Aout', 'Sept', 'Oct', 'Nov', 'Déc']
    x_mois = [mois[m['month'] - 1] for m in monthly if m['month']]
    y_mois = [m['total'] for m in monthly if m['month']]
    graph_mensuel = generate_graph(x_mois, y_mois, 'Tendance mensuelle des vaccinations', 'Mois', 'Effectifs', chart_type='line')

    # Tableau par département – selon conditions
    tableau_departements = []
    if selected_region and selected_maladie:
        # Afficher uniquement les chiffres de vaccination
        vac_dep = list(vaccins.values('departement__Nom').annotate(vac=Sum('effectif_vacciné')))
        for v in vac_dep:
            tableau_departements.append({
                'departement': v['departement__Nom'],
                'vaccines': v['vac'],
                'objectif': None,
                'taux': None,
            })
    elif selected_region:
        # Objectif + vaccination
        obj_dep = list(objectifs.values('departement__Nom').annotate(obj=Sum('objectif')))
        vac_dep = list(vaccins.values('departement__Nom').annotate(vac=Sum('effectif_vacciné')))
        vac_dep_dict = {v['departement__Nom']: v['vac'] for v in vac_dep}
        for item in obj_dep:
            dep = item['departement__Nom']
            obj = item['obj']
            vac = vac_dep_dict.get(dep, 0)
            taux = round((vac / obj) * 100, 2) if obj else 0
            tableau_departements.append({
                'departement': dep,
                'objectif': obj,
                'vaccines': vac,
                'taux': taux,
            })

    context = {
        'campagnes': campagnes,
        'maladies': maladies,
        'regions': regions,
        'especes': especes,
        'selected_campagne': selected_campagne,
        'selected_maladie': selected_maladie,
        'selected_region': selected_region,
        'selected_espece': selected_espece,
        'taux_realisation': taux_realisation,
        'taux_couverture': taux_couverture,
        'taux_marquage': taux_marquage,
        'total_objectif': total_objectif,
        'total_vaccine': total_vaccine,
        'total_eligible': total_eligible,
        'graph_region_grouped': graph_region_grouped,
        'graph_mensuel': graph_mensuel,
        'tableau_departements': tableau_departements,
    }

    return render(request, 'chiffreVaccination/vaccination_dashboard.html', context)

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Superviseur de Campagne','Directeur de la Santé Animale')
def vaccination_export(request):
    from openpyxl import Workbook
    if request.method == "POST":
        campagne_id = request.POST.get("campagne")
        region_id = request.POST.get("region")
        session_region_id = request.session.get("region_id")
        session_departement_id = request.session.get("departement_id")

        queryset = ChiffreVaccination.objects.select_related(
            "campagne", "maladie", "espece", "region", "departement", "commune", "user"
        )

        # Application des filtres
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

        # Données à exporter
        data = queryset.values_list(
            "id",
            "user__username",
            "campagne__Campagne",
            "date_vaccination",
            "maladie__Maladie",
            "espece__Espece",
            "effectif_vacciné",
            "effectif_marqué",
            "region__Nom",
            "departement__Nom",
            "commune__Nom",
            "chiffre_kbt",
            "idkobo",
            "created_date",
            "updated_date"
        )

        # Création du fichier Excel
        wb = Workbook()
        ws = wb.active
        ws.title = "Vaccination Data"

        headers = [
            "ID", "Utilisateur", "Campagne", "Date de Vaccination", "Maladie", "Espèce",
            "Effectif Vacciné", "Effectif Marqué", "Région", "Département", "Commune",
            "Chiffre KBT", "ID Kobo", "Date de Création", "Date de Mise à Jour"
        ]
        ws.append(headers)

        for row in data:
            ws.append([
                row[0], row[1] or "", row[2] or "",
                row[3].strftime("%Y-%m-%d") if row[3] else "",
                row[4] or "", row[5] or "", row[6] or 0, row[7] or 0,
                row[8] or "", row[9] or "", row[10] or "",
                row[11] or "", row[12] or "",
                row[13].strftime("%Y-%m-%d %H:%M:%S") if row[13] else "",
                row[14].strftime("%Y-%m-%d %H:%M:%S") if row[14] else ""
            ])

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="vaccination_data.xlsx"'
        wb.save(response)
        return response

    # Méthode GET : affichage du formulaire de filtre
    else:
        session_region_id = request.session.get("region_id")
        context = {
            "campagnes": Campagne.objects.only("id", "Campagne"),
            "regions": Region.objects.filter(id=session_region_id).only("id", "Nom") if session_region_id else Region.objects.only("id", "Nom"),
            "campagne_id": request.POST.get("campagne"),
            "region_id": request.POST.get("region"),
        }
        return render(request, "chiffreVaccination/export_excel_vaccination.html", context)



