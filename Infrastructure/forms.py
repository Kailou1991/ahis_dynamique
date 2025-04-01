from django import forms
from .models import Infrastructure, Region, Departement, Commune

class InfrastructureForm(forms.ModelForm):
    class Meta:
        model = Infrastructure
        fields = '__all__'
        widgets = {
            'type_proprietaire': forms.Select(attrs={'class': 'form-control'}),
            'type_infrastructure': forms.Select(attrs={'class': 'form-control'}),
            'etat': forms.Select(attrs={'class': 'form-control'}),
            'date_construction': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
            'capacite': forms.NumberInput(attrs={'class': 'form-control'}),
            'unite_capacite': forms.Select(attrs={'class': 'form-control'}),
            'latitude': forms.NumberInput(attrs={'step': 'any', 'class': 'form-control'}),
            'longitude': forms.NumberInput(attrs={'step': 'any', 'class': 'form-control'}),
            'date_derniere_inspection': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
            'responsable_inspection': forms.TextInput(attrs={'class': 'form-control'}),
            'commentaires': forms.Textarea(attrs={'class': 'form-control'}),
            'nom_infrastructure': forms.TextInput(attrs={'class': 'form-control'}),
            'nom_proprietaire': forms.TextInput(attrs={'class': 'form-control'}),
            'adrresse_proprietaire': forms.TextInput(attrs={'class': 'form-control'}),
            'grade_proprietaire': forms.TextInput(attrs={'class': 'form-control'}),
            'autorisation_ouverture': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'Document_autorisation_ouverture': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'date_ouverture': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}, format='%Y-%m-%d'),
            'nbre_employer_creation': forms.NumberInput(attrs={'class': 'form-control'}),
            'nbre_employer_actuelle': forms.NumberInput(attrs={'class': 'form-control'}),
            'region': forms.Select(attrs={'class': 'form-control', 'id': 'region'}),
            'departement': forms.Select(attrs={'class': 'form-control', 'id': 'departement'}),
            'commune': forms.Select(attrs={'class': 'form-control', 'id': 'commune'}),
            'localite': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        session = kwargs.pop('session', None)
        super(InfrastructureForm, self).__init__(*args, **kwargs)

        if user:
            region_id = session.get('region_id') if session else None
            departement_id = session.get('departement_id') if session else None

            # Admin système: accès à toutes les régions et départements
            if user.is_superuser:
                self.fields['region'].queryset = Region.objects.all()
                self.fields['departement'].queryset = Departement.objects.all()
                self.fields['commune'].queryset = Commune.objects.all()

            # Admin régional: accès seulement à sa région
            elif region_id:
                self.fields['region'].queryset = Region.objects.filter(id=region_id)
                self.fields['departement'].queryset = Departement.objects.filter(Region_id=region_id)
                self.fields['commune'].queryset = Commune.objects.filter(DepartementID__Region_id=region_id)

            # Admin départemental: accès seulement à son département
            if departement_id:
                self.fields['departement'].queryset = Departement.objects.filter(id=departement_id, Region_id=region_id)
                self.fields['commune'].queryset = Commune.objects.filter(DepartementID_id=departement_id)