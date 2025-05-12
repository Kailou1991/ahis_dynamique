from ChiffreVaccination.models import ChiffreVaccination
from Campagne.models import Campagne
from Maladie.models import Maladie
from Espece.models import Espece
from Foyer.models import Foyer
from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
from ObjectifVaccination.models import ObjectifVaccination
from django.utils.dateparse import parse_date
from django.db import transaction
import unicodedata
import re
from inspection_medicaments.models import (
    AgentInspecteur, StructureVente, InspectionEtablissement,
    ControleDocumentaireDetaillant, VerificationPhysiqueProduits,
    ConditionsDelivrance, GestionDechetsBiomedicaux,
    DescriptionLocaux, OperationsDistribution
)
from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
from datetime import datetime

def parser_inspection(data,formulaire=None):
    # 1. Agent inspecteur
    agent, _ = AgentInspecteur.objects.get_or_create(
        nom=data.get("group_agent/Nom_Agent_inspecteur", "").strip(),
        defaults={
            "fonction": data.get("group_agent/Fonction_Agent", "").strip(),
            "service": data.get("group_agent/Service_de_rattachement_de_l_agent", "").strip(),
            "telephone": data.get("group_agent/Telephone_Agent", "").strip(),
        }
    )

    # 2. Structure visitée
    region, _ = Region.objects.get_or_create(Nom=data.get("group_structure/qSub1", "").strip().upper())
    departement, _ = Departement.objects.get_or_create(Nom=data.get("group_structure/qSub2", "").strip().upper(), Region=region)
    commune, _ = Commune.objects.get_or_create(Nom=data.get("group_structure/qSub3", "").strip().upper(), DepartementID=departement)

    structure = StructureVente.objects.create(
        nom=data.get("group_structure/NomStructure", "").strip(),
        type_structure=data.get("group_structure/structure", "").strip(),
        gps=data.get("group_structure/GPS", "").strip(),
        region=region,
        departement=departement,
        commune=commune
    )

    # 3. Inspection principale
    date_inspection = data.get("DateInspection")
    inspection = InspectionEtablissement.objects.create(
        date=date_inspection,
        agent=agent,
        structure=structure,
        observations_generales=""
    )

    # 4. Contrôle documentaire détaillant
    if "groupDetaillant/AutorisationExercer" in data:
        ControleDocumentaireDetaillant.objects.create(
            inspection=inspection,
            autorisation_exercer=data.get("groupDetaillant/AutorisationExercer"),
            nombre_personnel=data.get("groupDetaillant/Nombre"),
            qualification=data.get("groupDetaillant/Qualification", ""),
            observations_personnel=data.get("groupDetaillant/Observations_sur_le_personnel", ""),
            sources_approvisionnement=data.get("groupDetaillant/Sources_d_approvisio_t_Factures_d_achats", ""),
            registre_ventes_mv=data.get("groupDetaillant/Registres_des_ventes_de_MV"),
            observations_registres=data.get("groupDetaillant/Observations_sur_Reg_res_des_ventes_de_MV", ""),
            enseigne=data.get("groupDetaillant/Enseigne"),
            observations_enseigne=data.get("groupDetaillant/Observations_sur_l_enseigne", "")
        )

    # 5. Vérification physique des produits
    if "grp_VERIFICATION_PHYSIQUE_DES_/AMM" in data:
        VerificationPhysiqueProduits.objects.create(
            inspection=inspection,
            amm=data.get("grp_VERIFICATION_PHYSIQUE_DES_/AMM"),
            observations_amm=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Observations_sur_les_AMM", ""),
            date_peremption=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Date_de_p_remption"),
            depuis_quand=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Depuis_quand"),
            composition=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Composition", ""),
            date_ouverture_flacon=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Date_d_ouverture_du_flacon"),
            date_ouverture=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Saisir_la_date_d_ouverture"),
            contenant=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Contenant", ""),
            conditionnement=data.get("grp_VERIFICATION_PHYSIQUE_DES_/Conditionnement", "")
        )

    # 6. Conditions de délivrance
    if "grp_CONDITIONS_DE_DELIVRANCE/Vente_de_MV" in data:
        ConditionsDelivrance.objects.create(
            inspection=inspection,
            vente_mv=data.get("grp_CONDITIONS_DE_DELIVRANCE/Vente_de_MV"),
            observations_vente=data.get("grp_CONDITIONS_DE_DELIVRANCE/Observations_sur_la_vente_de_MV", ""),
            au_detail=data.get("grp_CONDITIONS_DE_DELIVRANCE/Au_detailPetitsRecond"),
            observations_detail=data.get("grp_CONDITIONS_DE_DELIVRANCE/Observations_sur_Au_d_tail_ou_par_flacon", "")
        )

    # 7. Gestion des déchets biomédicaux
    if "grp_GESTION_DES_DECHETS_BIOMED/Type_de_gestion" in data:
        GestionDechetsBiomedicaux.objects.create(
            inspection=inspection,
            type_gestion=data.get("grp_GESTION_DES_DECHETS_BIOMED/Type_de_gestion"),
            autre_type=data.get("grp_GESTION_DES_DECHETS_BIOMED/Autre_type_de_gestion", ""),
            observations=data.get("grp_GESTION_DES_DECHETS_BIOMED/Observations_sur_la_gestion_des_d_chets", "")
        )

    # 8. Description des locaux
    if "grp_DESCRIPTION_DES_LOCAUX/Separation_des_locaux_bureaux" in data:
        DescriptionLocaux.objects.create(
            inspection=inspection,
            separation_locaux=data.get("grp_DESCRIPTION_DES_LOCAUX/Separation_des_locaux_bureaux"),
            quai_debarquement=data.get("grp_DESCRIPTION_DES_LOCAUX/R_ception_quai_de_d_barquement"),
            magasins_stockage=data.get("grp_DESCRIPTION_DES_LOCAUX/Magasins_de_stockage_ration_des_commandes"),
            zone_stockage_retir=data.get("grp_DESCRIPTION_DES_LOCAUX/Zone_de_stockage_des_et_retir_s_du_march"),
            chambre_froide=data.get("grp_DESCRIPTION_DES_LOCAUX/Chambre_froide_avec_oduits_thermolabiles"),
            source_energie=data.get("grp_DESCRIPTION_DES_LOCAUX/Existence_d_une_source_denergi"),
            vehicule_transport=data.get("grp_DESCRIPTION_DES_LOCAUX/Vehicules_adaptes_pour_le_tran"),
            rayonnage=data.get("grp_DESCRIPTION_DES_LOCAUX/Etageres_palettes_et_armoires"),
            observations=""  # Ajoute ici un champ concaténé si nécessaire
        )

    # 9. Opérations de distribution
    if "grp_VERIFICATION_DES_OPERATION/Verification_et_revision_de_la" in data:
        OperationsDistribution.objects.create(
            inspection=inspection,
            verification_liste_clients=data.get("grp_VERIFICATION_DES_OPERATION/Verification_et_revision_de_la"),
            respect_fefo=data.get("grp_VERIFICATION_DES_OPERATION/Respect_du_principe_de_FEFO"),
            enregistrement_automatique=data.get("grp_VERIFICATION_DES_OPERATION/Enregistrement_automatique"),
            respect_transport=data.get("grp_VERIFICATION_DES_OPERATION/Respect_des_exigence_u_cours_du_transport"),
            observations=""  # Ajoute ici un champ concaténé si nécessaire
        )

    return f"✅ Inspection insérée : {inspection.structure.nom} ({inspection.date})"





