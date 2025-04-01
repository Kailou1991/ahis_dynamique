from django import forms
from .models import ChiffreVaccination, Region, Departement, Commune, Maladie, Espece

class ChiffreVaccinationForm(forms.ModelForm):
    class Meta:
        model = ChiffreVaccination
        fields = ['campagne', 'idkobo', 'date_vaccination', 'maladie', 'espece', 'effectif_vacciné', 
                  'effectif_marqué', 'nombre_eleveur', 'doses_perdus_PPR', 'doses_perdus_PPCB', 
                  'code_equipe', 'region', 'departement', 'commune']
        widgets = {
            'date_vaccination': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
            'effectif_vacciné': forms.NumberInput(attrs={'class': 'form-control'}),
            'effectif_marqué': forms.NumberInput(attrs={'class': 'form-control'}),
            'nombre_eleveur': forms.NumberInput(attrs={'class': 'form-control'}),
            'doses_perdus_PPR': forms.NumberInput(attrs={'class': 'form-control'}),
            'doses_perdus_PPCB': forms.NumberInput(attrs={'class': 'form-control'}),
            'code_equipe': forms.TextInput(attrs={'class': 'form-control'}),  # ✅ Correction ici
            'campagne': forms.Select(attrs={'class': 'form-control'}),
            'maladie': forms.Select(attrs={'class': 'form-control'}),
            'espece': forms.Select(attrs={'class': 'form-control'}),
            'region': forms.Select(attrs={'class': 'form-control'}),
            'departement': forms.Select(attrs={'class': 'form-control'}),
            'commune': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        session = kwargs.pop('session', None)
        super(ChiffreVaccinationForm, self).__init__(*args, **kwargs)

        # Initialiser les champs avec les valeurs actuelles
        if self.instance and self.instance.pk:
            self.fields['date_vaccination'].initial = self.instance.date_vaccination.strftime('%Y-%m-%d') if self.instance.date_vaccination else ''
            self.fields['departement'].initial = self.instance.departement
            self.fields['commune'].initial = self.instance.commune

        # Filtrer les maladies présentes dans ChiffreVaccination
        self.fields['maladie'].queryset = Maladie.objects.filter(
            id__in=ChiffreVaccination.objects.values('maladie')
        ).distinct()

        # Filtrer les espèces présentes dans ChiffreVaccination
        self.fields['espece'].queryset = Espece.objects.filter(
            id__in=ChiffreVaccination.objects.values('espece')
        ).distinct()

        # Filtrer les régions et départements en fonction de la session utilisateur
        if user:
            region_id = session.get('region_id') if session else None
            departement_id = session.get('departement_id') if session else None

            # Filtrer les régions
            if region_id:
                self.fields['region'].queryset = Region.objects.filter(id=region_id)
            else:
                self.fields['region'].queryset = Region.objects.all()

            # Filtrer les départements en fonction de la région
            if region_id:
                if departement_id:
                    self.fields['departement'].queryset = Departement.objects.filter(id=departement_id, Region_id=region_id)
                else:
                    self.fields['departement'].queryset = Departement.objects.filter(Region_id=region_id)
            else:
                self.fields['departement'].queryset = Departement.objects.all()

            # Filtrer les communes en fonction du département
            if departement_id:
                self.fields['commune'].queryset = Commune.objects.filter(DepartementID_id=departement_id)
            else:
                self.fields['commune'].queryset = Commune.objects.all()

    def clean_effectif_vacciné(self):
        effectif_vacciné = self.cleaned_data.get('effectif_vacciné')
        if effectif_vacciné <= 0:
            raise forms.ValidationError("Le nombre d'animaux vaccinés doit être supérieur à 0.")
        return effectif_vacciné

    def clean_effectif_marqué(self):
        effectif_marqué = self.cleaned_data.get('effectif_marqué')
        if effectif_marqué < 0:
            raise forms.ValidationError("Le nombre d'animaux marqués ne peut pas être négatif.")
        return effectif_marqué

    def clean(self):
        cleaned_data = super().clean()
        effectif_vacciné = cleaned_data.get('effectif_vacciné')
        effectif_marqué = cleaned_data.get('effectif_marqué')

        if effectif_vacciné is not None and effectif_marqué is not None:
            if effectif_marqué > effectif_vacciné:
                self.add_error('effectif_marqué', "Le nombre d'animaux marqués ne peut pas dépasser le nombre d'animaux vaccinés.")