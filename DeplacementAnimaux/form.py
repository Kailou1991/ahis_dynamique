from django import forms
from .models import DeplacementAnimaux

class DeplacementAnimauxForm(forms.ModelForm):
    class Meta:
        model = DeplacementAnimaux
        fields = [
            'espece',
            'nbre_animaux',
            'numero_certificat',
            'autorite_delivrance_certificat',
            'duree_validite_certificat',
            'copie_certificat',
            'provenance',
            'destination',
            'date_deplacement',
            'mode_de_transport',
            'raison_deplacement',
            'origine',
            'destination',
            'proprietaire',
            'contact_proprietaire',
            'duree_deplacement',
            'nom_transporteur',
            'contact_transporteur'
        ]

        widgets = {
            'espece': forms.Select(attrs={'class': 'form-control'}),
            'nbre_animaux': forms.NumberInput(attrs={'class': 'form-control'}),
            'numero_certificat': forms.TextInput(attrs={'class': 'form-control'}),
            'autorite_delivrance_certificat': forms.TextInput(attrs={'class': 'form-control'}),
            'duree_validite_certificat': forms.NumberInput(attrs={'class': 'form-control'}),
            'copie_certificat': forms.ClearableFileInput(attrs={'class': 'form-control-file'}),
            'provenance': forms.TextInput(attrs={'class': 'form-control'}),
            'destination': forms.TextInput(attrs={'class': 'form-control'}),
            'date_deplacement': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'mode_de_transport': forms.Select(attrs={'class': 'form-control'}),
            'raison_deplacement': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'origine': forms.TextInput(attrs={'class': 'form-control'}),
            'destination': forms.TextInput(attrs={'class': 'form-control'}),
            'proprietaire': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_proprietaire': forms.NumberInput(attrs={'class': 'form-control'}),
            'duree_deplacement': forms.NumberInput(attrs={'class': 'form-control'}),
            'nom_transporteur': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_transporteur': forms.TextInput(attrs={'class': 'form-control'}),
        }
