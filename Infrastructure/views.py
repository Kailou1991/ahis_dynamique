from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from .models import Infrastructure,Departement,Commune
from .forms import InfrastructureForm
from django.http import JsonResponse
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from django.contrib.auth.decorators import user_passes_test
from data_initialization.decorators import group_required
import matplotlib.pyplot as plt
import io
import base64
from django.db.models import Sum
import folium
from matplotlib import cm, colors as mcolors
import openpyxl
from openpyxl.styles import Font
from django.http import HttpResponse
from datetime import datetime
from django.db.models import Count




# Create View

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def create_insfrastructure(request):

    if request.method == 'POST':
        form = InfrastructureForm(request.POST, user=request.user)
        if form.is_valid():
            infrastructure = form.save(commit=False)
            if infrastructure.date_ouverture:
                infrastructure.date_construction = infrastructure.date_ouverture
            infrastructure.save()
            return redirect(reverse('insfrastructure_list'))
    else:
        form = InfrastructureForm(user=request.user, session=request.session)
    return render(request, 'Infrastructure/insfrastructure_form.html', {'form': form})
# Read View (List)

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def list_insfrastructures(request):
    #create_fictitious_infrastructures(n=200)
    if request.user.groups.filter(name='Administrateur Système').exists() or request.user.groups.filter(name='Directeur de la Santé Animale').exists() :
        infrastructures = Infrastructure.objects.all()
        print('infrastructure:')
        print(infrastructures)
    elif request.user.groups.filter(name='Administrateur Régional').exists():
        region_id = request.session.get('region_id')
        if region_id is None:
            return HttpResponseForbidden("La région de l'utilisateur n'est pas définie.")
        infrastructures = Infrastructure.objects.filter(region_id=region_id)
    elif request.user.groups.filter(name='Administrateur Départemental').exists():
        departement_id = request.session.get('departement_id')
        if departement_id is None:
            return HttpResponseForbidden("Le département de l'utilisateur n'est pas défini.")
        infrastructures = Infrastructure.objects.filter(departement_id=departement_id)
    else:
        return HttpResponseForbidden("Vous n'avez pas la permission d'accéder à cette page.")
    
    return render(request, 'Infrastructure/insfrastructure_list.html', {'infrastructures': infrastructures})

# Update View
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def update_insfrastructure(request, pk):
    infrastructure = get_object_or_404(Infrastructure, pk=pk)
    if request.method == 'POST':
        form = InfrastructureForm(request.POST, instance=infrastructure, user=request.user, session=request.session)
        if form.is_valid():
            infrastructure = form.save(commit=False)
            if infrastructure.date_ouverture:
                infrastructure.date_construction = infrastructure.date_ouverture
            infrastructure.save()
            return redirect(reverse('insfrastructure_list'))
    else:
        form = InfrastructureForm(instance=infrastructure, user=request.user, session=request.session)
    return render(request, 'Infrastructure/insfrastructure_form.html', {'form': form})
# Delete View
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def delete_insfrastructure(request, pk):
    infrastructure = get_object_or_404(Infrastructure, pk=pk)
    if request.method == 'POST':
        infrastructure.delete()
        return redirect(reverse('insfrastructure_list'))
    return render(request, 'Infrastructure/insfrastructure_confirm_delete.html', {'infrastructure': infrastructure})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def detail_insfrastructure(request, pk):
    infrastructure = get_object_or_404(Infrastructure, pk=pk)
    return render(request, 'Infrastructure/insfrastructure_detail.html', {'infrastructure': infrastructure})

