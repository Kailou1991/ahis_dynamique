# data_initial/forms.py

from django import forms
from .models import KoboToolboxConfig

class KoboToolboxConfigForm(forms.ModelForm):
    class Meta:
        model = KoboToolboxConfig
        fields = [
            'kobo_url', 
            'token_form_vaccination', 
            'uid_form_vaccination', 
            'uid_form_surveillance', 
            'token_form_surveillance',
            'uid_form_mobilite',
            'token_form_mobilite',
            'uid_form_infrastructure',
            'token_form_infrastructure',
            'uid_form_objectif_vaccination',
            'token_form_objectif_vaccination'
        ]
        widgets = {
            'kobo_url': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'http://kf.kobo.local'}),
            'token_form_vaccination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Token de vaccination'}),
            'uid_form_vaccination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UID de vaccination'}),
            'uid_form_surveillance': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UID de surveillance'}),
            'token_form_surveillance': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Token de surveillance'}),
            'uid_form_mobilite': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UID de mobilité'}),
            'token_form_mobilite': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Token de mobilité'}),
            'uid_form_infrastructure': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UID d\'infrastructure'}),
            'token_form_infrastructure': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Token d\'infrastructure'}),
            'uid_form_objectif_vaccination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'UID d\'uid_form_objectif_vaccination'}),
            'token_form_objectif_vaccination': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Token d\'token_form_objectif_vaccination'}),
       
        }