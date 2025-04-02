from django.db import models
from Maladie.models import Maladie
from Espece.models import Espece
from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
from Campagne.models import Campagne
from django.contrib.auth.models import User

class ChiffreVaccination(models.Model):
    TYPE_EQUIPE_CHOICES = [
        ('publique', 'Publique'),
        ('privee', 'Privée'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    id = models.AutoField(primary_key=True)
    campagne = models.ForeignKey(Campagne, default=0, on_delete=models.CASCADE)
    date_vaccination = models.DateField()
    maladie = models.ForeignKey(Maladie, on_delete=models.CASCADE)
    espece = models.ForeignKey(Espece, on_delete=models.CASCADE)
    effectif_vacciné = models.IntegerField()
    effectif_marqué = models.IntegerField(default=0,null=True)
    nombre_eleveur = models.IntegerField(default=0,null=True)
    doses_perdus_PPR = models.IntegerField(default=0,null=True)
    doses_perdus_PPCB = models.IntegerField(default=0,null=True)
    code_equipe = models.CharField(max_length=50, blank=True, null=True)
    
    # ✅ Nouveau champ ajouté ici
    type_equipe = models.CharField(
        max_length=10,
        choices=TYPE_EQUIPE_CHOICES,
        default='publique',
        verbose_name="Type d'équipe"
    )

    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    departement = models.ForeignKey(Departement, on_delete=models.CASCADE, null=True, blank=True)
    commune = models.ForeignKey(Commune, on_delete=models.CASCADE, null=True, blank=True)
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)
    deleted_date = models.DateTimeField(null=True, blank=True)
    chiffre_kbt = models.BooleanField(default=False)
    idkobo = models.CharField(max_length=255, blank=True, null=True)

    def __str__(self):
        return f"Vaccination de {self.effectif_vacciné} pour {self.maladie} le {self.date_vaccination}"
