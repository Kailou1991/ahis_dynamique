from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Campagne
from datetime import datetime
from django.db import IntegrityError

@login_required
def liste_campagnes(request):
    # Récupérer toutes les campagnes et les trier par id
    campagnes = Campagne.objects.all().order_by('id')  

    # Vérifier si la dernière campagne est ouverte ou fermée
    last_campagne = campagnes.last() if campagnes.exists() else None

    # Si aucune campagne n'existe ou si la dernière est fermée, afficher le bouton pour en ouvrir une nouvelle
    show_new_campaign_button = not last_campagne or not last_campagne.statut

    return render(request, 'campagne/campagne_list.html', {
        'campagnes': campagnes,
        'show_new_campaign_button': show_new_campaign_button
    })

@login_required
def ouvrir_campagne(request, id):
    campagne_annee = datetime.now().year

    if request.method == 'POST':
        type_campagne_choisi = request.POST.get('type_campagne', 'masse')

        if id != 0:
            campagne_courante = Campagne.objects.get(id=id)
            campagne_courante.statut = False
            campagne_courante.save()

            parts = campagne_courante.Campagne.split('-')
            annee_fin = int(parts[1])
            nouvelle_campagne = f"{annee_fin}-{annee_fin + 1}"
        else:
            nouvelle_campagne = f"{campagne_annee}-{campagne_annee + 1}"

        try:
            campagne_existante = Campagne.objects.filter(
                Campagne=nouvelle_campagne,
                type_campagne=type_campagne_choisi
            ).first()

            if campagne_existante:
                message = f'⚠️ La campagne "{nouvelle_campagne}" de type "{type_campagne_choisi}" existe déjà.'
                created = False
            else:
                Campagne.objects.create(
                    Campagne=nouvelle_campagne,
                    statut=True,
                    type_campagne=type_campagne_choisi,
                    user=request.user
                )
                message = f'✅ La campagne "{nouvelle_campagne}" ({type_campagne_choisi}) a été créée avec succès.'
                created = True

        except IntegrityError:
            message = f'❌ Erreur lors de la création : une campagne identique existe déjà.'
            created = False

        return render(request, 'campagne/confirmation.html', {
            'message': message,
            'created': created
        })

    # GET : afficher le formulaire de choix de type
    if id != 0:
        campagne_courante = Campagne.objects.get(id=id)
        parts = campagne_courante.Campagne.split('-')
        annee_fin = int(parts[1])
        nouvelle_campagne = f"{annee_fin}-{annee_fin + 1}"
        campagne_courante_str = campagne_courante.Campagne
        message = f'La campagne "{campagne_courante_str}" est maintenant fermée. Veuillez choisir le type de la nouvelle campagne "{nouvelle_campagne}".'
    else:
        nouvelle_campagne = f"{campagne_annee}-{campagne_annee + 1}"
        message = f'Aucune campagne active. Veuillez choisir le type de la première campagne "{nouvelle_campagne}".'

    return render(request, 'campagne/confirmation.html', {
        'message': message,
        'nouvelle_campagne': nouvelle_campagne,
        'id': id,
        'created': False
    })