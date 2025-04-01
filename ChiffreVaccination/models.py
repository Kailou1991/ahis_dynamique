from django.db import models
from Maladie.models import Maladie
from Espece.models import Espece
from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
from Campagne.models import Campagne

class ChiffreVaccination(models.Model):
    from django.contrib.auth.models import User
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    id = models.AutoField(primary_key=True)  # Auto-incremented ID
    campagne = models.ForeignKey(Campagne, default=0, on_delete=models.CASCADE)
    date_vaccination = models.DateField()  # Date de vaccination
    maladie = models.ForeignKey(Maladie, on_delete=models.CASCADE)  # Clé étrangère vers Maladie
    espece = models.ForeignKey(Espece, on_delete=models.CASCADE)  # Clé étrangère vers Espece
    effectif_vacciné = models.IntegerField()  # Nombre d'animaux vaccinés
    effectif_marqué = models.IntegerField(default=0)  # Nombre d'animaux marqués
    nombre_eleveur = models.IntegerField(default=0)
    doses_perdus_PPR = models.IntegerField(default=0)
    doses_perdus_PPCB = models.IntegerField(default=0)   
    code_equipe = models.CharField(max_length=50,blank=True, null=True)
    region = models.ForeignKey(Region, on_delete=models.CASCADE)  # Clé étrangère vers Region
    departement = models.ForeignKey(Departement, on_delete=models.CASCADE,null=True, blank=True)  # Clé étrangère vers Departement
    commune = models.ForeignKey(Commune, on_delete=models.CASCADE, null=True, blank=True)
  
    created_date = models.DateTimeField(auto_now_add=True)  # Date de création
    updated_date = models.DateTimeField(auto_now=True)  # Date de la dernière mise à jour
    deleted_date = models.DateTimeField(null=True, blank=True)  # Date de suppression
    chiffre_kbt = models.BooleanField(default=False)  # Indicateur pour Chiffre KBT
    idkobo = models.CharField(max_length=255,blank=True, null=True)
    def __str__(self):
        return f"Vaccination de {self.effectif_vacciné} pour {self.maladie} le {self.date_vaccination}"
