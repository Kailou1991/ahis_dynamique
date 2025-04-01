import pandas as pd
from django.shortcuts import render
from django.http import JsonResponse
from .models import resultatAnimal, ResultatVillage, ResultatCommune, ResultatRegion, ResultatNational
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
import base64


def upload_excel(request):
    if request.method == 'POST' and request.FILES.get('file'):
        excel_file = request.FILES['file']
        try:
            xls = pd.ExcelFile(excel_file)
            
            # Vérifier la présence des feuilles attendues
            expected_sheets = ['resultatAnimal', 'resultatVillage', 'resultatCommune', 'resultatRegion', 'resultatNational']
            for sheet in expected_sheets:
                if sheet not in xls.sheet_names:
                    return JsonResponse({'error': f'Feuille {sheet} manquante dans le fichier'}, status=400)

            # Fonction pour nettoyer les valeurs booléennes (Oui -> True, Non -> False)
            def clean_boolean(value):
                if isinstance(value, str):
                    value = value.strip().lower()
                    return value == 'oui'
                return value  

            # Lire et insérer les données dans chaque modèle
            for sheet in expected_sheets:
                df = xls.parse(sheet)
                
                if sheet == 'resultatAnimal':
                    for _, row in df.iterrows():
                        resultatAnimal.objects.create(
                            maladie=row['Maladie'],
                            region=row['region'],
                            commune=row['Commune'],
                            village=row['Village'],
                            numero_animal_preleve=row['Num_animal'],
                            espece_prelevee=row['Espece'],
                            race=row['Race'],
                            sexe=row['Sexe'],
                            classe_age=row['age'],
                            vaccine=clean_boolean(row['Vacciné']),
                            marque=clean_boolean(row['Marqué']),
                            resultat_labo=row['Resultat'],
                            densite_optique=row['DO'],
                            statut=row['Statut'],
                            type_enquete=row['type_sero'],  
                        )
                
                elif sheet == 'resultatVillage':
                    for _, row in df.iterrows():
                        ResultatVillage.objects.create(
                            type_sero=row['type_sero'],
                            positif=row['Positif'],
                            negatif=row['Négatif'],
                            douteux=row['Douteux'],
                            effectif_preleve_valable=row['Effectif prelevé Valable'],
                            prob=row['Prob']
                        )
                
                elif sheet == 'resultatCommune':
                    for _, row in df.iterrows():
                        ResultatCommune.objects.create(
                            type_sero=row['type_sero'],
                            somme_prob_village=row['SommeProbVillage'],
                            nb_total_village_com=row['NbTotalVillageCom'],
                            nb_village_echan_com=row['NbVillageEchanCom'],
                            prob_commune=row['ProbCommune']
                        )

                elif sheet == 'resultatRegion':
                    for _, row in df.iterrows():
                        ResultatRegion.objects.create(
                            type_sero=row['type_sero'],
                            nb_com_ech=row['NbComEch'],
                            nb_com_region=row['NbComRegion'],
                            somme_prob_commune_par_region=row['SommeProbCommuneParRegion'],
                            proportion_poids_region_pays=row['ProportionPoidsRegion/pays'],
                            ponderation_prevalence_relative=row['Ponderation(ou prevalence Relative)'],
                            variance_relative=row['variance Relative'],
                            prevalence_estimee=row['PrevalenceEstimée']
                        )

                elif sheet == 'resultatNational':
                    for _, row in df.iterrows():
                        ResultatNational.objects.create(
                            type_sero=row['type_sero'],
                            taux_prevalence_nationale=row['Taux de prevalence nationale'],
                            erreur_standard=row['ErreurStandard'],
                            intervalle_confiance_inferieur=row['Intervalle confiance inferieur'],
                            intervalle_confiance_superieur=row['Intervalle confiance Superieur']
                        )

            return JsonResponse({'message': 'Données importées avec succès'})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)

    return render(request, 'sero/uploadPPR.html')




import matplotlib.pyplot as plt
import seaborn as sns
from io import BytesIO
import base64
from django.shortcuts import render
from django.template.loader import render_to_string
from django.db.models import Count, Avg


from .models import Commune, Region  # Assurez-vous d'importer les bons modèles

