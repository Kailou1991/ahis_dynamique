from django.db import models
from Region.models import Region
from Commune.models import Commune
from Departement.models import Departement
from datetime import datetime

class Infrastructure(models.Model):
    TYPE_PROPRIETAIRE=[

       ('PUBLIQUE','Publique'),
       ('PRIVEE','Privée'),
    ]
    TYPE_INFRASTRUCTURE_CHOICES = [
         ('PHARMACIE', 'Pharmacie'),
        ('CLINIQUE', 'Clinique vétérinaire'),
        ('CABINET', 'Cabinet vétérinaire'),
        ('HOPITAL', 'Hôpital vétérinaire'),
        ('LABORATOIRE', 'Laboratoire vétérinaire'),
        ('REFUGE', 'Refuge pour animaux'),
        ('DEPOT', 'Dépôt vétérinaire'),
        ('CENTRE_REHABILITATION', 'Centre de réhabilitation'),
        ('SOCIETE', 'Société de services vétérinaires'),
        ('ELEVAGE', 'Établissement d\'élevage'),
        ('FOURNISSEUR', 'Fournisseur de produits vétérinaires'),
        ('INSTITUT_FORMATION', 'Institut de formation'),
        ('ASSOCIATION', 'Association vétérinaire'),
        ('MEDIATHEQUE', 'Médiathèque vétérinaire'),
    ]

    ETAT_CHOICES = [
        ('FONCTIONNEL', 'Fonctionnel'),
        ('NON_FONCTIONNEL', 'Non fonctionnel'),
        ('REHABILITATION', 'En cours de réhabilitation'),
        ('CONSTRUCTION', 'En cours de construction'),
        ('MAUVAIS', 'Mauvais'),
    ]

    UNITE_CAPACITE_CHOICES = [
        ('ANIMAUX', 'Nombre d\'animaux'),
        ('LITRES', 'Litres'),
        ('M3', 'Mètres cubes'),
        ('KG', 'Kilogrammes'),
        ('PERSONNES', 'Nombre de personnes'),
        ('AUTRE', 'Autre'),
    ]
    from django.contrib.auth.models import User
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    id = models.AutoField(primary_key=True)
    type_proprietaire = models.CharField(max_length=50, choices=TYPE_PROPRIETAIRE,default='PUBLIQUE')  # Type d'infrastructure vétérinaire
    type_infrastructure = models.CharField(max_length=50, choices=TYPE_INFRASTRUCTURE_CHOICES)  # Type d'infrastructure vétérinaire
    etat = models.CharField(max_length=20, choices=ETAT_CHOICES)  # État de l'infrastructure
    date_construction = models.DateField(null=True, blank=True)  # Date de construction de l'infrastructure
    capacite = models.IntegerField(null=True, blank=True)  # Capacité de l'infrastructure
    unite_capacite = models.CharField(max_length=20, choices=UNITE_CAPACITE_CHOICES, null=True, blank=True)  # Unité de mesure de la capacité
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)  # Latitude de l'infrastructure
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)  # Longitude de l'infrastructure
    date_derniere_inspection = models.DateField(null=True, blank=True)  # Date de la dernière inspection
    responsable_inspection = models.CharField(max_length=100, null=True, blank=True)  # Responsable de l'inspection
    commentaires = models.TextField(null=True, blank=True)  # Commentaires ou notes supplémentaires
    date_mise_a_jour = models.DateTimeField(auto_now=True)  # Date de la dernière mise à jour des informations
    nom_infrastructure = models.CharField(max_length=255,blank=True)  # Nom de l'établissement paravétérinaire
    nom_proprietaire = models.CharField(max_length=255,blank=True)  # Nom du propriétaire
    adrresse_proprietaire = models.CharField(max_length=255,blank=True)  # Nom du propriétaire
    grade_proprietaire = models.CharField(max_length=100,blank=True)  # Grade du propriétaire (ex: vétérinaire, technicien)
    autorisation_ouverture = models.BooleanField(default=False)  # Autorisation d'ouverture (OUI/NON)
    Document_autorisation_ouverture = models.FileField(upload_to='Document_autorisation_ouverture/', null=True,blank=True)  # Autorisation d'ouverture
    date_ouverture = models.DateField(default=datetime.today)
    nbre_employer_creation = models.IntegerField(default=0)  # Nombre d'employés lors de la création
    nbre_employer_actuelle = models.IntegerField(default=0)  # Nombre d'employés actuels
    region = models.ForeignKey(Region, on_delete=models.CASCADE)  # Clé étrangère vers Region
    departement = models.ForeignKey(Departement, on_delete=models.CASCADE)  # Clé étrangère vers Departement
    commune = models.ForeignKey(Commune, on_delete=models.CASCADE)  # Clé étrangère vers Commune
    localite = models.CharField(max_length=100)  # Localité de l'infrastructure
   

  
    def __str__(self):
        return f"{self.type_infrastructure} in {self.commune} ({self.region}) - {self.etat}"