MALADIE_MAPPING = {
    "peripneumoniecontagieusebovine": "PPCB",
    "Pasteurellosebovine":"PASTEURELLOSE",
    "Charbonbactéridien":"CHARBON BACTERIDIEN",
    "DNCB":"DNCB",
    "PPR":"PPR",
    "FVR":"FVR",
    "RAGE":"RAGE",
    "TUBERCULOSE BOVINE":"TUBERCULOSE BOVINE",
    "PPCB":"PPCB",
    "Pasteurellosepr":"PASTEURELLOSE",
    "Peripneumoniecontagieusebovine":"PPCB",
    "ppcb": "PPCB",
    "ppr": "PPR",
    "pestedespetitsruminants": "PPR",
    "botulisme": "BOTULISME",
    "pasteurellose": "PASTEURELLOSE",
    "pasteurelloseproubovine": "PASTEURELLOSE",
    "charbon_sympto": "CHARBON SYMPTOMATIQUE",
    "charbonsymptomatique": "CHARBON SYMPTOMATIQUE",
    "charbonbacteridien": "CHARBON BACTERIDIEN",
    "Charbonbactéridien":"CHARBON BACTERIDIEN",
    "charbon_bact_ridien": "CHARBON BACTERIDIEN",
    "entérotoxemies": "ENTEROTOXEMIE",
    "clavelee": "CLAVELEE",
    "peste__quine": "PESTE EQUINE",
    "pesteequine": "PESTE EQUINE",
    "newcastle": "NEWCASTLE",
    "dncb": "DNCB",
    "dermatosenodulairecontagieusebovine": "DNCB",
    "rage": "RAGE",
    "fievreaphteuse": "FIEVRE APHTEUSE",
    "fi_vre_aphteuse": "FIEVRE APHTEUSE",
    "fievrevalleerift": "FVR",
    "fi_vre_de_la_vall_e_du_rift": "FVR",
    "influenzaaviairepathogene": "IAHP",
    "tuberculosebovine": "TUBERCULOSE BOVINE",
    "tuberculoseaviaire": "TUBERCULOSE AVIAIRE",
    "gumboro": "GUMBORO",
    "brucelloseppcb": "BRUCELLOSE",
    "brucellose": "BRUCELLOSE",
}