#filtrage dynamique
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def get_departements(request):
    region_id = request.session.get('region_id')
    departement_id = request.session.get('departement_id')
    if not region_id or (not region_id  and not departement_id ) :
        region_id = request.GET.get('region_id')
        departements = Departement.objects.filter(Region_id=region_id).values('id', 'Nom')
    elif region_id and not departement_id:
        departements = Departement.objects.filter(Region_id=region_id).values('id', 'Nom')
    elif region_id and departement_id:
        departements = Departement.objects.filter(Region_id=region_id,id=departement_id).values('id', 'Nom')
    return JsonResponse(list(departements), safe=False)
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def get_communes(request):
    departement_id = request.session.get('departement_id')
    if not departement_id:
      departement_id = request.GET.get('departement_id')
    communes = Commune.objects.filter(DepartementID_id=departement_id).values('id', 'Nom')
    return JsonResponse(list(communes), safe=False)


from django.db.models import Sum
def get_pie_chart_data():
    """
    Génère les données pour des camemberts, groupées par région, état et type de propriétaire.
    """
    regions = Infrastructure.objects.values('region__Nom').distinct()
    states = [choice[0] for choice in Infrastructure.ETAT_CHOICES]
    proprietors = [choice[0] for choice in Infrastructure.TYPE_PROPRIETAIRE]

    pie_chart_data = {
        region['region__Nom']: {state: {proprietor: 0 for proprietor in proprietors} for state in states}
        for region in regions
    }

    for region in regions:
        for state in states:
            for proprietor in proprietors:
                count = (
                    Infrastructure.objects
                    .filter(region__Nom=region['region__Nom'], etat=state, type_proprietaire=proprietor)
                    .aggregate(total=Sum('nbre_employer_actuelle'))['total']
                )
                pie_chart_data[region['region__Nom']][state][proprietor] = count or 0

    return pie_chart_data

def create_pie_chart(pie_chart_data, region):
    """
    Crée un camembert pour une région donnée, groupé par état et type de propriétaire.
    """
    fig, axes = plt.subplots(len(pie_chart_data[region]), 1, figsize=(10, 6 * len(pie_chart_data[region])))
    if len(pie_chart_data[region]) == 1:
        axes = [axes]

    for ax, (state, proprietors) in zip(axes, pie_chart_data[region].items()):
        labels = list(proprietors.keys())
        values = list(proprietors.values())
        ax.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
        ax.set_title(f"État: {state}")

    fig.suptitle(f"Camembert des infrastructures par état et type de propriétaire pour la région {region}")
    return convert_plot_to_base64(fig)

def get_stacked_histogram_data(region_id=None, departement_id=None):
    """
    Génère les données pour un histogramme empilé en fonction de la région, du département ou globalement, incluant le type de propriétaire.
    """
    if region_id and not departement_id:
        group_field = 'departement__Nom'
        filter_criteria = {'region': region_id}
    elif region_id and departement_id:
        group_field = 'commune__Nom'
        filter_criteria = {'departement': departement_id}
    else:
        group_field = 'region__Nom'
        filter_criteria = {}

    regions = Infrastructure.objects.filter(**filter_criteria).values(group_field).distinct()
    types_infrastructure = [choice[0] for choice in Infrastructure.TYPE_INFRASTRUCTURE_CHOICES]
    proprietors = [choice[0] for choice in Infrastructure.TYPE_PROPRIETAIRE]
    histogram_data = {
        region[group_field]: {type_inf: {proprietor: 0 for proprietor in proprietors} for type_inf in types_infrastructure}
        for region in regions
    }

    totals = (
        Infrastructure.objects.filter(**filter_criteria)
        .values(group_field, 'type_infrastructure', 'type_proprietaire')
        .annotate(total=Sum('nbre_employer_actuelle'))
    )

    for item in totals:
        group_name = item[group_field]
        type_inf = item['type_infrastructure']
        proprietor = item['type_proprietaire']
        histogram_data[group_name][type_inf][proprietor] = item['total']

    return histogram_data

