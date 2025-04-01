from django import forms
from .models import Produit, Enregistrement,Partenaire, Structure
class ProduitForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = '__all__'
        widgets = {
            'user': forms.HiddenInput(),
            'nom_du_produit': forms.TextInput(attrs={'class': 'form-control'}),
            'classe_therapeutique': forms.Select(attrs={'class': 'form-control'}),
            'familles_antibiotiques': forms.Select(attrs={'class': 'form-control'}),
            'forme_pharmaceutique': forms.TextInput(attrs={'class': 'form-control'}),
            'substances_actives': forms.TextInput(attrs={'class': 'form-control'}),
            'numero_autorisation_AMM': forms.TextInput(attrs={'class': 'form-control'}),
            'date_delivrance_AMM':forms.DateInput(attrs={'class': 'form-control', 'type': 'date'},format='%Y-%m-%d'),
            'numero_decision_AMM': forms.TextInput(attrs={'class': 'form-control'}),
            'status_AMM': forms.Select(attrs={'class': 'form-control'}),
        }

class EnregistrementForm(forms.ModelForm):
    class Meta:
        model = Enregistrement
        fields = '__all__'
        widgets = {
            'user': forms.HiddenInput(),
            'produit': forms.Select(attrs={'class': 'form-control','id':'produit-select'}),
            'type_enregistrement': forms.Select(attrs={'class': 'form-control'}),
            'quantité_de_la_dotation': forms.NumberInput(attrs={'class': 'form-control'}),
            'partenaire_de_dotation': forms.Select(attrs={'class': 'form-control','id':'partenaire_de_dotation'}),
            'date_dotation': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'},format='%Y-%m-%d'),
            'adresse_partenaire_dotation': forms.TextInput(attrs={'class': 'form-control'}),
            'quantité_fabriquée': forms.NumberInput(attrs={'class': 'form-control'}),
            'firme_de_fabrication': forms.Select(attrs={'class': 'form-control','id':'firme_de_fabrication'}),
            'pays_de_fabrication': forms.Select(attrs={'class': 'form-control','id':'paysImport-select'}),
            'date_de_fabrication': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'},format='%Y-%m-%d'),
            'quantité_importée': forms.NumberInput(attrs={'class': 'form-control'}),
            'structure_importatrice': forms.Select(attrs={'class': 'form-control','id':'structure_importatrice'}),
            'addresse_importateur': forms.TextInput(attrs={'class': 'form-control'}),
            'date_importation': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'},format='%Y-%m-%d'),
            'pays_importation': forms.Select(attrs={'class': 'form-control','id':'paysImport-select'}),
            'quantité_exportée': forms.NumberInput(attrs={'class': 'form-control'}),
            'structure_exportatrice': forms.Select(attrs={'class': 'form-control','id':'structure_exportatrice'}),
            'addresse_exportateur': forms.TextInput(attrs={'class': 'form-control'}),
            'date_exportation': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'},format='%Y-%m-%d'),
            'pays_exportation': forms.Select(attrs={'class': 'form-control','id':'paysExport-select'}),
            'valeur_financiere': forms.NumberInput(attrs={'class': 'form-control'}),
            'unité_de_la_quantité': forms.TextInput(attrs={'class': 'form-control'}),
        }

 
class PartenaireForm(forms.ModelForm):
    class Meta:
        model = Partenaire
        fields = '__all__'
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            # Ajoutez d'autres champs et widgets si nécessaire
        }
class StructureForm(forms.ModelForm):
    class Meta:
        model = Structure
        fields = '__all__'
        widgets = {
            'structure': forms.TextInput(attrs={'class': 'form-control'}),
            # Ajoutez d'autres champs et widgets si nécessaire
        }