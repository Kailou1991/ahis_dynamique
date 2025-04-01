from django.contrib import messages
from .models import Espece,ChiffreVaccination
from .form import ChiffreVaccinationForm
from django.shortcuts import render, redirect, get_object_or_404

#@login_required
def delete_chiffre_vaccination(request, pk):
    chiffre_vaccination = get_object_or_404(ChiffreVaccination, pk=pk)

    if request.method == 'POST':
        chiffre_vaccination.delete()
        return redirect('list_chiffre_vaccination')  # Remplacez 'list_chiffre_vaccination' par le nom de votre vue de liste

    return render(request, 'chiffreVaccination/Confirm_suppression_chiffre.html', {'chiffre_vaccination': chiffre_vaccination})


