
import re
from django.db.models import Sum, F, ExpressionWrapper, FloatField
from ObjectifVaccination.models import ObjectifVaccination
from ChiffreVaccination.models import ChiffreVaccination
from .formstatVac import FiltreStatistiquesForm
from django.db.models import Sum, F
from django.contrib.auth.decorators import user_passes_test
from .forms import KoboToolboxConfigForm
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from .decorators import group_required
from .models import KoboToolboxConfig
from django.contrib import messages
from django.contrib.auth import authenticate, login as auth_login
import logging
import requests
import json
import math
from django.shortcuts import render
import folium
from folium.plugins import MarkerCluster
import matplotlib.cm as cm
import matplotlib.colors as mcolors
from django.http import JsonResponse
from .models import KoboToolboxConfig
from ChiffreVaccination.models import ChiffreVaccination
from Campagne.models import Campagne
from Maladie.models import Maladie
from Espece.models import Espece

from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
from Foyer.models import Foyer
from Infrastructure.models import Infrastructure

###utilsation des vues pour le dashbord global
from DeplacementAnimaux.views import*
from ObjectifVaccination.views import*
from Infrastructure.views import*
from ChiffreVaccination.views import*
from Foyer.views import *
from Personnel.views import*
from produit.views import*
from actes_admin.views import liste_demandes
 ################################kobo connections########################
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
            }
        }
    except KoboToolboxConfig.DoesNotExist:
        return None




##################################get_totals####################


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
        print('total_objectifs:::')
        print(total_objectifs)
        print("campagne")
        print(campagne)
        total_vaccinations = ChiffreVaccination.objects.filter(**filters).aggregate(Sum("effectif_vacciné"))["effectif_vacciné__sum"] or 0

        return round((total_vaccinations / total_objectifs * 100), 2) if total_objectifs > 0 else 0
    
    except ZeroDivisionError:
        return 0
    except Exception as e:
        print(f"❌ Erreur lors du calcul du taux de réalisation : {e}")
        return 0

        

def foyer(region_id=None, departement_id=None):
    TauxKBT = 0
    TauxPrev = 0
    TauxResultat = 0
    nbre_foyer_resultat = 0

    # Filtrer les foyers en fonction des paramètres
    if region_id and departement_id:
        foyers = Foyer.objects.filter(departement=departement_id)
    elif not region_id and not departement_id:
        foyers = Foyer.objects.all()
    elif region_id and not departement_id:
        foyers = Foyer.objects.filter(region=region_id)
    maladie_summary = generate_maladie_summary_table(foyers)
    # Calculer les totaux
    total_foyers = foyers.count()
    nbre_kbt = foyers.filter(chiffre_kbt=True).count()
    nbre_foyer_prev = foyers.filter(prelevement_envoye='OUI').count()
    nbre_foyer_resultat = foyers.filter(resultat_laboratoire='OUI').count()
    # Calculer les taux
    if total_foyers > 0:
        TauxKBT = math.ceil((nbre_kbt / total_foyers) * 100)
        TauxPrev = math.ceil((nbre_foyer_prev / total_foyers) * 100)
        TauxResultat = math.ceil((nbre_foyer_resultat / total_foyers) * 100)

    return total_foyers,TauxKBT, TauxPrev, TauxResultat, nbre_foyer_resultat,maladie_summary