def get_stacked_histogram_data(region_id=None, departement_id=None):
    """
    Génère les données pour un histogramme empilé en fonction de la région, du département ou globalement, incluant le type de propriétaire.
    """
    if region_id and not departement_id:
        group_field = 'departement__Nom'
        filter_criteria = {'region': region_id}
    elif region_id and departement_id:
        group_field = 'commune__Nom'
        filter_criteria = {'departement': departement_id}
    else:
        group_field = 'region__Nom'
        filter_criteria = {}

    regions = Infrastructure.objects.filter(**filter_criteria).values(group_field).distinct()
    types_infrastructure = [choice[0] for choice in Infrastructure.TYPE_INFRASTRUCTURE_CHOICES]
    proprietors = [choice[0] for choice in Infrastructure.TYPE_PROPRIETAIRE]
    histogram_data = {
        region[group_field]: {type_inf: {proprietor: 0 for proprietor in proprietors} for type_inf in types_infrastructure}
        for region in regions
    }

    totals = (
        Infrastructure.objects.filter(**filter_criteria)
        .values(group_field, 'type_infrastructure', 'type_proprietaire')
        .annotate(total=Sum('nbre_employer_actuelle'))
    )

    for item in totals:
        group_name = item[group_field]
        type_inf = item['type_infrastructure']
        proprietor = item['type_proprietaire']
        histogram_data[group_name][type_inf][proprietor] = item['total']

    return histogram_data







def convert_plot_to_base64(fig):
    """
    Convertit une figure matplotlib en chaîne encodée en base64.
    """
    with io.BytesIO() as buf:
        fig.savefig(buf, format='png')
        buf.seek(0)
        return base64.b64encode(buf.read()).decode('utf-8')



def export_infrastructures_to_excel(region_id=None, departement_id=None):
    """
    Exporte toutes les données du modèle Infrastructure sous forme de fichier Excel.
    """
    # Créer un classeur Excel
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Infrastructures"

    # Définir les en-têtes
    headers = [
        "ID", "Type de Propriétaire", "Type d'Infrastructure", "État", "Date de Construction", 
        "Capacité", "Unité de Capacité", "Latitude", "Longitude", "Date de Dernière Inspection", 
        "Responsable de l'Inspection", "Commentaires", "Date de Mise à Jour", "Nom de l'Infrastructure", 
        "Nom du Propriétaire", "Adresse du Propriétaire", "Grade du Propriétaire", 
        "Autorisation d'Ouverture", "Document d'Autorisation d'Ouverture", "Date d'Ouverture", 
        "Nombre d'Employés à la Création", "Nombre d'Employés Actuels", "Région", 
        "Département", "Commune", "Localité"
    ]

    # Écrire les en-têtes dans la première ligne
    for col_num, header in enumerate(headers, 1):
        cell = sheet.cell(row=1, column=col_num, value=header)
        cell.font = Font(bold=True)  # Mettre les en-têtes en gras

    # Récupérer les données du modèle
    if region_id and not departement_id:
        infrastructures = Infrastructure.objects.filter(region=region_id)
    elif not region_id and not departement_id:
        infrastructures = Infrastructure.objects.all()
    elif region_id and departement_id:
        infrastructures = Infrastructure.objects.filter(departement=departement_id)
    else:
        infrastructures = []

    # Fonction pour convertir les datetime en objets naïfs
    def make_naive(dt):
        if isinstance(dt, datetime) and dt.tzinfo:
            return dt.replace(tzinfo=None)
        return dt

    # Remplir les données
    for row_num, infra in enumerate(infrastructures, start=2):
        sheet.cell(row=row_num, column=1, value=infra.id)
        sheet.cell(row=row_num, column=2, value=infra.get_type_proprietaire_display())
        sheet.cell(row=row_num, column=3, value=infra.get_type_infrastructure_display())
        sheet.cell(row=row_num, column=4, value=infra.get_etat_display())
        sheet.cell(row=row_num, column=5, value=make_naive(infra.date_construction))
        sheet.cell(row=row_num, column=6, value=infra.capacite)
        sheet.cell(row=row_num, column=7, value=infra.get_unite_capacite_display() if infra.unite_capacite else None)
        sheet.cell(row=row_num, column=8, value=infra.latitude)
        sheet.cell(row=row_num, column=9, value=infra.longitude)
        sheet.cell(row=row_num, column=10, value=make_naive(infra.date_derniere_inspection))
        sheet.cell(row=row_num, column=11, value=infra.responsable_inspection)
        sheet.cell(row=row_num, column=12, value=infra.commentaires)
        sheet.cell(row=row_num, column=13, value=make_naive(infra.date_mise_a_jour))
        sheet.cell(row=row_num, column=14, value=infra.nom_infrastructure)
        sheet.cell(row=row_num, column=15, value=infra.nom_proprietaire)
        sheet.cell(row=row_num, column=16, value=infra.adrresse_proprietaire)
        sheet.cell(row=row_num, column=17, value=infra.grade_proprietaire)
        sheet.cell(row=row_num, column=18, value=infra.autorisation_ouverture)
        sheet.cell(row=row_num, column=19, value=infra.Document_autorisation_ouverture.name if infra.Document_autorisation_ouverture else None)
        sheet.cell(row=row_num, column=20, value=make_naive(infra.date_ouverture))
        sheet.cell(row=row_num, column=21, value=infra.nbre_employer_creation)
        sheet.cell(row=row_num, column=22, value=infra.nbre_employer_actuelle)
        sheet.cell(row=row_num, column=23, value=str(infra.region))
        sheet.cell(row=row_num, column=24, value=str(infra.departement))
        sheet.cell(row=row_num, column=25, value=str(infra.commune))
        sheet.cell(row=row_num, column=26, value=infra.localite)

    # Créer une réponse HTTP avec le fichier Excel
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = 'attachment; filename="infrastructures.xlsx"'

    # Sauvegarder le classeur dans la réponse
    workbook.save(response)

    return response
