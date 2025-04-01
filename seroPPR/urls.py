from django.urls import path
from .views import upload_excel,analyse_epidemiologique

urlpatterns = [
    path('upload/', upload_excel, name='upload_excel'),
     path('analyse/', analyse_epidemiologique, name='analyse_epidemiologique'),
]