def get_dashboard_context(request):
    """
    Génère et retourne le contexte pour le tableau de bord.
    """


    user = User.objects.get(username="ahis")  # Remplace par l'utilisateur approprié
    kobo_credentials = get_kobo_credentials(user)

    if kobo_credentials:
        for form, data in kobo_credentials["forms"].items():
            print(f"Formulaire: {form}")
            print(f"URL API: {data['api_url']}")
            print(f"Token: {data['token']}")
            print("------")
    else:
        print("Aucune configuration trouvée pour cet utilisateur.")

    # Récupération des paramètres depuis la session
    region_id = request.session.get('region_id') or None
    departement_id = request.session.get('departement_id') or None
    campagne_id = Campagne.objects.all().order_by('id').last()
    if campagne_id:
        campagne_id = campagne_id.id
    campagne_nom=Campagne.objects.filter(id=campagne_id).values('Campagne').first()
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
    # Calculs spécifiques aux maladies (PPR et PPCB)
    total_foyers, TauxKBT, TauxPrev, TauxResultat, nbre_foyer_resultat, maladie_summary = foyer(
        region_id=region_id, departement_id=departement_id
    )
    
    # Sélection des paramètres de campagne et région
    selected_campagne = campagne_id
    selected_region = region_id
    selected_espece = None  # Peut être défini si besoin

    ## PPR
    df_objectifs_PPR, df_vaccinations_PPR = load_vaccination_data(
        request, campagne=selected_campagne, region=selected_region, maladie=ppr_id, espece=selected_espece
    )

   

    ## PPCB
    df_objectifs_PPCB, df_vaccinations_PPCB = load_vaccination_data(
        request, campagne=selected_campagne, region=selected_region, maladie=ppcb_id, espece=selected_espece
    )

    taux_kbt_vaccination= taux_rapport_kbt(
        request, campagne=selected_campagne, region=selected_region, maladie=None, espece=selected_espece
    )

    Taux_realisation_PPR=calculer_taux_realisationDP(ppr_id,region_id=selected_region,campagne=selected_campagne)
    Taux_realisation_PPCB=calculer_taux_realisationDP(ppcb_id,region_id=selected_region,campagne=selected_campagne)
    #################### Carte infrastructure ############################################
    infrastructures = Infrastructure.objects.all()
    if region_id and departement_id:
        infrastructures = infrastructures.filter(region=region_id, departement=departement_id)
    elif region_id:
        infrastructures = infrastructures.filter(region=region_id)

    infrastructures_par_type = {}
    for infra in infrastructures:
        infrastructures_par_type.setdefault(infra.type_infrastructure, []).append(infra)

    map_center = [15.0, -3.0]
    m = folium.Map(location=map_center, zoom_start=5)
    marker_cluster = MarkerCluster().add_to(m)

    unique_types = list(infrastructures_par_type.keys())
    colormap = cm.get_cmap('tab20', len(unique_types))
    type_colors = {type_inf: mcolors.to_hex(colormap(i)) for i, type_inf in enumerate(unique_types)}

    legend_html = '<div style="position: fixed; bottom: 50px; left: 50px; width: 300px; height: auto; background-color: white; z-index:9999; font-size:14px; border:2px solid grey; padding: 10px;"><b>Légende des Infrastructures</b><br>'
    for type_inf, infra_list in infrastructures_par_type.items():
        legend_html += f'<i style="background:{type_colors[type_inf]};width:20px;height:20px;display:inline-block;"></i> {type_inf} ({len(infra_list)})<br>'
    legend_html += '</div>'
    m.get_root().html.add_child(folium.Element(legend_html))

    for type_inf, infra_list in infrastructures_par_type.items():
        for infra in infra_list:
            if infra.latitude is not None and infra.longitude is not None:
                folium.Circle(
                    location=[infra.latitude, infra.longitude],
                    radius=5000 + infra.nbre_employer_actuelle * 1000,
                    color=type_colors[type_inf],
                    fill=True,
                    fill_color=type_colors[type_inf],
                    popup=f"Type: {type_inf}<br>Localité: {infra.localite} ({infra.commune}, {infra.region})<br>Employés: {infra.nbre_employer_actuelle}<br>État: {infra.etat}"
                ).add_to(marker_cluster)

    map_html = m._repr_html_()

    # ✅ Création du tableau croisé dynamique (Répartition des infrastructures par type et état)
    pivot_data = infrastructures.values('type_infrastructure', 'etat').annotate(count=Count('id'))

    etats = ["MAUVAIS", "CONSTRUCTION", "NON_FONCTIONNEL", "FONCTIONNEL", "REHABILITATION"]
    tableau_infrastructures = defaultdict(lambda: {etat: 0 for etat in etats})

    for row in pivot_data:
        tableau_infrastructures[row['type_infrastructure']][row['etat']] = row['count']

    # Générer le contexte
    context = {
        'map_html': map_html,
        'TauxKBT_foyer': TauxKBT,
        'TauxPrev': TauxPrev,
        'TauxResultat': TauxResultat,
        'nbre_foyer_resultat': nbre_foyer_resultat,
        'maladie_summary': maladie_summary,
        'total_foyers': total_foyers,
        'region_id': region_id,
        'departement_id': departement_id,
        'etats': etats,
        'tableau_infrastructures': dict(tableau_infrastructures),
        'taux_kbt_vaccination': taux_kbt_vaccination or 0,
        'Taux_realisation_PPR':Taux_realisation_PPR or 0,
        'Taux_realisation_PPCB':Taux_realisation_PPCB or 0,
        
        'campagne_nom':campagne_nom
    }

    # Ajout des données de vaccination si elles existent
    if not df_vaccinations_PPR.empty:
        total_vaccine_PPR, total_marked_PPR,dose_perdu_PPR,total_eleveur,dose_perdu_PPCB = get_totals(request, selected_campagne , selected_region, ppr_id, selected_espece)
        marking_rate_PPR = (total_marked_PPR / total_vaccine_PPR * 100) if total_vaccine_PPR > 0 else 0
        context.update({
            'graph_tendance_mensuelle_PPR': get_tendance_mensuelle(df_vaccinations_PPR),
            'total_vaccine_PPR': total_vaccine_PPR or 0,
            'total_marked_PPR': total_marked_PPR or 0,
            'marking_rate_PPR': marking_rate_PPR or 0
        })

    if not df_vaccinations_PPCB.empty:
       # total_vaccine, total_marked,dose_perdu_PPR,total_eleveur,dose_perdu_PPCB = get_totals(request, selected_campagne or None, selected_region or None, selected_maladie or None, selected_espece or None)
       
        total_vaccine, total_marked,dose_perdu_PPR,total_eleveur,dose_perdu_PPCB = get_totals(request, selected_campagne , selected_region, ppcb_id, selected_espece)
       
        context.update({
            'graph_tendance_mensuelle_PPCB': get_tendance_mensuelle(df_vaccinations_PPCB),
            'total_vaccine_PPCB': total_vaccine or 0,
            
        })

    # Générer la synthèse
    if not df_vaccinations_PPR.empty or not df_vaccinations_PPCB.empty:
        df_synthese = generate_synthese(selected_campagne, None, selected_espece)
        context['table_synthese'] = df_synthese.to_dict(orient='records')

    return context