from django.db.models import Q, Count
from django.shortcuts import render
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from .models import Infrastructure, Region
import matplotlib.pyplot as plt
import io
import base64
import folium
from matplotlib import cm, colors as mcolors

def get_filtre_session(region_session=None, departement_session=None):
    """
    Génère un filtre dynamique basé sur les sessions `region_id` et `departement_id`.
    """
    filtres = Q()  # Initialiser un filtre vide
    if region_session and not departement_session:
        filtres &= Q(region=region_session)  # Filtrer par région uniquement
    elif not region_session and departement_session:
        filtres &= Q(departement=departement_session)  # Filtrer par département uniquement
    elif region_session and departement_session:
        filtres &= Q(region=region_session, departement=departement_session)  # Filtrer par région et département
    return filtres


def get_infrastructure_summary(departement_id=None, region_id=None):
    """
    Récupère un résumé des infrastructures groupé par région, type et état.
    """
    filtres = get_filtre_session(region_session=region_id, departement_session=departement_id)

    if departement_id:
        return Infrastructure.objects.filter(filtres).values('commune__Nom', 'type_infrastructure', 'etat').annotate(total=Count('id'))
    elif region_id:
        return Infrastructure.objects.filter(filtres).values('departement__Nom', 'type_infrastructure', 'etat').annotate(total=Count('id'))
    else:
        return Infrastructure.objects.filter(filtres).values('region__Nom', 'type_infrastructure', 'etat').annotate(total=Count('id'))


def get_infrastructures_by_state(region_id=None, departement_id=None):
    """
    Récupère le nombre total d'infrastructures groupé par état.
    """
    filtres = get_filtre_session(region_session=region_id, departement_session=departement_id)
    return Infrastructure.objects.filter(filtres).values('etat').annotate(total=Count('id'))


def get_infrastructures_by_proprietaire(region_id=None, departement_id=None):
    """
    Récupère le nombre total d'infrastructures groupé par type de propriétaire.
    """
    filtres = get_filtre_session(region_session=region_id, departement_session=departement_id)
    return Infrastructure.objects.filter(filtres).values('type_proprietaire').annotate(total=Count('id'))


