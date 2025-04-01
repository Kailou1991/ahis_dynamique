from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from .models import Produit
from .form import ProduitForm,EnregistrementForm
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from django.db.models import Sum, F
from io import BytesIO
import base64
from django.contrib.auth.decorators import login_required
from data_initialization.decorators import group_required
from datetime import datetime
from django.http import JsonResponse
from .models import Produit,Enregistrement
from django.shortcuts import render, redirect
from django.http import JsonResponse
from .form import PartenaireForm, StructureForm 
import matplotlib.pyplot as plt
import pandas as pd
import io
import base64
from django.shortcuts import render
from django.db.models import Sum, Count
from .models import Produit, Enregistrement, Partenaire, Structure
from django.db.models import Sum, Count
from django.db.models.functions import ExtractYear
from django.db.models import Q
import numpy as np
from scipy.interpolate import make_interp_spline
from django.core.files.storage import FileSystemStorage
import openpyxl
from django.http import HttpResponse
import io
import urllib, base64
import folium



@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments')
def produit_list(request):
    produits = Enregistrement.objects.all()
  
    return render(request, 'produit/list.html', {'produits': produits})

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments')
def produit_detail(request, pk):
    produit = get_object_or_404(Enregistrement, pk=pk)

    return render(request, 'produit/detail.html', {'produit': produit})


@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments')
def enregistrement_create(request):
    produits = Produit.objects.all()
    if request.method == "POST":
        form = EnregistrementForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Enregistrement créé avec succès.")
            return redirect('produit_list')
        else:
            messages.error(request, "Erreur lors de la création de l'enregistrement. Veuillez vérifier les champs.")
    else:
        form = EnregistrementForm()
        formModalProd=ProduitForm()
        structureForm=StructureForm()
        partenaireForm=PartenaireForm()
    return render(request, 'produit/form.html', {'form': form,'formModalProd':formModalProd, 'produits': produits,'structureForm':structureForm,'partenaireForm':partenaireForm})




@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments')
def produit_update(request, pk):
    enregistrement = get_object_or_404(Enregistrement, pk=pk)
    
    # Récupérer l'ID du produit lié à l'enregistrement
    produit_id = Enregistrement.objects.filter(id=pk).values_list('produit', flat=True).first()
    
    # Vérifier si le produit existe
    produits = Produit.objects.filter(id=produit_id) if produit_id else Produit.objects.none()

    if request.method == "POST":
        form = EnregistrementForm(request.POST, instance=enregistrement)
        if form.is_valid():
            form.save()
            messages.success(request, "Enregistrement mis à jour avec succès.")
            return redirect('produit_list')  # Suppression du `pk` si non nécessaire
    else:
        form = EnregistrementForm(instance=enregistrement)
        formModalProd=ProduitForm()
        structureForm=StructureForm()
        partenaireForm=PartenaireForm()
    return render(request, 'produit/form.html', {'form': form,'formModalProd':formModalProd, 'produits': produits,'structureForm':structureForm,'partenaireForm':partenaireForm})


@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments')
def produit_delete(request, pk):
    produit = get_object_or_404(Enregistrement, pk=pk)
    if request.method == "POST":
        produit.delete()
        messages.success(request, "Enregistrement supprimé avec succès.")
        return redirect('produit_list')
    return render(request, 'produit/confirm_delete.html', {'produit': produit})

################Vues pour la gestions des produits#####################