#Gestion des groupes utilisateurs
@group_required('Administrateur Système')
def system_admin_view(request):
    context = get_dashboard_context(request)
    return render(request, 'profil/system_admin.html', context)

@group_required('Administrateur Régional')
def regional_admin_view(request):
  context = get_dashboard_context(request)
  return render(request, 'profil/regional_admin.html',context)

@group_required('Administrateur Départemental')
def departemental_admin_view(request):
   context = get_dashboard_context(request)
   return render(request, 'profil/departemental_admin.html',context)


@group_required('Animateur de la Surveillance')
def animateur_admin_view(request):
    context = dashboardFoyer(request)
    if isinstance(context, HttpResponse):
     return context

@group_required('Directeur de la Santé Animale')
def dsa_admin_view(request):
    context = get_dashboard_context(request)
    return render(request, 'profil/dsa_admin.html',context)



@group_required('Gestionnaire des Médicaments')
def medicament_admin_view(request):
   
    context = dashboard_produit(request)
    if isinstance(context, HttpResponse):
     return context
    
@group_required('Superviseur de Campagne')
def superviseur_admin_view(request):
    context = tableau_de_bord(request)
    if isinstance(context, HttpResponse):
     return context
   
@group_required('Utilisateur Public')
def public_admin_view(request):
    return render(request, 'profil/public_admin.html')