def create_pie_chart_by_proprietaire(region_id=None, departement_id=None):
    """
    Crée un camembert pour les infrastructures groupées par type de propriétaire.
    """
    data = get_infrastructures_by_proprietaire(region_id=region_id, departement_id=departement_id)

    labels = [item['type_proprietaire'] for item in data]
    sizes = [item['total'] for item in data]

    def autopct_format(pct, allvalues):
        absolute = int(round(pct / 100. * sum(allvalues)))
        return f"{pct:.1f}% ({absolute})"

    fig, ax = plt.subplots()
    ax.pie(sizes, labels=labels, autopct=lambda pct: autopct_format(pct, sizes), startangle=90)
    ax.set_title("Répartition des infrastructures par type de propriétaire")

    # Convertir la figure en base64
    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    buf.seek(0)
    image_base64 = base64.b64encode(buf.read()).decode('utf-8')
    buf.close()

    return image_base64


@login_required
@staff_member_required
def exporter_donnees_excel_infra(request):
    region_id = request.session.get('region_id')
    departement_id = request.session.get('departement_id')
    if request.method == 'POST':
        response = export_infrastructures_to_excel(region_id=region_id, departement_id=departement_id)
        return response
    else:
        return HttpResponse("Méthode non autorisée", status=405)




from folium.plugins import MarkerCluster
import seaborn as sns
from collections import defaultdict
def generate_graph_image(labels, counts, title, graph_type='bar'):
    """Génère un graphique et le convertit en image base64 pour affichage dans le template."""
    if not labels or not counts:  # Éviter les erreurs si liste vide
        return ""

    plt.figure(figsize=(12, 6))

    if graph_type == 'bar':
        ax = sns.barplot(x=labels, y=counts, palette="viridis")
        ax.bar_label(ax.containers[0], fmt='%d', label_type='edge', fontsize=10, fontweight='bold')
        ax.set_yticks([])  # Suppression de l'axe Y

    elif graph_type == 'line':
        fig, ax = plt.subplots()
        labels = [int(float(year)) for year in labels]  # Convertir les années en entiers
        plt.plot(labels, counts, marker='o', color='green', linestyle='-', linewidth=2)

        # Affichage des valeurs sur chaque point
        for x, y in zip(labels, counts):
            ax.text(x, y, f"{int(y)}", ha='right', va='bottom', fontsize=10, fontweight='bold')

        # Suppression de l'axe Y
        ax.yaxis.set_visible(False)
        ax.set_yticks([])  # Suppression de l'axe Y

        # Formater les étiquettes de l'axe X en entiers
        ax.set_xticks(labels)
        ax.set_xticklabels([str(int(label)) for label in labels])

    plt.title(title)
    plt.xlabel('Catégorie')
    plt.xticks(rotation=45)
    plt.grid(axis='x', linestyle='--', alpha=0.7)  # Ajout d'une grille pour améliorer la lisibilité
    plt.tight_layout()

    # Conversion en image base64
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png')
    buffer.seek(0)
    image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    plt.close()

    return image_base64

def generate_recap_table(infrastructures):
    # Récupérer les types d'infrastructure distincts
    types_infrastructure = Infrastructure.objects.values_list('type_infrastructure', flat=True).distinct()

    # Initialiser le dictionnaire de récapitulatif
    recap_infrastructures = {}

    for type_inf in types_infrastructure:
        count = infrastructures.filter(type_infrastructure=type_inf).count()
        total_capacity = infrastructures.filter(type_infrastructure=type_inf).aggregate(total_capacity=Sum('capacite'))['total_capacity']
        unit = infrastructures.filter(type_infrastructure=type_inf).values_list('unite_capacite', flat=True).first()
        recap_infrastructures[type_inf] = {'count': count, 'total_capacity': total_capacity, 'unit': unit}

    return recap_infrastructures