def normalize_text(text):
    if not text:
        return ""
    text = unicodedata.normalize("NFD", text).encode("ascii", "ignore").decode("utf-8")
    return re.sub(r"[^a-z0-9]", "", text.lower()).strip()

def format_maladie(nom):
    nom = nom.strip().lower().replace(" ", "").replace("-", "").replace("_", "")
    return MALADIE_MAPPING.get(nom, nom.upper())


ESPECE_MAPPING = {
    "bovin": "Bovin",
    "ovin": "Ovin",
    "caprin": "Caprin",
    "camelins": "Camelin",
    "camelin": "Camelin",
    "porcin": "Porcin",
    "asin": "Asin",
    "equide": "Équidé",
    "volaille": "Volaille",
    "chien":"Chien",
    "chat":"Chat"

}

import re

def extract_clean_espece(espece_raw):
    """
    Extrait et nettoie le nom d'espèce à partir d'une chaîne brute comme 'OvinsPPB'
    en coupant au changement de casse (minuscule → majuscule) et en mappant avec ESPECE_MAPPING.
    """
    if not espece_raw:
        return ""

    # Trouver la position du premier changement minuscule → majuscule
    match = re.search(r'(?<=[a-zéèêûîôàùâç])(?=[A-Z])', espece_raw)
    if match:
        espece_base = espece_raw[:match.start()]
    else:
        espece_base = espece_raw

    # Supprimer le 's' final si présent
    if espece_base.lower().endswith("s"):
        espece_base = espece_base[:-1]

    # Normaliser en minuscules
    espece_base = espece_base.lower()

    # Retourner la forme mappée ou avec majuscule initiale
    return ESPECE_MAPPING.get(espece_base, espece_base.capitalize())


def get_or_create_campagne(date_vaccination):
    year = date_vaccination.year
    campagne_name = f"{year}-{year + 1}" if date_vaccination.month >= 10 else f"{year - 1}-{year}"
    campagne, _ = Campagne.objects.get_or_create(Campagne=campagne_name)
    return campagne

from django.db import transaction

