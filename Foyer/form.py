from django import forms
from .models import Foyer, Maladie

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
            'prelevement_envoye', 'date_envoi_prelevement','nature_prelevement', 'nbre_echant_recu', 'nbre_echant_positif',
            'nbre_echant_inexploitable', 'nbre_echant_nonconforme',
             'resultat_laboratoire','date_reception_prelevement', 'date_resultat', 'laboratoire',
            'type_test_labo', 'service_labo', 'absence_reactifs',
            'resultats_nonconformes', 'recommandations_suivi', 'fichier_resultat',
        ]
        widgets = {
            'date_rapportage': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'date_vaccination': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'mesure_controle':forms.SelectMultiple(attrs={'class': 'form-control', 'id': 'mesure_controle'}),
            'date_envoi_prelevement': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'date_reception_prelevement': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'date_resultat': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'recommandations_suivi': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super(FoyerForm, self).__init__(*args, **kwargs)

        self.fields['maladie'].queryset = Maladie.objects.none()

        if 'espece' in self.data:
            try:
                espece_id = int(self.data.get('espece'))
                self.fields['maladie'].queryset = Maladie.objects.filter(espece_id=espece_id)
            except (ValueError, TypeError):
                pass
        elif self.instance.pk and self.instance.espece:
            self.fields['maladie'].queryset = Maladie.objects.filter(espece=self.instance.espece)

        for field in self.fields:
            if not isinstance(self.fields[field].widget, (forms.FileInput, forms.DateInput, forms.Textarea)):
                self.fields[field].widget.attrs['class'] = 'form-control'

        js_ids = [
            'espece', 'maladie', 'region', 'departement', 'commune',
            'mesure_controle',
            'nbre_des_cas_de_morsure_humains', 'nbre_des_cas_de_morsure_animaux',
            'nbre_sujets_traites', 'nbre_sujets_vaccines',
            'nbre_sujets_en_quarantaine', 'nbre_sujets_abattus'
        ]
        for field_id in js_ids:
            if field_id in self.fields:
                self.fields[field_id].widget.attrs.update({
                    'id': f'id_{field_id}',
                    'data-js-control': 'true'
                })
