import json
from functools import wraps

from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate
from django.views.decorators.http import require_POST

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import IsAuthenticated

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.exceptions import TokenError
from drf_spectacular.utils import (
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)

from .forms import MotoForm
from .models import Moto
from .serializers import (
    MotoCreateRequestSerializer,
    MotoCreateResponseSerializer,
    MotoSummarySerializer,
    MotoUpdateRequestSerializer,
    MotoUpdateResponseSerializer,
)

def sesion_web_requerida(vista):
    """
    Comprueba que exista una sesión web válida.
    Renueva el Access Token cuando expira.
    """

    @wraps(vista)
    def funcion(request, *args, **kwargs):

        access = request.session.get("access")
        refresh = request.session.get("refresh")

        if not access or not refresh:
            request.session.flush()
            return redirect("/")

        try:
            AccessToken(access)

        except TokenError:
            try:
                serializer = TokenRefreshSerializer(data={"refresh": refresh})
                serializer.is_valid(raise_exception=True)

                nuevos_tokens = serializer.validated_data

                request.session["access"] = nuevos_tokens["access"]

                if "refresh" in nuevos_tokens:
                    request.session["refresh"] = nuevos_tokens["refresh"]

            except Exception:
                request.session.flush()
                return redirect("/")

        return vista(request, *args, **kwargs)

    return funcion

class SessionJWTAuthentication(BaseAuthentication):
    """
    Permite que las API REST utilicen el JWT almacenado
    en la sesión Django cuando no reciben un Bearer Token.

    También renueva automáticamente el Access Token.
    """

    def authenticate(self, request):

        access = request.session.get("access")
        refresh = request.session.get("refresh")

        # Si no hay sesión JWT, permite continuar con
        # el siguiente método de autenticación.
        if not access and not refresh:
            return None

        if not access or not refresh:
            request.session.flush()
            raise AuthenticationFailed("Sesión expirada. Inicia sesión nuevamente.")

        # Exigir CSRF cuando se utiliza autenticación por sesión.
        SessionAuthentication().enforce_csrf(request)

        jwt_auth = JWTAuthentication()

        try:
            validated_token = jwt_auth.get_validated_token(access)

        except TokenError:
            # Access vencido: intentar renovar con Refresh.
            try:
                serializer = TokenRefreshSerializer(data={"refresh": refresh})
                serializer.is_valid(raise_exception=True)

                nuevos_tokens = serializer.validated_data

                request.session["access"] = nuevos_tokens["access"]

                if "refresh" in nuevos_tokens:
                    request.session["refresh"] = nuevos_tokens["refresh"]

                validated_token = jwt_auth.get_validated_token(
                    request.session["access"]
                )

            except Exception:
                request.session.flush()
                raise AuthenticationFailed(
                    "Tu sesión ha expirado. Inicia sesión nuevamente."
                )

        try:
            usuario = jwt_auth.get_user(validated_token)

            if not usuario.is_active:
                request.session.flush()
                raise AuthenticationFailed("Usuario desactivado.")

        except AuthenticationFailed:
            request.session.flush()
            raise

        return (usuario, validated_token)

def login_pagina(request):

    if request.session.get("access") and request.session.get("refresh"):
        return redirect("/motos/")

    return render(request, "motosapp/login.html")


@require_POST
def login_web(request):

    try:
        datos = json.loads(request.body)

        username = datos.get("username")
        password = datos.get("password")

        if not username or not password:
            return JsonResponse(
                {"error": "Debes ingresar usuario y contraseña"}, status=400
            )

        usuario = authenticate(request, username=username, password=password)

        if usuario is None:
            return JsonResponse(
                {"error": "Usuario o contraseña incorrectos"}, status=401
            )

        if not usuario.is_active:
            return JsonResponse({"error": "La cuenta está desactivada"}, status=403)

        # Generar JWT.
        refresh = RefreshToken.for_user(usuario)

        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        # Crear una nueva sesión Django.
        request.session.flush()

        request.session["access"] = access_token
        request.session["refresh"] = refresh_token
        request.session["usuario"] = usuario.username

        # Expiración de sesión: 30 minutos.
        request.session.set_expiry(1800)

        return JsonResponse(
            {"mensaje": "Inicio de sesión correcto", "usuario": usuario.username}
        )

    except json.JSONDecodeError:
        return JsonResponse({"error": "Solicitud JSON inválida"}, status=400)

@require_POST
def cerrar_sesion(request):

    refresh = request.session.get("refresh")

    if refresh:
        try:
            token = RefreshToken(refresh)
            token.blacklist()

        except TokenError:
            pass

    # Destruir la sesión Django.
    request.session.flush()

    return JsonResponse({"mensaje": "Sesión cerrada correctamente"})

@sesion_web_requerida
def lista_motos(request):
    motos = Moto.objects.all()
    return render(request, "motosapp/lista_motos.html", {"motos": motos})


@sesion_web_requerida
def crear_moto(request):
    if request.method == "POST":
        form = MotoForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            return redirect("lista_motos")
    else:
        form = MotoForm()

    return render(request, "motosapp/crear_moto.html", {"form": form})