@transaction.atomic
def parse_vaccination_data(data, formulaire=None):
    messages = []
    try:
        idkobo = data.get("_id")
        print(f"🟡 Traitement vaccination ID KOBO : {idkobo}")

        # Date & campagne
        date_vaccination = parse_date(data.get("DateVacc", ""))
        campagne = get_or_create_campagne(date_vaccination)

        # Localisation
        region_nom = data.get("GrpLocVaccination/qSub1", "INCONNU").strip().upper()
        dept_nom = data.get("GrpLocVaccination/qSub2", "INCONNU").strip().upper()
        commune_nom = data.get("GrpLocVaccination/qSub3", "INCONNU").strip().upper()
        region, _ = Region.objects.get_or_create(Nom=region_nom)
        departement, _ = Departement.objects.get_or_create(Nom=dept_nom, Region=region)
        commune, _ = Commune.objects.get_or_create(Nom=commune_nom, DepartementID=departement)

        # Liste des vaccinations
        vaccinations = data.get("GrpVaccination", [])
        if isinstance(vaccinations, dict):
            vaccinations = [vaccinations]

        for vac in vaccinations:
            maladie_raw = vac.get("GrpVaccination/MaladieVaccination", "")
            maladie_nom = format_maladie(maladie_raw)

            if not maladie_nom or maladie_nom.upper() in ["", "INCONNUE", "AUTRE"]:
                print("❌ Maladie invalide. Ignorée.")
                continue

            maladie, _ = Maladie.objects.get_or_create(Maladie=maladie_nom)

            # Espèce
            espece_raw = vac.get("GrpVaccination/EspeceVaccination", "")
            espece_nom = extract_clean_espece(espece_raw)
            print(f"🔎 Espèce brute reçue : {espece_raw} → ✅ Nettoyée : {espece_nom}")
            espece, _ = Espece.objects.get_or_create(Espece=espece_nom)

            # Lier maladie ↔ espèce
            if not maladie.Espece.filter(id=espece.id).exists():
                maladie.Espece.add(espece)
                print(f"🔗 Lien maladie–espèce ajouté : {maladie_nom} ↔ {espece_nom}")

            effectif_vaccine = int(vac.get("GrpVaccination/animaux_vaccines", 0) or 0)
            effectif_marque = 0
            if espece_nom in ["Ovin", "Caprin"]:
                if vac.get("GrpVaccination/Animaux_encoche", "").lower() == "oui":
                    effectif_marque = int(vac.get("GrpVaccination/nbre_animaux_vaccines", 0) or 0)

            obj = ChiffreVaccination.objects.filter(
                idkobo=idkobo, maladie=maladie, espece=espece
            ).first()
            if obj:
                updated = (
                    str(obj.date_vaccination) != str(date_vaccination) or
                    obj.campagne != campagne or
                    obj.region != region or
                    obj.departement != departement or
                    obj.commune != commune or
                    obj.effectif_vacciné != effectif_vaccine or
                    obj.effectif_marqué != effectif_marque 
                    
                )
                if updated:
                    obj.date_vaccination = date_vaccination
                    obj.campagne = campagne
                    obj.region = region
                    obj.departement = departement
                    obj.commune = commune
                    obj.effectif_vacciné = effectif_vaccine
                    obj.effectif_marqué = effectif_marque
                   
                    obj.save()
                    messages.append(f"🔄 Vaccination mise à jour : {maladie_nom} - {espece_nom}")
            else:
                ChiffreVaccination.objects.create(
                    date_vaccination=date_vaccination,
                    campagne=campagne,
                    maladie=maladie,
                    espece=espece,
                    effectif_vacciné=effectif_vaccine,
                    effectif_marqué=effectif_marque,
                    region=region,
                    departement=departement,
                    commune=commune,
                    idkobo=idkobo,
                    chiffre_kbt=True,
                )
                messages.append(f"✅ Vaccination insérée : {maladie_nom} - {espece_nom}")

    except Exception as e:
        print(f"🔥 Erreur : {e}")
        messages.append(f"⚠️ Erreur traitement vaccination ID {data.get('_id')}: {e}")

    return messages




@transaction.atomic
def parse_objectif_vaccination(data, formulaire=None):
    try:
        id_kobo = data.get("_id")
        annee = data.get("PRECISEZ_ANNEE")
        if not annee:
            print(f"⚠️ Année manquante pour ID Kobo {id_kobo}")
            return

        campagne_label = f"{annee}-{int(annee) + 1}"
        campagne, _ = Campagne.objects.get_or_create(Campagne=campagne_label)

        region_nom = data.get("PRECISEZ_LA_REGION", "").strip().upper()
        if not region_nom:
            print(f"⚠️ Région manquante pour ID Kobo {id_kobo}")
            return

        region, _ = Region.objects.get_or_create(Nom__iexact=region_nom, defaults={"Nom": region_nom})

        # Liste des objectifs par espèce/maladie/champ JSON
        objectifs = [
            {"espece": "Bovin", "champ": "CIBLE_BOVINS", "maladie": "PPCB"},
            {"espece": "Ovin", "champ": "CIBLE_OVINS", "maladie": "PPR"},
            {"espece": "Caprin", "champ": "CIBLE_CAPRINS", "maladie": "PPR"},
            {"espece": "Camelidé", "champ": "CIBLE_CAMELINS", "maladie": "PASTEURELLOSE"},
        ]

        for obj in objectifs:
            espece_nom = obj["espece"]
            maladie_nom = obj["maladie"]
            champ_json = obj["champ"]

            try:
                objectif_val = int(data.get(champ_json, 0))
            except (ValueError, TypeError):
                continue  # Champ non valide ou absent

            if objectif_val <= 0:
                continue  # Valeur non pertinente

            espece, _ = Espece.objects.get_or_create(Espece=espece_nom)
            maladie, _ = Maladie.objects.get_or_create(Maladie=maladie_nom, defaults={"Type": "Animale"})

            # Lier maladie ↔ espèce si ce n’est pas déjà fait
            if not maladie.Espece.filter(id=espece.id).exists():
                maladie.Espece.add(espece)

            # Recherche d’un objectif existant
            obj_db = ObjectifVaccination.objects.filter(
                campagne=campagne,
                espece=espece,
                maladie=maladie,
                region=region
            ).first()

            if obj_db:
                if obj_db.objectif != objectif_val or obj_db.effectif_eligible != objectif_val:
                    obj_db.objectif = objectif_val
                    obj_db.effectif_eligible = objectif_val
                    obj_db.save()
                    print(f"🔄 Objectif mis à jour : {maladie_nom} - {espece_nom} - {region_nom}")
            else:
                ObjectifVaccination.objects.create(
                    campagne=campagne,
                    espece=espece,
                    maladie=maladie,
                    region=region,
                    objectif=objectif_val,
                    effectif_eligible=objectif_val
                )
                print(f"✅ Objectif inséré : {maladie_nom} - {espece_nom} - {region_nom}")

    except Exception as e:
        print(f"🔥 Erreur traitement ObjectifVaccination (ID {data.get('_id')}): {e}")