@group_required('RH admin')
def rh_admin_view(request):
    
    return render(request, 'profil/rh_admin.html')


@group_required('Agent de suivi de demande')
def agent_suivi_admin_view(request):
    context = liste_demandes(request)
    if isinstance(context, HttpResponse):
     return context


#redirection des utilisateurs
def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
       # Region.objects.filter(Nom='Ouaddaï').delete()
        user = authenticate(request, username=username, password=password)
        if user is not None:
            auth_login(request, user)
            # Redirection basée sur le groupe de l'utilisateur
            if user.groups.filter(name='Administrateur Système').exists():
                return redirect('system_admin')
            elif user.groups.filter(name='Administrateur Régional').exists():
                return redirect('regional_admin')
            elif user.groups.filter(name='Administrateur Départemental').exists():
                return redirect('departemental_admin')
            elif user.groups.filter(name='Animateur de la Surveillance').exists():
                return redirect('animateur_admin')
            elif user.groups.filter(name='Directeur de la Santé Animale').exists():
                return redirect('dsa_admin')
            elif user.groups.filter(name='Gestionnaire des Médicaments').exists():
                return redirect('medicament_admin')
            elif user.groups.filter(name='Superviseur de Campagne').exists():
                return redirect('superviseur_admin')
            elif user.groups.filter(name='RH admin').exists():
                return redirect('rh_admin')
            elif user.groups.filter(name='Agent de suivi de demande').exists():
                return redirect('agent_suivi_admin')
            else:
                return redirect('login')  # Redirection par défaut
        else:
            return render(request, 'index.html', {'error': 'Identifiants invalides'})
    return render(request,'index.html')




def logout_view(request):
    logout(request)
    return redirect('/')

