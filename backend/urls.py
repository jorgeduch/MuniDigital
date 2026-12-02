from django.urls import path

from . import views

urlpatterns = [
    path("api/patentes/<str:rol_patente>/", views.consultar_detalle_patente),
]
