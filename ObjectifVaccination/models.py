from django.db import models
from Region.models import Region
from Espece.models import Espece
from Campagne.models import Campagne
from Departement.models import Departement
from Commune.models import Commune
from Maladie.models import Maladie
# Create your models here.
class ObjectifVaccination(models.Model):
    from django.contrib.auth.models import User
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    
    id = models.AutoField(primary_key=True)  # ID auto-incrémenté
    campagne = models.ForeignKey(Campagne, on_delete=models.CASCADE)  # Clé étrangère vers Année
    effectif_eligible = models.IntegerField()  # Effectif éligible pour la vaccination
    objectif = models.IntegerField()  # Objectif de vaccination
    espece = models.ForeignKey(Espece, on_delete=models.CASCADE)  # Clé étrangère vers Espece
    maladie = models.ForeignKey(Maladie, on_delete=models.CASCADE)  # Clé étrangère vers Maladie
    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    departement = models.ForeignKey(Departement, on_delete=models.CASCADE,null=True, blank=True,default=None)  # Clé étrangère vers Region
    commune = models.ForeignKey(Commune, on_delete=models.CASCADE, null=True, blank=True,default=None)
  
    def __str__(self):
        return f"Objectif de vaccination pour {self.espece} contre {self.maladie}"
