from django.urls import path
from . import views
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


urlpatterns = [
    # LOGIN Y SESION WEB
    path("", views.login_pagina, name="login_pagina"),
    path("web/login/", views.login_web, name="login_web"),
    path("web/logout/", views.cerrar_sesion, name="cerrar_sesion"),
    # PAGINAS DE TAREAS
    path("motos/", views.lista_motos, name="lista_motos"),
    path("crear_moto/", views.crear_moto, name="crear_moto"),
    path("detalle_moto/<int:id>/", views.detalle_moto, name="detalle_moto"),
    path("editar_moto/<int:id>/", views.editar_moto, name="editar_moto"),
    path("eliminar_moto/<int:id>/", views.eliminar_moto, name="eliminar_moto"),
    # API REST - TAREAS
    path("api/motos/", views.MotosApiView.as_view(), name="api_motos"),
    path(
        "api/motos/<int:id>/",
        views.MotoDetalleApiView.as_view(),
        name="api_moto_detalle",
    ),
    # JWT - GENERAR Y RENOVAR TOKENS
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
]