@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments')
def produitVet_list(request):
    produits = Produit.objects.all()
  
    return render(request, 'produit/produit_list.html', {'produits': produits})

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def produitVet_detail(request, pk):
    produit = get_object_or_404(Produit, pk=pk)

    return render(request, 'produit/produit_detail.html', {'produit': produit})

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def produitVet_create(request):
    
    if request.method == "POST":
        form = ProduitForm(request.POST)
        if form.is_valid():
            sauvegarde = form.save(commit=False)
            sauvegarde.user = request.user
            sauvegarde.save()
        
            messages.success(request, "Enregistrement créé avec succès.")
            return redirect('produitVet_list')
        else:
            messages.error(request, "Erreur lors de la création de l'enregistrement. Veuillez vérifier les champs.")     
    return render(request, 'produit/produit_form.html',{'form':ProduitForm()})

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def produitVet_update(request, pk):
    enregistrement = get_object_or_404(Produit, pk=pk)
    if request.method == "POST":
        form = ProduitForm(request.POST, instance=enregistrement)
        if form.is_valid():
            sauvegarde = form.save(commit=False)
            sauvegarde.user = request.user
            sauvegarde.save()
            messages.success(request, "Enregistrement mis à jour avec succès.")
            return redirect('produitVet_list')  # Suppression du `pk` si non nécessaire
    else:
        form = ProduitForm(instance=enregistrement)
        
    return render(request, 'produit/produit_form.html', {'form': form})

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def produitVet_delete(request, pk):
    produit = get_object_or_404(Produit, pk=pk)
    if request.method == "POST":
        produit.delete()
        messages.success(request, "Enregistrement supprimé avec succès.")
        return redirect('produitVet_list')
    return render(request, 'produit/produit_confirm_delete.html', {'produit': produit})




@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def export_produitsVet_excel(request):
    # Créer un classeur Excel
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = 'Produits'

    # Écrire les en-têtes de colonne
    headers = ['Nom du Produit', 'Classe Thérapeutique', 'Familles Antibiotiques', 'Forme Pharmaceutique', 'Substances Actives', 'Numéro Autorisation AMM', 'Date de Délivrance AMM', 'Numéro Décision AMM', 'Status AMM']
    sheet.append(headers)

    # Récupérer les produits et écrire les lignes dans le fichier Excel
    produits = Produit.objects.all()
    for produit in produits:
        sheet.append([
            produit.nom_du_produit,
            produit.classe_therapeutique,
            produit.familles_antibiotiques,
            produit.forme_pharmaceutique,
            produit.substances_actives,
            produit.numero_autorisation_AMM,
            produit.date_delivrance_AMM.strftime('%d/%m/%Y') if produit.date_delivrance_AMM else '',
            produit.numero_decision_AMM,
            produit.status_AMM
        ])

    # Créer la réponse HTTP avec le type de contenu Excel
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="produits.xlsx"'
    workbook.save(response)
    return response

##################Fonctions particulieres##############
@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def get_produit_details(request, produit_id):
    produit = get_object_or_404(Produit, id=produit_id)
    data = {
        'nom_du_produit': produit.nom_du_produit,
        'classe_therapeutique': produit.classe_therapeutique,
        'familles_antibiotiques': produit.familles_antibiotiques,
        'forme_pharmaceutique': produit.forme_pharmaceutique,
        'substances_actives': produit.substances_actives,
        'numero_autorisation_AMM': produit.numero_autorisation_AMM,
        'date_delivrance_AMM': produit.date_delivrance_AMM,
        'numero_decision_AMM': produit.numero_decision_AMM,
        'status_AMM': produit.status_AMM,
    }
    return JsonResponse(data)
