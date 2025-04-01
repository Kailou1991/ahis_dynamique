# data_initial/models.py

from django.db import models

from django.db import models
from django.contrib.auth.models import User

class LogEntry(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='data_initialization_log_entries', null=True,blank=True)
    action = models.CharField(max_length=50)
    model_name = models.CharField(max_length=50)
    object_id = models.CharField(max_length=50)  # Remplacement de PositiveIntegerField par CharField
    timestamp = models.DateTimeField(auto_now_add=True)
    changes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.user} {self.action} {self.model_name} {self.object_id} at {self.timestamp}"
    
class KoboToolboxConfig(models.Model):
   
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    kobo_url = models.URLField()  # Lien vers KoboToolbox
    token_form_vaccination = models.CharField(max_length=255)  # Token pour le formulaire de vaccination
    uid_form_vaccination = models.CharField(max_length=255)  # UID pour le formulaire de vaccination
    uid_form_surveillance = models.CharField(max_length=255)  # UID pour le formulaire de surveillance
    token_form_surveillance = models.CharField(max_length=255)  # Token pour le formulaire de surveillance
    uid_form_mobilite = models.CharField(max_length=255)  # UID pour le formulaire de mobilite
    token_form_mobilite = models.CharField(max_length=255)  # Token pour le formulaire de mobilite
    uid_form_infrastructure = models.CharField(max_length=255)  # UID pour le formulaire de infrastructure
    token_form_infrastructure = models.CharField(max_length=255)  # Token pour le formulaire de     uid_form_mobilite = models.CharField(max_length=255)  # UID pour le formulaire de infrastructure
    uid_form_objectif_vaccination = models.CharField(max_length=255,null=True)  # UID pour le formulaire de _objectif_vaccination
    token_form_objectif_vaccination = models.CharField(max_length=255,null=True)  # Token pour le formulaire de   _objectif_vaccination
    
    created_date = models.DateTimeField(auto_now_add=True)
    updated_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.kobo_url
    
    
    
