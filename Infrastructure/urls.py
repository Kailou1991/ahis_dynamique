from django.urls import path
from . import views

urlpatterns = [
    path('insfrastructures/', views.list_insfrastructures, name='insfrastructure_list'),
    path('insfrastructure/create/', views.create_insfrastructure, name='create_insfrastructure'),
    path('insfrastructure/<int:pk>/update/', views.update_insfrastructure, name='update_insfrastructure'),
    path('insfrastructure/<int:pk>/delete/', views.delete_insfrastructure, name='delete_insfrastructure'),
    path('insfrastructure/<int:pk>/', views.detail_insfrastructure, name='detail_insfrastructure'), 
    path('insfrastructure/create/get_departements/', views.get_departements, name='get_departements'),
    path('insfrastructure/create/get_communes/',views.get_communes, name='get_communes'),
    path('dashbord_infra/', views.dashboard_view, name='dashbord_infra'),
    path('exporter_donnees_excel_infra/', views.exporter_donnees_excel_infra, name='exporter_donnees_excel_infra'),



] 