import pandas as pd
from pathlib import Path
from django.db import transaction

# Liste globale pour stocker les foyers ignorés
foyers_ignores_liste = []

def enregistrer_foyer_ignore_console(idkobo, region, departement, commune, espece, maladie, motif):
    ligne = {
        "ID KOBO": idkobo,
        "Région": region,
        "Département": departement,
        "Commune": commune,
        "Espèce brute": espece,
        "Maladie brute": maladie,
        "Motif": motif
    }
    foyers_ignores_liste.append(ligne)

def afficher_foyers_ignores():
    if foyers_ignores_liste:
        print("\n--- 🛑 Foyers ignorés ---")
        df = pd.DataFrame(foyers_ignores_liste)
        print(df.to_markdown(index=False))
    else:
        print("\n✅ Aucun foyer ignoré.")

@transaction.atomic
def parse_surveillance_data(data, formulaire=None):
    messages = []
    try:
        idkobo = data.get("_id")
        print(f"⬹️ Traitement du foyer ID KOBO : {idkobo}")

        region_nom = data.get("GrpLocSuspicion/qSub1", "").strip().upper()
        departement_nom = data.get("GrpLocSuspicion/qSub2", "").strip().upper()
        commune_nom = data.get("GrpLocSuspicion/qSub3", "").strip().upper()

        if not region_nom or not departement_nom or not commune_nom:
            motif = "Localisation incomplète"
            enregistrer_foyer_ignore_console(idkobo, region_nom, departement_nom, commune_nom, "", "", motif)
            return [f"Foyer {idkobo} ignoré : {motif}"]

        region, _ = Region.objects.get_or_create(Nom=region_nom)
        departement, _ = Departement.objects.get_or_create(Nom=departement_nom, Region=region)
        commune, _ = Commune.objects.get_or_create(Nom=commune_nom, DepartementID=departement)

        maladie_raw = data.get("GrpMaladieEvol/qMad1", "")
        maladie_nom = format_maladie(maladie_raw)

        if maladie_nom == "AUTRE":
            maladie_raw = data.get("GrpMaladieEvol/autre_maladie_suspectee", "")
            maladie_nom = format_maladie(maladie_raw)

        if not maladie_nom or maladie_nom.upper() in ["", "INCONNUE"]:
            motif = "Maladie inconnue ou vide"
            enregistrer_foyer_ignore_console(idkobo, region_nom, departement_nom, commune_nom, "", maladie_raw, motif)
            return [f"Foyer {idkobo} ignoré : {motif}"]

        maladie = Maladie.objects.filter(Maladie__iexact=maladie_nom).first()
        if not maladie:
            maladie = Maladie.objects.create(Maladie=maladie_nom, Type="Animale")

        espece_raw = data.get("Grp_troupeau/liste_anisensibles", "").strip()
        espece_nom = extract_clean_espece(espece_raw)

        if not espece_nom or espece_nom.lower() in ["", "inconnue", "autre"]:
            espece_nom = "Non renseignée"

        espece, _ = Espece.objects.get_or_create(Espece__iexact=espece_nom, defaults={"Espece": espece_nom})

        if not maladie.Espece.filter(id=espece.id).exists():
            maladie.Espece.add(espece)

        try:
            lat, lon = data.get('GrpLocSuspicion/Geolocalisation', '0 0').split()[:2]
            latitude = float(lat)
            longitude = float(lon)
        except Exception as e:
            motif = f"Erreur de géolocalisation - {e}"
            enregistrer_foyer_ignore_console(idkobo, region_nom, departement_nom, commune_nom, espece_raw, maladie_nom, motif)
            return [f"Foyer {idkobo} ignoré : {motif}"]

        mesures_raw = data.get("GrpMesureCtrl/MesureCtrl", "") or data.get("Commentaire_mesures_de_control", "")
        mesures_controle = ",".join(mesures_raw.split()) if mesures_raw else ""

        try:
            data_to_check = {
                "espece": espece,
                "maladie": maladie,
                "region": region,
                "departement": departement,
                "commune": commune,
                "longitude": longitude,
                "latitude": latitude,
                "effectif_troupeau": int(data.get('Grp_troupeau/totaltroupeau', 0)),
                "nbre_sujets_malade": int(data.get('Grp_troupeau/total_malade', 0)),
                "nbre_sujets_morts": int(data.get('Grp_troupeau/calcul_animaux_morts', 0)),
                "nbre_sujets_vaccines": int(data.get('GrpMesureCtrl/nbre_d_animaux_vaccin_s', 0)),
                "nbre_sujets_en_quarantaine": int(data.get('GrpMesureCtrl/Nbre_d_animaux_mise_en_quarantaine', 0)),
                "nbre_sujets_traites": int(data.get('Grp_troupeau/Effectif_animaux_malade', 0)),
                "nbre_sujets_abattus": int(data.get('GrpMesureCtrl/nbre_d_animaux_abattus', 0)),
                "nbre_echant_recu": int(data.get('GrpResultLabo/Nombre_echantillon_recu', 0)),
                "nbre_echant_inexploitable": int(data.get('GrpResultLabo/Nombre_echantillon_non', 0)),
                "nbre_echant_positif": int(data.get('GrpResultLabo/Nombre_echantillon_recu', 0)) - int(data.get('GrpResultLabo/Nombre_echantillon_non', 0)),
                "mesure_controle": mesures_controle,
            }
        except Exception as e:
            motif = f"Erreur champ numérique - {e}"
            enregistrer_foyer_ignore_console(idkobo, region_nom, departement_nom, commune_nom, espece_raw, maladie_nom, motif)
            return [f"Foyer {idkobo} ignoré : {motif}"]

        obj = Foyer.objects.filter(idkobo=idkobo).first()
        if obj:
            updated = any(getattr(obj, k) != v for k, v in data_to_check.items())
            if updated:
                for k, v in data_to_check.items():
                    setattr(obj, k, v)
                obj.save()
                messages.append(f"🔄 Foyer {idkobo} mis à jour.")
        else:
            Foyer.objects.create(
                idkobo=idkobo,
                date_rapportage=data.get('Grp_date_suspicion/Date_de_rapportage'),
                localite=data.get('GrpLocSuspicion/Nom_du_village', '').strip(),
                lieu_suspicion=data.get('GrpLocSuspicion/lieuSuspicion', 'AUTRE'),
                nom_lieu_suspicion=data.get('GrpLocSuspicion/Nom_aire_dabattage', data.get('GrpLocSuspicion/Choisissez_le_poste_v_t_rinaire', '')).strip(),
                prelevement_envoye=data.get('ajouter_un_prelevement', 'NON'),
                date_envoi_prelevement=data.get('Grp_date_prelevement/Date_d_envoi_pr_l_vement'),
                nature_prelevement=data.get('GrpEchantillon/Echantillon_prelev', ''),
                resultat_laboratoire=data.get('Voulez_vous_ajouter_un_laborat', 'NON'),
                date_reception_prelevement=data.get('GrpResultLabo/Date_de_r_ception_des_chantillons'),
                date_resultat=data.get('GrpResultLabo/Date_du_r_sultat'),
                recommandations=data.get('GrpResultLabo/Commentaire_r_sultats', ''),
                chiffre_kbt=True,
                **data_to_check
            )
            messages.append(f"✅ Foyer {idkobo} inséré avec succès.")

    except Exception as e:
        motif = f"Erreur inattendue - {e}"
        enregistrer_foyer_ignore_console(idkobo, region_nom, departement_nom, commune_nom, espece_raw, maladie_nom, motif)
        messages.append(f"Foyer {idkobo} ignoré : {motif}")

    return messages

