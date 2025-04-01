from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.contrib import messages
from .models import DeplacementAnimaux
from .form import DeplacementAnimauxForm
from django.contrib.auth import authenticate, login as auth_login
from data_initialization.decorators import group_required
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import render
from django.db.models import Count, Sum, Avg
from .models import DeplacementAnimaux
from django.db.models.functions import TruncMonth
import matplotlib.pyplot as plt
import numpy as np
import base64
import io
import pandas as pd
from django.http import HttpResponse
from .models import DeplacementAnimaux




@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def deplacementanimaux_list(request):
    deplacements = DeplacementAnimaux.objects.all()
    return render(request, 'DeplacementAnimaux/deplacementanimaux_list.html', {'deplacements': deplacements})
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def deplacementanimaux_detail(request, pk):
    deplacement = get_object_or_404(DeplacementAnimaux, pk=pk)
    return render(request, 'DeplacementAnimaux/deplacementanimaux_detail.html', {'deplacement': deplacement})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def deplacementanimaux_create(request):
    if request.method == "POST":
        form = DeplacementAnimauxForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Déplacement créé avec succès.")
            return redirect('deplacementanimaux_list')
    else:
        form = DeplacementAnimauxForm()
    return render(request, 'DeplacementAnimaux/deplacementanimaux_form.html', {'form': form})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def deplacementanimaux_update(request, pk):
    deplacement = get_object_or_404(DeplacementAnimaux, pk=pk)
    if request.method == "POST":
        form = DeplacementAnimauxForm(request.POST, request.FILES, instance=deplacement)
        if form.is_valid():
            form.save()
            messages.success(request, "Déplacement mis à jour avec succès.")
            return redirect('deplacementanimaux_detail', pk=deplacement.pk)
    else:
        form = DeplacementAnimauxForm(instance=deplacement)
    return render(request, 'DeplacementAnimaux/deplacementanimaux_form.html', {'form': form})

@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def deplacementanimaux_delete(request, pk):
    deplacement = get_object_or_404(DeplacementAnimaux, pk=pk)
    if request.method == "POST":
        deplacement.delete()
        messages.success(request, "Déplacement supprimé avec succès.")
        return redirect('deplacementanimaux_list')
    return render(request, 'DeplacementAnimaux/deplacementanimaux_confirm_delete.html', {'deplacement': deplacement})