def register_view(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("login")
    else:
        form = UserCreationForm()
    return render(request, 'registration/register.html', {'form': form})



# Vérifie si l'utilisateur fait partie du groupe "Administrateur Système"
def user_is_admin_system(user):
    return user.groups.filter(name='Administrateur Système').exists()






###kobo data import
def get_kobo_data(url, token):
    """Récupérer les données de l'API KoboToolbox."""
    headers = {
        "Authorization": f"Token {token}"
    }
    response = requests.get(url, headers=headers, verify=False)

    logging.info(f"Statut de la réponse : {response.status_code}")

    if response.status_code == 200:
        try:
            return response.json()
        except json.JSONDecodeError as e:
            logging.error(f"Erreur de décodage JSON : {e}")
            return None
    else:
        raise Exception(f"Erreur lors de la récupération des données KoboToolbox : {response.status_code}")

def flatten_data(data):
    """Aplatir les données récupérées pour créer un DataFrame sans doublons."""
    flat_data = []
    seen_records = set()

    for record in data:
        unique_key = (
            record.get("_id"),
            record.get("DateVaccination"),
            record.get("GrpLocVaccination/qSub1"),
            record.get("GrpLocVaccination/qSub2"),
            record.get("GrpVaccination")[0].get("GrpVaccination/qMad1")
        )

        if unique_key not in seen_records:
            flat_record = {
                "ID": record.get("_id"),
                "UUID": record.get("meta/instanceID"),
                "Campagne": record.get("Campagne"),
                "Date de Vaccination": record.get("DateVaccination"),
                "Nom Vaccinateur": record.get("GrpVaccinateur/NomVaccinateur"),
                "Titre Vaccinateur": record.get("GrpVaccinateur/TitreVaccinateur"),
                "Statut Vaccinateur": record.get("GrpVaccinateur/StatutVaccinateur"),
                "Adresse Professionnelle Vaccinateur": record.get("GrpVaccinateur/AdProVaccinateur"),
                "Email Vaccinateur": record.get("GrpVaccinateur/AdMailVaccinateur"),
                "Téléphone Vaccinateur": record.get("GrpVaccinateur/TelephoneVaccinateur"),
                "Région": record.get("GrpLocVaccination/qSub1"),
                "Département": record.get("GrpLocVaccination/qSub2"),
                "Commune": record.get("GrpLocVaccination/qSub3"),
                "Maladie": record.get("GrpVaccination")[0].get("GrpVaccination/qMad1"),
                "Animaux Sensibles": record.get("GrpVaccination")[0].get("GrpVaccination/liste_anisensibles"),
                "Animaux Vaccinés": record.get("GrpVaccination")[0].get("GrpVaccination/animaux_vaccines"),
                "marques": record.get("GrpVaccination")[0].get("GrpVaccination/nbre_animaux_marques"),
               
            }
            flat_data.append(flat_record)
            seen_records.add(unique_key)

    return flat_data



def split_camel_case(text):
    """Extraire la première partie d'une chaîne en utilisant split et majuscules comme délimiteurs."""
    # Convertir les majuscules en délimiteurs avec un espace
    modified_text = re.sub(r'(?<!^)(?=[A-Z])', ' ', text)
    
    # Diviser la chaîne modifiée et retourner la première partie
    return modified_text.split()[0]
def data_kobo(request):
    config = KoboToolboxConfig.objects.first()

    if config:
        kobo_url = config.kobo_url
        token_form_vaccination = config.token_form_vaccination
        uid_form_vaccination = config.uid_form_vaccination

        KOBO_API_URLS_VACCINATION = f"{kobo_url}/assets/{uid_form_vaccination}/submissions/?format=json"

        try:
            data_vaccination = get_kobo_data(KOBO_API_URLS_VACCINATION, token_form_vaccination)

            if data_vaccination:
                flat_data_vaccination = flatten_data(data_vaccination)
                print(f"Nombre d'enregistrements récupérés : {len(flat_data_vaccination)}")

                for record in flat_data_vaccination:
                    print(f"Traitement de l'enregistrement avec ID : {record['ID']}")

                    try:
                        campagne_obj, _ = Campagne.objects.get_or_create(Campagne=record["Campagne"])
                        maladie_obj, _ = Maladie.objects.get_or_create(Maladie=record["Maladie"])
                        region_obj, _ = Region.objects.get_or_create(Nom=record["Région"])
                        departement_obj, _ = Departement.objects.get_or_create(Nom=record["Département"])
                        commune_obj, _ = Commune.objects.get_or_create(Nom=record["Commune"])

                        espece_nom = split_camel_case(record["Animaux Sensibles"])
                        espece_obj, _ = Espece.objects.get_or_create(Espece=espece_nom)

                        # Insérer ou mettre à jour les données dans ChiffreVaccination
                        obj, created = ChiffreVaccination.objects.update_or_create(
                            idkobo=record["ID"],  # Utiliser l'ID Kobo comme clé unique
                            defaults={
                                "idkobo":record["ID"],
                                "campagne": campagne_obj,
                                "date_vaccination": record["Date de Vaccination"],
                                "maladie": maladie_obj,
                                "espece": espece_obj,
                                "effectif_vacciné": record["Animaux Vaccinés"],
                                "effectif_marqué": record.get("marques", 0),
                                "region": region_obj,
                                "departement": departement_obj,
                                "commune": commune_obj,
                                "chiffre_kbt": True
                            }
                        )

                        if created:
                            print(f"Enregistrement créé avec ID : {record['ID']}")
                        else:
                            print(f"Enregistrement mis à jour avec ID : {record['ID']}")

                    except Exception as e:
                        print(f"Erreur lors de l'insertion de l'enregistrement avec ID : {record['ID']} - {str(e)}")

                return JsonResponse({"message": "Données insérées avec succès"}, status=200)

            else:
                logging.error("Aucune donnée de vaccination n'a été récupérée.")
                return JsonResponse({"error": "Aucune donnée de vaccination n'a été récupérée."}, status=500)

        except Exception as e:
            logging.error(f"Erreur lors du traitement des données : {e}")
            return JsonResponse({"error": str(e)}, status=500)

    else:
        return JsonResponse({"error": "Aucune configuration KoboToolbox trouvée."}, status=500)

# Restreint l'accès à cette vue aux seuls utilisateurs "Administrateur Système"
@user_passes_test(user_is_admin_system)
def update_kobo_config(request):
   
    if request.method == 'POST':
        
        form = KoboToolboxConfigForm(request.POST)
        if form.is_valid():
            form.save()
            data_kobo(request)
            messages.success(request, "Mise à jour reussie avec succès.")
            return redirect('update_kobo_config')  # Redirige vers une page de succès
    else:
        idkobo=KoboToolboxConfig.objects.first()
        form = KoboToolboxConfigForm(instance=idkobo)

    return render(request, 'koboconfig/update_kobo_config.html', {'form': form})

###dashbord
##def dashbord_view(request):
    
  ##  return render(request,'dashbord.html')



from django.db.models import Sum, F, FloatField, ExpressionWrapper
from django.shortcuts import render
from .formstatVac import FiltreStatistiquesForm
from ChiffreVaccination.models import ChiffreVaccination
from ObjectifVaccination.models import ObjectifVaccination

def calcul_statistiques_vaccination(request):
    form = FiltreStatistiquesForm(request.GET or None)

    maladie_filtre = form.cleaned_data.get('maladie') if form.is_valid() else None
    campagne_filtre = form.cleaned_data.get('campagne') if form.is_valid() else None

    # Log pour débogage
    print(f"Formulaire valide : {form.is_valid()}")
    print(f"Maladie filtrée : {maladie_filtre}")
    print(f"Campagne filtrée : {campagne_filtre}")

    # Récupérer tous les chiffres et objectifs de vaccination
    chiffres_vaccination = ChiffreVaccination.objects.all()
    objectifs_vaccination = ObjectifVaccination.objects.all()

    # Appliquer les filtres si l'utilisateur les a sélectionnés
    if maladie_filtre:
        chiffres_vaccination = chiffres_vaccination.filter(maladie=maladie_filtre)
        objectifs_vaccination = objectifs_vaccination.filter(maladie=maladie_filtre)

    if campagne_filtre:
        chiffres_vaccination = chiffres_vaccination.filter(campagne=campagne_filtre)
        objectifs_vaccination = objectifs_vaccination.filter(campagne=campagne_filtre)

    # Log pour débogage
    print(f"Chiffres de vaccination après filtrage : {chiffres_vaccination}")
    print(f"Objectifs de vaccination après filtrage : {objectifs_vaccination}")

    # Calcul des statistiques par maladie et campagne
    resultats_taux_realisation = (
        chiffres_vaccination
        .values('maladie__Maladie', 'campagne__Campagne')  # Grouper par maladie et campagne
        .annotate(
            total_objectif=Sum(
                'objectifvaccination__objectif',
                filter=F('objectifvaccination__maladie') == F('maladie') & F('objectifvaccination__campagne') == F('campagne')
            ),
            total_effectif_vaccine=Sum('effectif_vacciné'),
            taux_realisation=ExpressionWrapper(
                (Sum('effectif_vacciné') / Sum(
                    'objectifvaccination__objectif',
                    filter=F('objectifvaccination__maladie') == F('maladie') & F('objectifvaccination__campagne') == F('campagne')
                )) * 100,
                output_field=FloatField()
            ),
            ecart=ExpressionWrapper(
                Sum(
                    'objectifvaccination__objectif',
                    filter=F('objectifvaccination__maladie') == F('maladie') & F('objectifvaccination__campagne') == F('campagne')
                ) - Sum('effectif_vacciné'),
                output_field=FloatField()
            ),
            total_effectif_kbt=Sum(
                'effectif_vacciné', filter=F('chiffre_kbt')
            ),
            taux_kbt=ExpressionWrapper(
                (Sum('effectif_vacciné', filter=F('chiffre_kbt')) /
                 Sum('effectif_vacciné')) * 100,
                output_field=FloatField()
            )
            
        )
    )

    context = {
        'form': form,
        'resultats': resultats_taux_realisation,
    }

    return render(request, 'dashboard.html', context)
