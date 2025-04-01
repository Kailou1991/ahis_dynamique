from django.db import models
from Maladie.models import Maladie
from Region.models import Region
from Espece.models import Espece
from Departement.models import Departement
from Commune.models import Commune
from Laboratoire.models import Laboratoire
from TypeTestLabo.models import TypeTestLabo
from multiselectfield import MultiSelectField


class Foyer(models.Model):
    VACCINATION_CHOICES = [
        ('OUI', 'Oui'),
        ('NON', 'Non'),
    ]
    RESULTAT_LABO_CHOICES = [
        ('OUI', 'Oui'),
        ('NON', 'Non'),
    ]

    NATURE_PRELEVEMENT_CHOICES = [
        ('PRELEVEMENT_SANGUIN', 'Prélèvements sanguins'),
        ('PRELEVEMENT_CUTANE', 'Prélèvements cutanés'),
        ('PRELEVEMENT_URINAIRE', 'Prélèvements urinaires'),
        ('PRELEVEMENT_NASAL_PHARYNGE', 'Prélèvements nasaux et pharyngés'),
        ('PRELEVEMENT_LAIT', 'Prélèvements de lait'),
        ('PRELEVEMENT_TISSU', 'Prélèvements de tissus'),
        ('PRELEVEMENT_FECAUX', 'Prélèvements fécaux'),
        ('PRELEVEMENT_REIN', 'Reins'),
        ('PRELEVEMENT_FOIE', 'Foie'),
        ('PRELEVEMENT_COEUR', 'Cœur'),
        ('PRELEVEMENT_POUMON', 'Poumons'),
        ('PRELEVEMENT_PANCREAS', 'Pancréas'),
        ('PRELEVEMENT_INTESTIN', 'Intestins'),
        ('PRELEVEMENT_CORNEE', 'Cornées'),
        ('PRELEVEMENT_MOELLE_OSSEUSE', 'Moelle osseuse'),
        ('TETE', 'Tête'),
    ]
    MESURE_CONTROLE_CHOICES = [
        ('QUARANTAINE', 'Quarantaine'),
        ('VACCINATION', 'Vaccination'),
        ('TRAITEMENT_ANTIPARASITAIRE', 'Traitement antiparasitaire'),
        ('DESINFECTION', 'Désinfection'),
        ('ISOLEMENT', 'Isolement'),
        ('ABATTAGE_SANITAIRE', 'Abattage sanitaire'),
        ('SURVEILLANCE', 'Surveillance'),
        ('CONTROLE_MOUVEMENT', 'Contrôle des mouvements'),
        ('EDUCATION', 'Éducation et sensibilisation'),
        ('REGLEMENTATION', 'Réglementation'),
        ('TEST_DIAGNOSTIQUE', 'Test diagnostique'),
        ('TRAITEMENT_MEDICAL', 'Traitement médical'),
        ('CONTROLE_ENVIRONNEMENTAL', 'Contrôle environnemental'),
        ('GESTION_DECHETS', 'Gestion des déchets'),
        ('BIOSECURITE', 'Biosécurité'),
        ('AUCUNE', 'Aucune'),
    ]
    LIEU_SUSPICION_CHOICES = [
        ('ABATTOIR', 'Abattoir'),
        ('AIRE_ABATTAGE', 'Aire d\'abattage'),
        ('MARCHE', 'Marché'),
        ('POINT_EAU', 'Point d\'eau'),
        ('FERME', 'Ferme'),
        ('ZOO', 'Zoo'),
        ('CLINIQUE', 'Clinique vétérinaire'),
        ('AUTRE', 'Autre'),
    ]
    from django.contrib.auth.models import User
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    id = models.AutoField(primary_key=True)  # ID auto-incrémenté
    date_rapportage = models.DateField() 
    espece=models.ForeignKey(Espece,on_delete=models.CASCADE)
    maladie = models.ForeignKey(Maladie, on_delete=models.CASCADE)  # Clé étrangère vers Maladie
    region = models.ForeignKey(Region, on_delete=models.CASCADE)  # Clé étrangère vers Region
    departement = models.ForeignKey(Departement, on_delete=models.CASCADE)  # Clé étrangère vers Departement
    commune = models.ForeignKey(Commune, on_delete=models.CASCADE)  # Clé étrangère vers Commune
    localite = models.CharField(max_length=255)  # Localité
    lieu_suspicion = models.CharField(max_length=20, choices=LIEU_SUSPICION_CHOICES, default='AUTRE')  # Lieu de suspicion
    nom_lieu_suspicion = models.CharField(max_length=255, blank=True, null=True)  # Nom du lieu de suspicion
    longitude = models.FloatField(default=0,null=True,blank=True)  # Longitude
    latitude = models.FloatField(default=0,null=True,blank=True)  # Latitude
    effectif_troupeau = models.IntegerField(default=0)  # Nombre de sujets du troupeau
    nbre_sujets_malade = models.IntegerField(default=0,null=True,blank=True)  # Nombre de sujets malades
    nbre_sujets_morts = models.IntegerField(default=0,null=True,blank=True)  # Nombre de sujets morts
    nbre_sujets_traites = models.IntegerField(default=0,null=True,blank=True)  # Nombre de sujets traités
    nbre_sujets_vaccines = models.IntegerField(default=0,null=True,blank=True)  # Nombre de sujets vaccinés
    nbre_sujets_en_quarantaine = models.IntegerField(default=0,null=True,blank=True)  # Nombre de sujets en quarantaine
    nbre_sujets_abattus = models.IntegerField(default=0,null=True,blank=True)  # Nombre de sujets en quarantaine
    nbre_des_cas_de_morsure_humains = models.IntegerField(default=0,null=True,blank=True)  # Nombre d'humains atteints
    nbre_des_cas_de_morsure_animaux = models.IntegerField(default=0,null=True,blank=True)  # Nombre d'humains atteints
    mesure_controle = MultiSelectField(
    choices=MESURE_CONTROLE_CHOICES,
    default='AUCUNE',
    help_text="Sélectionnez une ou plusieurs mesures de contrôle applicables."
)
    prelevement_envoye = models.CharField(max_length=3,null=True, choices=RESULTAT_LABO_CHOICES, default='NON')  # Prélèvement envoyé
    date_envoi_prelevement = models.DateField(null=True,blank=True)  # Date d'envoi du prélèvement
    nature_prelevement = MultiSelectField(
    choices=NATURE_PRELEVEMENT_CHOICES,
    default='PRELEVEMENT_SANGUIN',
    help_text="Sélectionnez un ou plusieurs types de prélèvements effectués."
)
    vaccinations_recentes = models.CharField(max_length=3,null=True, choices=VACCINATION_CHOICES, default='NON')  # Vaccinations récentes
    maladie_vaccination = models.ForeignKey(Maladie, on_delete=models.SET_NULL, null=True, blank=True, related_name='maladie_vaccination')  # Maladie pour laquelle la vaccination a été faite
    date_vaccination = models.DateField(null=True, blank=True)  # Date de la vaccination
    resultat_laboratoire = models.CharField(max_length=3, choices=RESULTAT_LABO_CHOICES, default='NON')  # Résultats du laboratoire
    date_reception_prelevement = models.DateField(null=True, blank=True)  # Date de réception du prélèvement
    date_resultat = models.DateField(null=True, blank=True)  # Date des résultats
    nbre_echant_recu = models.IntegerField(default=0,null=True)  # Nombre d'échantillons positifs
    nbre_echant_positif = models.IntegerField(default=0,null=True)  # Nombre d'échantillons positifs
    nbre_echant_inexploitable = models.IntegerField(default=0,null=True)  # Nombre d'échantillons positifs 
    laboratoire = models.ForeignKey(Laboratoire,blank=True, null=True, on_delete=models.CASCADE)  # Clé étrangère vers Laboratoire
    type_test_labo = models.ForeignKey(TypeTestLabo,blank=True, null=True, on_delete=models.CASCADE)  # Clé étrangère vers TypeTestLabo
    Commentaire_labo = models.CharField(max_length=255, blank=True, null=True)  # Nom du lieu de suspicion
    chiffre_kbt = models.BooleanField(default=False)  # Indicateur pour Chiffre KBT
    idkobo = models.CharField(max_length=255,blank=True, null=True)
   
    def __str__(self):
        return f"Foyer de maladie - {self.localite} ({self.date_rapportage})"
    
   
class Periode(models.Model):
    name = models.CharField(max_length=100)
    start_date = models.DateField()
    end_date = models.DateField()

    def __str__(self):
        return self.name