@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def add_produit(request):
    if request.method == 'POST':
        form = ProduitForm(request.POST)
        if form.is_valid():
            produit = form.save()
            return JsonResponse({
                'id': produit.id,
                'nom_du_produit': produit.nom_du_produit,
                'classe_therapeutique': produit.classe_therapeutique,
                'familles_antibiotiques': produit.familles_antibiotiques,
                'forme_pharmaceutique': produit.forme_pharmaceutique,
                'substances_actives': produit.substances_actives,
                'numero_autorisation_AMM': produit.numero_autorisation_AMM,
                'date_delivrance_AMM': produit.date_delivrance_AMM,
                'numero_decision_AMM': produit.numero_decision_AMM,
                'status_AMM': produit.status_AMM,
            })
        else:
            return JsonResponse({'errors': form.errors}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def add_partenaire(request):
    if request.method == 'POST':
        form = PartenaireForm(request.POST)
        if form.is_valid():
            partenaire = form.save()
            return JsonResponse({
                'id': partenaire.id,
                'nom': partenaire.nom,
            })
        else:
            return JsonResponse({'errors': form.errors}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=400)


@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def add_firme(request):
    if request.method == 'POST':
        form = StructureForm(request.POST)
        if form.is_valid():
            firme = form.save()
            return JsonResponse({
                'id': firme.id,
                'structure': firme.structure,
            })
        else:
            return JsonResponse({'errors': form.errors}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def add_structure_import(request):
    if request.method == 'POST':
        form = StructureForm(request.POST)
        if form.is_valid():
            structure_import = form.save()
            return JsonResponse({
                'id': structure_import.id,
                'structure': structure_import.structure,
            })
        else:
            return JsonResponse({'errors': form.errors}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=400)

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def add_structure_export(request):
    if request.method == 'POST':
        form = StructureForm(request.POST)
        if form.is_valid():
            structure_export = form.save()
            return JsonResponse({
                'id': structure_export.id,
                'structure': structure_export.structure,
            })
        else:
            return JsonResponse({'errors': form.errors}, status=400)
    return JsonResponse({'error': 'Invalid request'}, status=400)



#######################################Fonctions dashborad################
def generate_graph_image(fig):
    buffer = io.BytesIO()
    fig.savefig(buffer, format='png')
    buffer.seek(0)
    image_png = buffer.getvalue()
    buffer.close()
    return base64.b64encode(image_png).decode('utf-8')

def create_trend_line(labels, values, title, xlabel, ylabel, color):
    x = np.arange(len(labels))
    y = np.array(values)

    if len(labels) > 3:
        spline = make_interp_spline(x, y, k=3, bc_type='clamped')
        x_smooth = np.linspace(x.min(), x.max(), 500)
        y_smooth = spline(x_smooth)
    else:
        x_smooth, y_smooth = x, y

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(x_smooth, y_smooth, color=color, label="Tendance")
    ax.scatter(x, y, color=color, zorder=5)
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    ax.legend()
    plt.xticks(x, labels, rotation=10, ha="right")
    ax.yaxis.set_visible(False)  # Supprimer l'axe Y
    
    # Ajouter les étiquettes de données
    for i, txt in enumerate(values):
        ax.annotate(f'{txt}', (x[i], y[i]), textcoords="offset points", xytext=(1,-12), ha='center')
    
    plt.tight_layout()
    return generate_graph_image(fig)

# Fonction pour convertir un graphique en image base64
@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def dashboard_produit(request):
    # 📌 **1. Extraction des années disponibles**
    annees_dotation = Enregistrement.objects.annotate(annee=ExtractYear('date_dotation')).values_list('annee', flat=True).distinct()
    annees_importation = Enregistrement.objects.annotate(annee=ExtractYear('date_importation')).values_list('annee', flat=True).distinct()
    annees_exportation = Enregistrement.objects.annotate(annee=ExtractYear('date_exportation')).values_list('annee', flat=True).distinct()
    annees_fabrication = Enregistrement.objects.annotate(annee=ExtractYear('date_de_fabrication')).values_list('annee', flat=True).distinct()
    
    # Filtrer les valeurs None
    annees_dotation = [annee for annee in annees_dotation if annee is not None]
    annees_importation = [annee for annee in annees_importation if annee is not None]
    annees_exportation = [annee for annee in annees_exportation if annee is not None]
    annees_fabrication = [annee for annee in annees_fabrication if annee is not None]

    # Fusionner toutes les années et les trier
    annees = sorted(set(annees_dotation) | set(annees_importation) | set(annees_exportation) | set(annees_fabrication))

    # 📌 **2. Appliquer les filtres si une année est sélectionnée**
    selected_year = request.POST.get('annee')
    selected_operation = request.POST.get('operation')
    filters = Q()

    if selected_year:
        filters |= Q(date_dotation__year=selected_year)
        filters |= Q(date_importation__year=selected_year)
        filters |= Q(date_exportation__year=selected_year)
        filters |= Q(date_de_fabrication__year=selected_year)
       

        
    if selected_operation:
        filters &= Q(type_enregistrement=selected_operation)

    # Générer les titres dynamiques
    year_title = f"-{selected_year}" if selected_year else ""
    operation_title = f"-{selected_operation}" if selected_operation else ""
    title_suffix = f"{year_title}{operation_title}"

    # 📌 **1. Tableaux**
    tableau_produits = pd.DataFrame(list(Produit.objects.all().values(
        'nom_du_produit', 'classe_therapeutique', 'familles_antibiotiques', 'forme_pharmaceutique', 'substances_actives'
    ))).to_html(classes="table table-striped", index=False, table_id="liste_Vaccination")

    tableau_importations = pd.DataFrame(list(Enregistrement.objects.filter(filters,pays_importation__gte=1).values(
        'produit__nom_du_produit', 'quantité_importée', 'valeur_financiere','structure_importatrice__structure', 'pays_importation__nom'
    ))).to_html(classes="table table-striped", index=False, table_id="liste_Vaccination")

    tableau_exportations = pd.DataFrame(list(Enregistrement.objects.filter(filters,pays_exportation__gte=1).values(
        'produit__nom_du_produit', 'quantité_exportée', 'valeur_financiere','structure_exportatrice__structure', 'pays_exportation__nom'
    ))).to_html(classes="table table-striped", index=False, table_id="liste_Vaccination")

    tableau_valeurs_financieres = pd.DataFrame(list(Enregistrement.objects.filter(filters).values(
        'produit__nom_du_produit').annotate(valeur_financiere=Sum('valeur_financiere'))
    )).to_html(classes="table table-striped", index=False, table_id="liste_Vaccination")

    tableau_firmes_fabrication = pd.DataFrame(list(
    Enregistrement.objects.filter(filters)
    .annotate(Quantité=Sum('quantité_fabriquée'))  # Placer annotate() avant values()
    .filter(Quantité__gt=0)  # Filtrer uniquement les totaux > 0
    .values('produit__nom_du_produit', 'firme_de_fabrication__structure', 'Quantité')
)).to_html(classes="table table-striped", index=False, table_id="liste_Vaccination")

    tableau_structures_importatrices = pd.DataFrame(list(
        Enregistrement.objects.filter(filters)
        .annotate(Quantité=Sum('quantité_importée'))  # Placer annotate() avant values()
        .filter(Quantité__gt=0)  # Filtrer uniquement les totaux > 0
        .values('structure_importatrice__structure', 'Quantité')
    )).to_html(classes="table table-striped", index=False, table_id="liste_Vaccination")

    tableau_structures_exportatrices = pd.DataFrame(list(
    Enregistrement.objects.filter(filters)
    .annotate(Quantité=Sum('quantité_exportée'))  # Calcul de la somme
    .filter(Quantité__gt=0)  # Exclure les valeurs nulles ou 0
    .values('structure_exportatrice__structure', 'Quantité')
)).to_html(classes="table table-striped", index=False, table_id="liste_Vaccination")
    # 📌 **2. Graphiques**
    def create_pie_chart(data, labels, title):
        fig, ax = plt.subplots()
        ax.pie(data, labels=labels, autopct='%1.1f%%', startangle=90)
        ax.set_title(title)
        return generate_graph_image(fig)

    def create_bar_chart(x, y, title, xlabel, ylabel, color):
    
        fig, ax = plt.subplots(figsize=(12, 6))
        bars = ax.bar(x, y, color=color)
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        plt.xticks(rotation=10)
        
        # Ajouter les étiquettes des données sur les barres
        for bar in bars:
            height = bar.get_height()
            ax.annotate(f'{height}',
                        xy=(bar.get_x() + bar.get_width() / 2, height),
                        xytext=(0, -10),  # 3 points de décalage vers le haut
                        textcoords="offset points",
                        ha='center', va='bottom')
        
        # Supprimer les étiquettes de l'axe Y
        ax.yaxis.set_visible(False)
        
        return generate_graph_image(fig)
    

    # 📊 **Graphique 1 : Produits par Classe Thérapeutique**
    data = Enregistrement.objects.filter(filters).values('produit__nom_du_produit', 'produit__classe_therapeutique').annotate(total=Count('id'))
    graph_produits = create_pie_chart([x['total'] for x in data], [f"{x['produit__nom_du_produit']} ({x['produit__classe_therapeutique']})" for x in data], f"Produits par Classe Thérapeutique{title_suffix}")

    # 📊 **Graphique 2 : Importations par Pays**
    data = Enregistrement.objects.filter(filters).values('produit__nom_du_produit', 'pays_importation__nom').annotate(total=Sum('quantité_importée'))
    data = [x for x in data if x['pays_importation__nom'] is not None and x['total'] is not None]
    graph_importations = create_bar_chart([f"{x['produit__nom_du_produit']} ({x['pays_importation__nom']})" for x in data], [x['total'] for x in data], f"Quantité Importée par Pays{title_suffix}", "Pays", "Quantité", "blue")

    # 📊 **Graphique 3 : Exportations par Pays**
    data = Enregistrement.objects.filter(filters).values('produit__nom_du_produit', 'pays_exportation__nom').annotate(total=Sum('quantité_exportée'))
    data = [x for x in data if x['pays_exportation__nom'] is not None and x['total'] is not None]
    graph_exportations = create_bar_chart([f"{x['produit__nom_du_produit']} ({x['pays_exportation__nom']})" for x in data], [x['total'] for x in data], f"Quantité Exportée par Pays{title_suffix}", "Pays", "Quantité", "green")

    # 📊 **Graphique 4 : Valeur Financière par Produit**
    data = Enregistrement.objects.filter(filters).values('produit__nom_du_produit').annotate(total=Sum('valeur_financiere'))
    data = [x for x in data if x['produit__nom_du_produit'] is not None and x['total'] is not None]
    graph_valeurs = create_bar_chart([x['produit__nom_du_produit'] for x in data], [x['total'] for x in data], f"Valeur Financière des Transactions{title_suffix}", "Produit", "Valeur (FCFA)", "orange")
     # 📊 **Graphique 5 : Quantité Fabriquée par Firme**
    data = Enregistrement.objects.filter(filters).values('produit__nom_du_produit', 'firme_de_fabrication__structure').annotate(total=Sum('quantité_fabriquée'))
    data = [x for x in data if x['firme_de_fabrication__structure'] is not None and x['total'] is not None]
    graph_firmes = create_bar_chart([f"{x['produit__nom_du_produit']} ({x['firme_de_fabrication__structure']})" for x in data], [x['total'] for x in data], f"Quantité Fabriquée par Firme{title_suffix}", "Firme", "Quantité", "purple")

    # 📊 **Graphique 6 : Quantité Importée par Structure**
    data = Enregistrement.objects.filter(filters).values('produit__nom_du_produit', 'structure_importatrice__structure').annotate(total=Sum('quantité_importée'))
    data = [x for x in data if x['structure_importatrice__structure'] is not None and x['total'] is not None]
    graph_import_struct = create_bar_chart([f"{x['produit__nom_du_produit']} ({x['structure_importatrice__structure']})" for x in data], [x['total'] for x in data], f"Quantité Importée par Structure{title_suffix}", "Structure", "Quantité", "red")

    # 📊 **Graphique 7 : Quantité Exportée par Structure**
    data = Enregistrement.objects.filter(filters).values('produit__nom_du_produit', 'structure_exportatrice__structure').annotate(total=Sum('quantité_exportée'))
    data = [x for x in data if x['structure_exportatrice__structure'] is not None and x['total'] is not None]
    graph_export_struct = create_bar_chart([f"{x['produit__nom_du_produit']} ({x['structure_exportatrice__structure']})" for x in data], [x['total'] for x in data], f"Quantité Exportée par Structure{title_suffix}", "Structure", "Quantité", "cyan")
     

    # 📊 **Graphique 8 : Top 10 Produits les Plus Importés par Valeur Financière**
    data_import = Enregistrement.objects.filter(filters).values('produit__nom_du_produit').annotate(
        total_import=Sum('valeur_financiere')).order_by('-total_import')[:10]
    produits_import = [x['produit__nom_du_produit'] for x in data_import if x['total_import']]
    valeurs_import = [x['total_import'] for x in data_import if x['total_import']]
    graph_top_import = create_trend_line(produits_import, valeurs_import,
                                         f"Top 10 Produits Importés par Valeur Financière{title_suffix}",
                                         "Produit", "Valeur (FCFA)", "blue")

    data_export = Enregistrement.objects.filter(filters).values('produit__nom_du_produit').annotate(
        total_export=Sum('valeur_financiere')).order_by('-total_export')[:10]
    produits_export = [x['produit__nom_du_produit'] for x in data_export if x['total_export']]
    valeurs_export = [x['total_export'] for x in data_export if x['total_export']]
    graph_top_export = create_trend_line(produits_export, valeurs_export,
                                         f"Top 10 Produits Exportés par Valeur Financière{title_suffix}",
                                         "Produit", "Valeur (FCFA)", "green")

    # 📌 **3. Passer les données au template**
    context = {
        'tableau_produits': tableau_produits,
        'tableau_importations': tableau_importations,
        'tableau_exportations': tableau_exportations,
        'tableau_valeurs_financieres': tableau_valeurs_financieres,
        'tableau_firmes_fabrication': tableau_firmes_fabrication,
        'tableau_structures_importatrices': tableau_structures_importatrices,
        'tableau_structures_exportatrices': tableau_structures_exportatrices,
        'graph_produits': graph_produits,
        'graph_importations': graph_importations,
        'graph_exportations': graph_exportations,
        'graph_valeurs': graph_valeurs,
        'graph_firmes': graph_firmes,
        'graph_import_struct': graph_import_struct,
        'graph_export_struct': graph_export_struct,
        'graph_top_import': graph_top_import,
        'graph_top_export': graph_top_export,
        'annees': annees,
    }
    
    return render(request, 'produit/dashbord.html', context)


##########################excel##################################

@login_required
@group_required('Administrateur Système','Gestionnaire des Médicaments','Directeur de la Santé Animale')
def export_enregistrements_excel(request):
    # Récupérer les années disponibles
    annees_dotation = Enregistrement.objects.annotate(annee=ExtractYear('date_dotation')).values_list('annee', flat=True).distinct()
    annees_importation = Enregistrement.objects.annotate(annee=ExtractYear('date_importation')).values_list('annee', flat=True).distinct()
    annees_exportation = Enregistrement.objects.annotate(annee=ExtractYear('date_exportation')).values_list('annee', flat=True).distinct()
    annees_fabrication = Enregistrement.objects.annotate(annee=ExtractYear('date_de_fabrication')).values_list('annee', flat=True).distinct()
    
    # Filtrer les valeurs None
    annees_dotation = [annee for annee in annees_dotation if annee is not None]
    annees_importation = [annee for annee in annees_importation if annee is not None]
    annees_exportation = [annee for annee in annees_exportation if annee is not None]
    annees_fabrication = [annee for annee in annees_fabrication if annee is not None]

    # Fusionner toutes les années et les trier
    annees = sorted(set(annees_dotation) | set(annees_importation) | set(annees_exportation) | set(annees_fabrication))

    # Appliquer les filtres si une année et/ou un type d'opération est sélectionné
    selected_year = request.POST.get('annee')
    selected_operation = request.POST.get('operation')
    export = request.POST.get('export')
    filters = Q()

    if selected_year:
        filters |= Q(date_dotation__year=selected_year)
        filters |= Q(date_importation__year=selected_year)
        filters |= Q(date_exportation__year=selected_year)
        filters |= Q(date_de_fabrication__year=selected_year)
        
    if selected_operation:
        filters &= Q(type_enregistrement=selected_operation)
    enregistrements = Enregistrement.objects.select_related("produit").filter(filters)
   
    if not export:
        return render(request, 'produit/export_data.html', {'annees': annees, 'selected_year': selected_year, 'selected_operation': selected_operation,'enregistrements':enregistrements})
    
    # Créer un classeur et une feuille Excel
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Enregistrements"

    # Ajouter les en-têtes de colonnes
    headers = [
        "ID", "Produit", "Classe Thérapeutique", "Familles Antibiotiques", "Forme Pharmaceutique",
        "Substances Actives", "Numéro AMM", "Numéro Décision AMM", "Date Délivrance AMM", "Status AMM",
        "Type", "Quantité", "Structure(importatrince/exportatrice/partenaire)","Fabricant",'Pays de fabrication', "Adresse", "Pays", "Date", "Valeur Financière", "Unité"
    ]
    sheet.append(headers)

    # Récupérer les données des enregistrements filtrés
    for enr in enregistrements:
        produit = enr.produit
        if enr.type_enregistrement == "DOTATION":
            quantite = enr.quantité_de_la_dotation
            firme_de_fabrication = enr.firme_de_fabrication
            structure = enr.partenaire_de_dotation
            adresse = enr.adresse_partenaire_dotation
            pays = "N/A"
            date = enr.date_dotation
        elif enr.type_enregistrement == "FABRICATION":
            quantite = enr.quantité_fabriquée
            firme_de_fabrication = enr.firme_de_fabrication
            adresse = "N/A"
            pays = "N/A"
            date = enr.date_de_fabrication
        elif enr.type_enregistrement == "IMPORTATION":
            quantite = enr.quantité_importée
            firme_de_fabrication = enr.firme_de_fabrication
            structure = enr.structure_importatrice
            adresse = enr.addresse_importateur
            pays = enr.pays_importation
            date = enr.date_importation
        elif enr.type_enregistrement == "EXPORTATION":
            quantite = enr.quantité_exportée
            firme_de_fabrication = enr.firme_de_fabrication
            structure = enr.structure_exportatrice
            adresse = enr.addresse_exportateur
            pays = enr.pays_exportation
            date = enr.date_exportation
        else:
            quantite = "N/A"
            structure = "N/A"
            firme_de_fabrication="N/A"
            adresse = "N/A"
            pays = "N/A"
            date = "N/A"

        sheet.append([
            enr.id,
            produit.nom_du_produit,
            produit.classe_therapeutique,
            produit.familles_antibiotiques,
            produit.forme_pharmaceutique,
            produit.substances_actives,
            produit.numero_autorisation_AMM,
            produit.numero_decision_AMM,
            produit.date_delivrance_AMM.strftime("%d-%m-%Y") if produit.date_delivrance_AMM else "N/A",
            produit.status_AMM,
            enr.type_enregistrement,
            quantite,
            structure.structure if enr.type_enregistrement!='DOTATION' else structure.nom,
            firme_de_fabrication.structure if firme_de_fabrication.structure else "N/A" ,
            enr.pays_de_fabrication.nom if enr.pays_de_fabrication else "N/A",
            adresse if adresse else "N/A",
            pays.nom if pays and hasattr(pays, 'nom') else "N/A",
            date.strftime("%d-%m-%Y") if date else "N/A",
            enr.valeur_financiere if enr.valeur_financiere else "N/A",
            enr.unité_de_la_quantité if enr.unité_de_la_quantité else "N/A",
        ])

    # Créer une réponse HTTP avec un fichier Excel
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename="enregistrements.xlsx"'
    
    workbook.save(response)
    return response
