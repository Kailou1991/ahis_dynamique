from django import forms
from .models import Foyer

class FoyerForm(forms.ModelForm):
    class Meta:
        model = Foyer
        fields = [
            'date_rapportage', 'espece', 'maladie', 'region', 'departement', 'commune',
            'localite', 'lieu_suspicion', 'nom_lieu_suspicion', 'longitude', 'latitude',
            'effectif_troupeau', 'nbre_sujets_malade', 'nbre_sujets_morts',
            'nbre_des_cas_de_morsure_humains', 'nbre_des_cas_de_morsure_animaux',
            'mesure_controle', 'nbre_sujets_traites', 'nbre_sujets_vaccines',
            'nbre_sujets_en_quarantaine', 'nbre_sujets_abattus',
            'vaccinations_recentes', 'maladie_vaccination', 'date_vaccination',
            'nature_prelevement', 'nbre_echant_recu', 'nbre_echant_positif',
            'nbre_echant_inexploitable', 'nbre_echant_nonconforme',
            'prelevement_envoye', 'resultat_laboratoire', 'date_envoi_prelevement',
            'date_reception_prelevement', 'date_resultat', 'laboratoire',
            'type_test_labo', 'service_labo', 'absence_reactifs',
            'resultats_nonconformes', 'recommandations_suivi', 'fichier_resultat',
        ]
        widgets = {
            'date_rapportage': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_vaccination': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_envoi_prelevement': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_reception_prelevement': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'date_resultat': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'recommandations_suivi': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super(FoyerForm, self).__init__(*args, **kwargs)
        for field in self.fields:
            if not isinstance(self.fields[field].widget, (forms.FileInput, forms.DateInput, forms.Textarea)):
                self.fields[field].widget.attrs['class'] = 'form-control'