# Fonction pour convertir une figure en base64
def fig_to_base64(fig):
    buf = BytesIO()
    fig.savefig(buf, format='png')
    buf.seek(0)
    return base64.b64encode(buf.getvalue()).decode('utf-8')

def analyse_epidemiologique(request):
    graphs = {}
    
    try:
        # Collecte des données nécessaires pour les graphiques
        region_counts = Prelevement.objects.values('region').annotate(nombre_prelevements=Count('id'))
        commune_counts = Prelevement.objects.values('commune').annotate(nombre_prelevements=Count('id'))
        positivity_by_region = Prelevement.objects.values('region').annotate(taux_positivite=Avg('positivite'))
        positivity_by_commune = Prelevement.objects.values('commune').annotate(taux_positivite=Avg('positivite'))
        
        # Graphique 1: Répartition des Prélèvements par Région
        fig1, ax1 = plt.subplots(figsize=(8, 5))
        sns.barplot(x='region', y='nombre_prelevements', data=region_counts, ax=ax1, palette="Blues_d")
        ax1.set_title("Répartition des Prélèvements par Région")
        ax1.set_xlabel("Région")
        ax1.set_ylabel("Nombre de Prélèvements")
        ax1.set_xticklabels(ax1.get_xticklabels(), rotation=45, ha='right')
        graphs["region_histogram"] = fig_to_base64(fig1)
        plt.close(fig1)

        # Graphique 2: Taux de Positivité par Région
        fig2, ax2 = plt.subplots(figsize=(8, 5))
        sns.barplot(x='region', y='taux_positivite', data=positivity_by_region, ax=ax2, palette="Reds_d")
        ax2.set_title("Taux de Positivité par Région")
        ax2.set_xlabel("Région")
        ax2.set_ylabel("Taux de Positivité")
        ax2.set_xticklabels(ax2.get_xticklabels(), rotation=45, ha='right')
        graphs["positivity_region_histogram"] = fig_to_base64(fig2)
        plt.close(fig2)

        # Graphique 3: Séroprévalence par Tranche d'Âge
        fig3, ax3 = plt.subplots(figsize=(8, 5))
        sns.histplot(data=Prelevement.objects.all(), x='age', kde=True, ax=ax3, color="green")
        ax3.set_title("Séroprévalence par Tranche d'Âge")
        ax3.set_xlabel("Âge")
        ax3.set_ylabel("Séroprévalence")
        graphs["age_sepro_histogram"] = fig_to_base64(fig3)
        plt.close(fig3)

        # Graphique 4: Impact de la Vaccination sur la Séroconversion
        fig4, ax4 = plt.subplots(figsize=(8, 5))
        sns.barplot(x='vaccination_status', y='sero_conversion_rate', data=Prelevement.objects.all(), ax=ax4, palette="viridis")
        ax4.set_title("Impact de la Vaccination sur la Séroconversion")
        ax4.set_xlabel("Statut de Vaccination")
        ax4.set_ylabel("Taux de Séroconversion")
        graphs["vaccination_sepro_histogram"] = fig_to_base64(fig4)
        plt.close(fig4)
        
        # Tables pour les autres données
        region_commune_table = render_to_string('tables/region_commune_table.html', {'commune_counts': commune_counts})
        positivite_region_commune_table = render_to_string('tables/positivite_region_commune_table.html', {'positivity_by_commune': positivity_by_commune})
        age_sepro_table = render_to_string('tables/age_sepro_table.html', {'age_sepro': Prelevement.objects.values('age', 'sero_prevalence')})
        national_table = render_to_string('tables/national_table.html', {'national_data': Prelevement.objects.all()})
        
        return render(request, 'sero/analyse_epidemiologique.html', {
            'graphs': graphs,
            'region_commune_table': region_commune_table,
            'positivite_region_commune_table': positivite_region_commune_table,
            'age_sepro_table': age_sepro_table,
            'national_table': national_table
        })
    except Exception as e:
        print(f"Erreur lors de l'analyse épidémiologique: {e}")
        return render(request, 'sero/analyse_epidemiologique.html', {
            'graphs': {},
            'message': 'Erreur lors de la génération des graphiques.'
        })
