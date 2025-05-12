
import re
from django.db.models import Sum, F, ExpressionWrapper, FloatField
from ObjectifVaccination.models import ObjectifVaccination
from ChiffreVaccination.models import ChiffreVaccination
from .formstatVac import FiltreStatistiquesForm
from django.db.models import Sum, F
from django.shortcuts import render, redirect
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.forms import UserCreationForm
from .decorators import group_required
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

#Gestion des groupes utilisateurs
@group_required('Administrateur Système')
def system_admin_view(request):
   
    return render(request, 'profil/system_admin.html')

@group_required('Administrateur Régional')
def regional_admin_view(request):
 
  return render(request, 'profil/regional_admin.html')

@group_required('Administrateur Départemental')
def departemental_admin_view(request):
  
   return render(request, 'profil/departemental_admin.html')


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
