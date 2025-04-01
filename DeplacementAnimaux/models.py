from django.db import models
from Commune.models import Commune
from Espece.models import Espece

class DeplacementAnimaux(models.Model):
    MODE_TRANSPORT_CHOICES = [
        ('ROUTE', 'Route'),
        ('AIR', 'Air'),
        ('MER', 'Mer'),
        ('RAIL', 'Rail'),
    ]
    from django.contrib.auth.models import User
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    id = models.AutoField(primary_key=True)
    espece = models.ForeignKey(Espece, on_delete=models.CASCADE)  # Clé étrangère vers Espece
    nbre_animaux = models.IntegerField()  # Nombre d'animaux
    numero_certificat = models.CharField(max_length=255, null=True, blank=True)  # Numéro du certificat
    autorite_delivrance_certificat = models.CharField(max_length=255, null=True, blank=True)  # Autorité de délivrance du certificat
    duree_validite_certificat = models.IntegerField(null=True, blank=True)  # Durée de validité du certificat en jours
    copie_certificat = models.FileField(upload_to='certificats/', null=True, blank=True)  # Joindre copie du certificat
    provenance = models.CharField(max_length=100)  # Commune de provenance
    destination = models.CharField(max_length=100)  # Commune de destination
    date_deplacement = models.DateField()  # Date de déplacement
    mode_de_transport = models.CharField(max_length=50, choices=MODE_TRANSPORT_CHOICES, default='ROUTE')  # Moyen de transport
    raison_deplacement = models.TextField(null=True, blank=True)  # Raison du déplacement
    origine= models.CharField(max_length=255, null=True, blank=True)  # Établissement d'origine
    destination = models.CharField(max_length=255, null=True, blank=True)  # Établissement de destination
    proprietaire = models.CharField(max_length=255, null=True, blank=True)
    contact_proprietaire =models.IntegerField()
    duree_deplacement = models.IntegerField(null=True, blank=True)  # Durée du déplacement en jours
    nom_transporteur = models.CharField(max_length=255, null=True, blank=True)  # Nom du transporteur
    contact_transporteur = models.CharField(max_length=50, null=True, blank=True)  # Contact du transporteur

    def __str__(self):
        return f"Déplacement de {self.nbre_animaux} {self.espece} de {self.provenance} à {self.destination} le {self.date_deplacement}"