@sesion_web_requerida
def detalle_moto(request, id):
    moto = get_object_or_404(Moto, pk=id)
    return render(request, "motosapp/detalle_moto.html", {"moto": moto})


@sesion_web_requerida
def editar_moto(request, id):
    moto = get_object_or_404(Moto, pk=id)

    if request.method == "POST":
        form = MotoForm(request.POST, request.FILES, instance=moto)
        if form.is_valid():
            form.save()
            return redirect("lista_motos")
    else:
        form = MotoForm(instance=moto)

    return render(
        request, "motosapp/editar_moto.html", {"form": form, "moto": moto}
    )


@sesion_web_requerida
def eliminar_moto(request, id):
    moto = get_object_or_404(Moto, pk=id)

    if request.method == "POST":
        moto.delete()
        return redirect("lista_motos")

    return render(request, "motosapp/eliminar_moto.html", {"moto": moto})

@extend_schema_view(
    get=extend_schema(
        operation_id="motos_list",
        tags=["Motos"],
        responses=MotoSummarySerializer(many=True),
    ),
    post=extend_schema(
        operation_id="motos_create",
        tags=["Motos"],
        request=MotoCreateRequestSerializer,
        responses={
            201: MotoCreateResponseSerializer,
            400: OpenApiResponse(description="Faltan campos obligatorios."),
        },
    ),
)
class MotosApiView(APIView):

    authentication_classes = [JWTAuthentication, SessionJWTAuthentication]

    permission_classes = [IsAuthenticated]

    # GET: listar todas las motos.
    def get(self, request):

        motos = Moto.objects.all()

        datos = []
        # fields = ['nombre', 'marca', 'anio', 'cilindrada', 'precio']
        for moto in motos:
            datos.append(
                {
                    "id": moto.id,
                    "nombre": moto.nombre,
                    "anio": moto.anio,
                    "cilindrada": moto.cilindrada,
                    "precio": moto.precio,
                }
            )

        return Response(datos, status=status.HTTP_200_OK)

    # POST: crear una nueva moto.
    def post(self, request):

        nombre = request.data.get("nombre")
        anio = request.data.get("anio")
        cilindrada = request.data.get("cilindrada")
        precio = request.data.get("precio")

        if not nombre or not anio or not cilindrada or not precio:
            return Response(
                {"error": "Los campos son obligatorios"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        moto = Moto.objects.create(
            nombre=nombre, 
            anio=anio, 
            cilindrada=cilindrada,
            precio=precio
        )

        return Response(
            {
                "mensaje": "Moto creada correctamente",
                "moto": {
                    "id": moto.id,
                    "nombre": moto.nombre,
                    "anio": moto.anio,
                    "cilindrada": moto.cilindrada,
                    "precio": moto.precio,
                },
            },
            status=status.HTTP_201_CREATED,
        )


@extend_schema_view(
    get=extend_schema(
        operation_id="moto_retrieve",
        tags=["Motos"],
        responses={
            200: MotoSummarySerializer,
            404: OpenApiResponse(description="Moto no encontrada."),
        },
    ),
    delete=extend_schema(
        operation_id="moto_delete",
        tags=["Motos"],
        responses={
            204: OpenApiResponse(description="Moto eliminada correctamente."),
            404: OpenApiResponse(description="Moto no encontrada."),
        },
    ),
    put=extend_schema(
        operation_id="moto_update",
        tags=["Motos"],
        request=MotoUpdateRequestSerializer,
        responses={
            200: MotoUpdateResponseSerializer,
            400: OpenApiResponse(description="Los datos enviados no son válidos."),
            404: OpenApiResponse(description="Moto no encontrada."),
        },
    ),
)
class MotoDetalleApiView(APIView):

    authentication_classes = [JWTAuthentication, SessionJWTAuthentication]

    permission_classes = [IsAuthenticated]

    # GET: consultar moto por ID.
    def get(self, request, id):

        moto = get_object_or_404(Moto, id=id)

        return Response(
            {
                    "id": moto.id,
                    "nombre": moto.nombre,
                    "anio": moto.anio,
                    "cilindrada": moto.cilindrada,
                    "precio": moto.precio,
                },
            status=status.HTTP_200_OK,
        )

    # DELETE: eliminar moto.
    def delete(self, request, id):

        moto = get_object_or_404(Moto, id=id)
        moto.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)

    # PUT: actualizar todos los campos.
    def put(self, request, id):
        moto = get_object_or_404(Moto, id=id)
        form = MotoForm(request.data, request.FILES, instance=moto)

        if not form.is_valid():
            return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)

        moto = form.save()

        return Response(
            {
                "mensaje": "Tarea Actualizada correctamente",
                "id": moto.id,
                "nombre": moto.nombre,
                "marca": moto.marca,
                "anio": moto.anio,
                "cilindrada": moto.cilindrada,
                "precio": moto.precio,
                "imagen": moto.imagen.url if moto.imagen else None,
            },
            status=status.HTTP_200_OK,
        )


