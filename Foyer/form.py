from django import forms
from .models import Foyer, Laboratoire, TypeTestLabo, Region,Departement,Commune

class FoyerForm(forms.ModelForm):
    NATURE_PRELEVEMENT_CHOICES = [
        ('PRELEVEMENT_SANGUIN', 'Prélèvements sanguins'),
        ('PRELEVEMENT_CUTANE', 'Prélèvements cutanés'),
        ('PRELEVEMENT_URINAIRE', 'Prélèvements urinaires'),
        ('PRELEVEMENT_NASAL_PHARYNGE', 'Prélèvements nasaux et pharyngés'),
        ('PRELEVEMENT_LAIT', 'Prélèvements de lait'),
        ('PRELEVEMENT_TISSU', 'Prélèvements de tissus'),
        ('PRELEVEMENT_FECAUX', 'Prélèvements fécaux'),
        ('PRELEVEMENT_REIN', 'Reins'),
        ('PRELEVEMENT_FOIE', 'Foie'),
        ('PRELEVEMENT_COEUR', 'Cœur'),
        ('PRELEVEMENT_POUMON', 'Poumons'),
        ('PRELEVEMENT_PANCREAS', 'Pancréas'),
        ('PRELEVEMENT_INTESTIN', 'Intestins'),
        ('PRELEVEMENT_CORNEE', 'Cornées'),
        ('PRELEVEMENT_MOELLE_OSSEUSE', 'Moelle osseuse'),
        ('TETE', 'Tête'),
    ]
    
    MESURE_CONTROLE_CHOICES = [
        ('QUARANTAINE', 'Quarantaine'),
        ('VACCINATION', 'Vaccination'),
        ('TRAITEMENT_ANTIPARASITAIRE', 'Traitement antiparasitaire'),
        ('DESINFECTION', 'Désinfection'),
        ('ISOLEMENT', 'Isolement'),
        ('ABATTAGE_SANITAIRE', 'Abattage sanitaire'),
        ('SURVEILLANCE', 'Surveillance'),
        ('CONTROLE_MOUVEMENT', 'Contrôle des mouvements'),
        ('EDUCATION', 'Éducation et sensibilisation'),
        ('REGLEMENTATION', 'Réglementation'),
        ('TEST_DIAGNOSTIQUE', 'Test diagnostique'),
        ('TRAITEMENT_MEDICAL', 'Traitement médical'),
        ('CONTROLE_ENVIRONNEMENTAL', 'Contrôle environnemental'),
        ('GESTION_DECHETS', 'Gestion des déchets'),
        ('BIOSECURITE', 'Biosécurité'),
        ('AUCUNE', 'Aucune'),
    ]

    mesure_controle = forms.MultipleChoiceField(
        choices=MESURE_CONTROLE_CHOICES,
        widget=forms.SelectMultiple(attrs={'class': 'form-control', 'id': 'mesure_controle'})
    )
    
    nature_prelevement = forms.MultipleChoiceField(
        choices=NATURE_PRELEVEMENT_CHOICES,
        widget=forms.SelectMultiple(attrs={'class': 'form-control', 'id': 'nature_prelevement'}),
        required=False
    )
    
    nbre_sujets_vaccines = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_vaccines'}),
        required=False
    )
    
    nbre_sujets_en_quarantaine = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_en_quarantaine'}),
        required=False
    )
    
    nbre_sujets_traites = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_traites'}),
        required=False
    )
    
    nbre_sujets_abattus = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_abattus'}),
        required=False
    )
    
    nbre_humains_atteints = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_humains_atteints'}),
        required=False
    )
    
    nbre_echant_recu = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_echant_recu'}),
        required=False
    )
    
    nbre_echant_positif = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_echant_positif'}),
        required=False
    )
    
    nbre_echant_inexploitable = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_echant_inexploitable'}),
        required=False
    )
    
    laboratoire = forms.ModelChoiceField(
        queryset=Laboratoire.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'laboratoire'}),
        required=False
    )
    
    type_test_labo = forms.ModelChoiceField(
        queryset=TypeTestLabo.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control', 'id': 'type_test_labo'}),
        required=False
    )
    
    class Meta:
        model = Foyer
        fields = [
            'date_rapportage','espece', 'maladie', 'region', 'departement', 'commune', 'localite',
            'lieu_suspicion', 'nom_lieu_suspicion', 'longitude', 'latitude', 'effectif_troupeau',
            'nbre_sujets_malade', 'nbre_sujets_morts', 'nbre_sujets_traites', 'nbre_sujets_vaccines',
            'nbre_sujets_en_quarantaine', 'nbre_sujets_abattus', 'nbre_des_cas_de_morsure_humains', 'mesure_controle',
            'nbre_des_cas_de_morsure_animaux','prelevement_envoye', 'date_envoi_prelevement', 'nature_prelevement', 
            'vaccinations_recentes', 'maladie_vaccination', 'date_vaccination', 'resultat_laboratoire',
            'date_reception_prelevement', 'date_resultat', 'nbre_echant_recu', 'nbre_echant_inexploitable', 
            'nbre_echant_positif', 'laboratoire', 'type_test_labo','Commentaire_labo'
        ]
        widgets = {
            'date_rapportage': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'date_rapportage'},format='%Y-%m-%d'),
            'date_resultat': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'date_resultat'},format='%Y-%m-%d'),
            'date_vaccination': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'date_vaccination'},format='%Y-%m-%d'),
            'date_envoi_prelevement': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'date_envoi_prelevement'},format='%Y-%m-%d'),
            'date_reception_prelevement': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'id': 'date_reception_prelevement'},format='%Y-%m-%d'),
            'longitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any', 'id': 'longitude'}),
            'latitude': forms.NumberInput(attrs={'class': 'form-control', 'step': 'any', 'id': 'latitude'}),
            'region': forms.Select(attrs={'class': 'form-control', 'id': 'region'}),
            'departement': forms.Select(attrs={'class': 'form-control', 'id': 'departement'}),
            'commune': forms.Select(attrs={'class': 'form-control', 'id': 'commune'}),
            'maladie': forms.Select(attrs={'class': 'form-control', 'id': 'maladie'}),
           'espece': forms.Select(attrs={'class': 'form-control','id':'espece'}),
           'localite': forms.TextInput(attrs={'class': 'form-control', 'id': 'localite'}),
            'lieu_suspicion': forms.Select(attrs={'class': 'form-control', 'id': 'lieu_suspicion'}),
            'nom_lieu_suspicion': forms.TextInput(attrs={'class': 'form-control', 'id': 'nom_lieu_suspicion'}),
            'effectif_troupeau': forms.NumberInput(attrs={'class': 'form-control', 'id': 'effectif_troupeau'}),
            'nbre_sujets_malade': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_malade'}),
            'nbre_sujets_morts': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_morts'}),
            'nbre_sujets_traites': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_traites'}),
            'nbre_sujets_vaccines': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_vaccines'}),
            'nbre_sujets_en_quarantaine': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_en_quarantaine'}),
            'nbre_sujets_abattus': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_sujets_abattus'}),
            'nbre_des_cas_de_morsure_humains': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_des_cas_de_morsure_humains'}),
            'nbre_des_cas_de_morsure_animaux': forms.NumberInput(attrs={'class': 'form-control', 'id': 'nbre_des_cas_de_morsure_animaux'}),
            'prelevement_envoye': forms.Select(attrs={'class': 'form-control', 'id': 'prelevement_envoye'}),
            'vaccinations_recentes': forms.Select(attrs={'class': 'form-control', 'id': 'vaccinations_recentes'}),
            'maladie_vaccination': forms.Select(attrs={'class': 'form-control', 'id': 'maladie_vaccination'}),
            'resultat_laboratoire': forms.Select(attrs={'class': 'form-control', 'id': 'resultat_laboratoire'}),
            'Commentaire_labo': forms.TextInput(attrs={'class': 'form-control', 'id': 'Commentaire_labo'}),
           
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        session = kwargs.pop('session', None)
        super(FoyerForm, self).__init__(*args, **kwargs)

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