def dashboard_view(request):
    """ Vue principale du tableau de bord des infrastructures vétérinaires. """
    region_id = request.session.get('region_id')
    departement_id = request.session.get('departement_id')
    region_nom=None

    selected_year = request.POST.get('annee') if request.method == 'POST' else None
    selected_etat = request.POST.get('etat') if request.method == 'POST' else None
    selected_region = request.POST.get('region') if request.method == 'POST' else None
    selected_type = request.POST.get('type_infrastructure') if request.method == 'POST' else None

    annees = Infrastructure.objects.values('date_derniere_inspection__year').distinct()
    regions = Region.objects.filter(id=region_id) if region_id else Region.objects.all()

    infrastructures = Infrastructure.objects.all()
    
    if selected_year:
        infrastructures = infrastructures.filter(date_derniere_inspection__year=selected_year)
    if selected_etat:
        infrastructures = infrastructures.filter(etat=selected_etat)
    if selected_region:
        infrastructures = infrastructures.filter(region=selected_region)
        region_nom = Region.objects.filter(id=selected_region).values('Nom').first()
    if selected_type:
        infrastructures = infrastructures.filter(type_infrastructure=selected_type)

    #####filtre pour les sessions
    if region_id:
        infrastructures = infrastructures.filter(region=region_id)
    if departement_id:
        infrastructures = infrastructures.filter(departement=departement_id)

    
    infrastructures_par_type = {}
    for infra in infrastructures:
        infrastructures_par_type.setdefault(infra.type_infrastructure, []).append(infra)

    map_center = [15.0, -3.0]
    m = folium.Map(location=map_center, zoom_start=5)
    marker_cluster = MarkerCluster().add_to(m)

    unique_types = list(infrastructures_par_type.keys())
    colormap = cm.get_cmap('tab20', len(unique_types))
    type_colors = {type_inf: mcolors.to_hex(colormap(i)) for i, type_inf in enumerate(unique_types)}

    legend_html = '<div style="position: fixed; bottom: 50px; left: 50px; width: 300px; height: auto; background-color: white; z-index:9999; font-size:14px; border:2px solid grey; padding: 10px;"><b>Légende des Infrastructures</b><br>'
    for type_inf, infra_list in infrastructures_par_type.items():
        legend_html += f'<i style="background:{type_colors[type_inf]};width:20px;height:20px;display:inline-block;"></i> {type_inf} ({len(infra_list)})<br>'
    legend_html += '</div>'
    m.get_root().html.add_child(folium.Element(legend_html))

    for type_inf, infra_list in infrastructures_par_type.items():
        for infra in infra_list:
            if infra.latitude is not None and infra.longitude is not None:
                folium.Circle(
                    location=[infra.latitude, infra.longitude],
                    radius=5000 + infra.nbre_employer_actuelle * 1000,
                    color=type_colors[type_inf],
                    fill=True,
                    fill_color=type_colors[type_inf],
                    popup=f"Type: {type_inf}<br>Localité: {infra.localite} ({infra.commune}, {infra.region})<br>Employés: {infra.nbre_employer_actuelle}<br>État: {infra.etat}"
                ).add_to(marker_cluster)

    map_html = m._repr_html_()

    repartition_par_type = infrastructures.values('type_infrastructure').annotate(count=Count('id')).order_by('-count')
    repartition_labels = [item['type_infrastructure'] for item in repartition_par_type]
    repartition_counts = [item['count'] for item in repartition_par_type]

    tendance_fonctionnel = infrastructures.filter(etat='FONCTIONNEL').values('date_derniere_inspection__year').annotate(count=Count('id')).order_by('date_derniere_inspection__year')
    tendance_labels = [item['date_derniere_inspection__year'] for item in tendance_fonctionnel]
    tendance_counts = [item['count'] for item in tendance_fonctionnel]
    
    # ✅ Création du tableau croisé dynamique (Répartition des infrastructures par type et état)
    pivot_data = infrastructures.values('type_infrastructure', 'etat').annotate(count=Count('id'))

    # ✅ Organisation des données sous forme de dictionnaire
    etats = ["MAUVAIS", "CONSTRUCTION", "NON_FONCTIONNEL", "FONCTIONNEL", "REHABILITATION"]
    tableau_infrastructures = defaultdict(lambda: {etat: 0 for etat in etats})

    for row in pivot_data:
        type_infra = row['type_infrastructure']
        etat = row['etat']
        count = row['count']
        tableau_infrastructures[type_infra][etat] = count

    # Récupérer les types d'infrastructure distincts
    types_infrastructure = infrastructures.values_list('type_infrastructure', flat=True).distinct()
    recap_infrastructures = generate_recap_table(infrastructures)

    context = {
        'map_html': map_html,
        'regions': regions,
        'selected_year': selected_year,
        'selected_etat': selected_etat,
        'selected_region': selected_region,
        'region_id':region_id,
        'departement_id':departement_id,
        'region_nom':region_nom,
        'selected_type': selected_type,
        'annees': annees,
        'repartition_image': generate_graph_image(repartition_labels, repartition_counts, 'Répartition des infrastructures par type', 'bar'),
        'tendance_image': generate_graph_image(tendance_labels, tendance_counts, 'Tendance des infrastructures fonctionnelles', 'line'),
        'tableau_infrastructures': dict(tableau_infrastructures),  # Conversion en dictionnaire normal
        'etats': etats,  # Liste des colonnes pour le tableau
        'types_infrastructure': types_infrastructure,
        'recap_infrastructures':recap_infrastructures
    }

    return render(request, 'Infrastructure/dashbord.html', context)



