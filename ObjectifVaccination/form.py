from django import forms
from .models import ObjectifVaccination, Region, Departement, Commune, Campagne

class ObjectifVaccinationForm(forms.ModelForm):
    class Meta:
        model = ObjectifVaccination
        fields = ['campagne', 'effectif_eligible', 'objectif', 'espece', 'maladie', 'region','departement','commune']
        widgets = {
            'campagne': forms.Select(attrs={'class': 'form-control'}),
            'effectif_eligible': forms.NumberInput(attrs={'class': 'form-control'}),
            'objectif': forms.NumberInput(attrs={'class': 'form-control'}),
            'espece': forms.Select(attrs={'class': 'form-control'}),
            'maladie': forms.Select(attrs={'class': 'form-control'}),
            'region': forms.Select(attrs={'class': 'form-control'}),
            'departement': forms.Select(attrs={'class': 'form-control'}),
            'commune': forms.Select(attrs={'class': 'form-control'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        effectif_eligible = cleaned_data.get("effectif_eligible")
        objectif = cleaned_data.get("objectif")

        if effectif_eligible is not None and objectif is not None and effectif_eligible < objectif:
            self.add_error('objectif', "L'objectif ne peut pas être supérieur à l'effectif éligible.")

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        session = kwargs.pop('session', None)
        super(ObjectifVaccinationForm, self).__init__(*args, **kwargs)

        # Filtrer les campagnes ouvertes uniquement (affiche Campagne (type) automatiquement via __str__)
        self.fields['campagne'].queryset = Campagne.objects.filter(statut=True)

        if user:
            region_id = session.get('region_id') if session else None
            departement_id = session.get('departement_id') if session else None

            if user.is_superuser:
                self.fields['region'].queryset = Region.objects.all()
            elif region_id:
                self.fields['region'].queryset = Region.objects.filter(id=region_id)
                self.fields['departement'].queryset = Departement.objects.filter(Region_id=region_id)
                self.fields['commune'].queryset = Commune.objects.filter(DepartementID__Region_id=region_id)
            elif departement_id:
                self.fields['departement'].queryset = Departement.objects.filter(id=departement_id, Region_id=region_id)
                self.fields['commune'].queryset = Commune.objects.filter(DepartementID_id=departement_id)
