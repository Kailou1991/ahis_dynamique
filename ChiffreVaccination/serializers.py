from rest_framework import serializers
from .models import ChiffreVaccination

class ChiffreVaccinationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ChiffreVaccination
        fields = '__all__'