def generate_histogram_monthly_data(deplacement_data):
    """
    Génère un histogramme des déplacements par mois à partir des données de déplacement.
    
    deplacement_data : QuerySet de DeplacementAnimaux filtré.
    """
    # Agrégation par mois
    monthly_data = (
        deplacement_data.annotate(month=TruncMonth('date_deplacement'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )

    months = [entry['month'] for entry in monthly_data]
    counts = [entry['count'] for entry in monthly_data]

    # Création de l'histogramme
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.bar(months, counts, color='skyblue', alpha=0.7)
    ax.set_xlabel('Mois')
    ax.set_ylabel('Nombre de mouvement')
    ax.set_title('Déplacements par Mois')
    ax.grid(axis='y', linestyle='--', alpha=0.6)

    # Formatage des dates sur l'axe X
    ax.set_xticks(np.arange(len(months)))
    ax.set_xticklabels([month.strftime("%b %Y") for month in months], rotation=15, ha='right')

    # Conversion du graphique en base64
    return convert_plot_to_base64(fig)


def generate_transport_pie_chart(deplacement_data):
    """
    Génère un graphique circulaire pour la répartition des modes de transport.
    
    deplacement_data : QuerySet de DeplacementAnimaux filtré.
    """
    # Répartition des modes de transport
    transport_data = (
        deplacement_data.values('mode_de_transport')
        .annotate(count=Count('mode_de_transport'))
    )

    labels = [entry['mode_de_transport'] for entry in transport_data]
    sizes = [entry['count'] for entry in transport_data]

    # Création du graphique circulaire
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90, colors=plt.cm.Paired.colors)
    ax.set_title('Répartition des Modes de Transport')

    # Conversion du graphique en base64
    return convert_plot_to_base64(fig)


def convert_plot_to_base64(fig):
    # Convertit un graphique matplotlib en base64 pour l'affichage dans le template
    buf = io.BytesIO()
    fig.savefig(buf, format='png')
    buf.seek(0)
    chart_data = base64.b64encode(buf.read()).decode('utf-8')
    buf.close()
    return chart_data




from .models import DeplacementAnimaux, Espece
@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def tableau_de_bord(request):
    # Récupération des filtres (si fournis dans l'URL)
    espece = request.POST.get('espece', None)
    mode_de_transport = request.POST.get('mode_de_transport', None)
    date_start = request.POST.get('date_start', None)
    date_end = request.POST.get('date_end', None)

    # Filtrage de base
    deplacements = DeplacementAnimaux.objects.all()
    if request.method == 'POST':
        if espece:
            deplacements = deplacements.filter(espece__id=espece)
        if mode_de_transport:
            deplacements = deplacements.filter(mode_de_transport=mode_de_transport)
        if date_start and date_end:
            deplacements = deplacements.filter(date_deplacement__range=[date_start, date_end])

    # Récupération des choix pour le formulaire
    especes = Espece.objects.all()
    mode_de_transport_choices = DeplacementAnimaux.MODE_TRANSPORT_CHOICES

    # Statistiques générales
    total_deplacements = deplacements.count()
    total_animaux = deplacements.aggregate(Sum('nbre_animaux'))['nbre_animaux__sum'] or 0
    moyenne_animaux = deplacements.aggregate(Avg('nbre_animaux'))['nbre_animaux__avg'] or 0

    # Derniers déplacements
    derniers_deplacements = deplacements.order_by('-date_deplacement')[:10]

    # Graphiques
    histogram_chart = generate_histogram_monthly_data(deplacements)
    transport_chart = generate_transport_pie_chart(deplacements)

    context = {
        'especes': especes,
        'mode_de_transport_choices': mode_de_transport_choices,
        'total_deplacements': total_deplacements,
        'total_animaux': total_animaux,
        'moyenne_animaux': moyenne_animaux,
        'derniers_deplacements': derniers_deplacements,
        'histogram_chart': histogram_chart,
        'transport_chart': transport_chart,
    }

    return render(request, 'DeplacementAnimaux/tableau_de_bord.html', context)


@login_required
@group_required('Administrateur Système', 'Administrateur Régional','Administrateur Départemental','Directeur de la Santé Animale')
def export_deplacement_animaux_xls(request):
    # Récupérer les données du modèle
    deplacements = DeplacementAnimaux.objects.all()

    # Créer un DataFrame pandas
    data = []
    for deplacement in deplacements:
        data.append({
            'ID': deplacement.id,
            'Espèce': deplacement.espece.Espece,  # Assurez-vous que le modèle Espece a un champ 'nom'
            'Nombre d\'animaux': deplacement.nbre_animaux,
            'Numéro du certificat': deplacement.numero_certificat,
            'Autorité de délivrance': deplacement.autorite_delivrance_certificat,
            'Durée de validité(en mois)': deplacement.duree_validite_certificat,
            'Provenance': deplacement.provenance,
            'Destination': deplacement.destination,
            'Date de déplacement': deplacement.date_deplacement,
            'Mode de transport': deplacement.mode_de_transport,
            'Raison du déplacement': deplacement.raison_deplacement,
            'Établissement d\'origine': deplacement.origine_etablissement,
            'Établissement de destination': deplacement.destination_etablissement,
            'Durée du déplacement(en jours)': deplacement.duree_deplacement,
            'Nom du transporteur': deplacement.nom_transporteur,
            'Contact du transporteur': deplacement.contact_transporteur,
        })

    df = pd.DataFrame(data)

    # Créer une réponse HTTP avec le fichier Excel
    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = 'attachment; filename=deplacement_animaux.xlsx'

    # Utiliser pandas pour écrire le DataFrame dans le fichier Excel
    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Déplacements')

    return response