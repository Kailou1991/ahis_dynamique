from django.contrib import messages
from .models import ChiffreVaccination
from .form import ChiffreVaccinationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from data_initialization.decorators import group_required

@login_required
@group_required('Administrateur Système', 'Administrateur Régional', 'Administrateur Départemental', 'Superviseur de Campagne')
def update_chiffre_vaccination(request, pk):
    chiffre_vaccination = get_object_or_404(ChiffreVaccination, pk=pk)

    if request.method == 'POST':
        # Passez les paramètres utilisateur et session au formulaire
        form = ChiffreVaccinationForm(request.POST, instance=chiffre_vaccination, user=request.user, session=request.session)
        if form.is_valid():
            form.save()  # Sauvegarde l'instance mise à jour
            messages.success(request, "Le chiffre de vaccination a été mis à jour avec succès.")
            return redirect('list_chiffre_vaccination')
    else:
        # Instanciez le formulaire avec l'instance actuelle et les paramètres utilisateur/session
        form = ChiffreVaccinationForm(instance=chiffre_vaccination, user=request.user, session=request.session)

    return render(request, 'chiffreVaccination/update_chiffre_vaccination.html', {
        'form': form,
        'chiffre_vaccination': chiffre_vaccination,
        'region_id': chiffre_vaccination.region.id if chiffre_vaccination.region else None,
        'departement_id': chiffre_vaccination.departement.id if chiffre_vaccination.departement else None,
        'commune_id': chiffre_vaccination.commune.id if chiffre_vaccination.commune else None,
    })