###################################Fake data#################################################
import random
from datetime import timedelta
from Region.models import Region
from Departement.models import Departement
from Commune.models import Commune
# Fonction pour générer des infrastructures fictives
def create_fictitious_infrastructures(n=100):
    #infrastructure_types = [choice[0] for choice in Infrastructure.TYPE_INFRASTRUCTURE_CHOICES]
    etat_choices = [choice[0] for choice in Infrastructure.ETAT_CHOICES]
    regions = Region.objects.all()
    
    for _ in range(n):
        region = random.choice(regions)
        departements = Departement.objects.filter(Region=region)
        if not departements:
            continue
        departement = random.choice(departements)
        communes = Commune.objects.filter(DepartementID=departement)
        if not communes:
            continue
        commune = random.choice(communes)

        latitude = random.uniform(11.0, 23.5)
        longitude = random.uniform(0.0, 15.5)

        Infrastructure.objects.create(
            type_proprietaire=random.choice(['PUBLIQUE', 'PRIVEE']),
            type_infrastructure=random.choice([ 'PHARMACIE', 'CLINIQUE',  'CABINET', 
                'HOPITAL','LABORATOIRE',
                'REFUGE',
                'DEPOT',
                'CENTRE_REHABILITATION',
                'SOCIETE', 
                'ELEVAGE', 
                'FOURNISSEUR', 
                'INSTITUT_FORMATION', 
                'ASSOCIATION',
                'MEDIATHEQUE'
            ] ),
            etat=random.choice(etat_choices),
            capacite=random.randint(10, 500),
            unite_capacite=random.choice([choice[0] for choice in Infrastructure.UNITE_CAPACITE_CHOICES]),
            latitude=latitude,
            longitude=longitude,
            region=region,
            departement=departement,
            commune=commune,
            localite=f"Localité {random.randint(1, 100)}",
            nom_infrastructure=f"Infrastructure {random.randint(1, 500)}",
            nom_proprietaire=f"Propriétaire {random.randint(1, 500)}",
            autorisation_ouverture=random.choice([True, False]),
            nbre_employer_creation=random.randint(1, 50),
            nbre_employer_actuelle=random.randint(1, 100)
        )
        print(f"Infrastructure ajoutée: {commune}, {departement}, {region}")