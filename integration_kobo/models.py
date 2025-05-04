from django.db import models

class FormulaireKobo(models.Model):
    nom = models.CharField(max_length=100)
    uid = models.CharField(max_length=50)
    modele_django = models.CharField(max_length=100)  # nom du modèle cible
    parser = models.CharField(max_length=100)         # nom de la fonction parser
    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom

class SyncLog(models.Model):
    formulaire = models.ForeignKey(FormulaireKobo, on_delete=models.CASCADE)
    date_sync = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20)
    message = models.TextField()

    def __str__(self):
        return f"{self.formulaire.nom} - {self.date_sync}"
