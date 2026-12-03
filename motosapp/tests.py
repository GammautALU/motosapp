import re
import yaml

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from .models import Moto


def iniciar_sesion_web(client):
    session = client.session
    session["access"] = str(AccessToken())
    session["refresh"] = "unused-refresh-token"
    session.save()


class CrearMotoViewTests(TestCase):
    def setUp(self):
        iniciar_sesion_web(self.client)

    def test_crear_moto_muestra_el_formulario(self):
        response = self.client.get(reverse('crear_moto'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<h1>Ingresar nueva moto</h1>')
        self.assertContains(response, 'name="nombre"')
        self.assertContains(response, 'name="marca"')

    def test_crear_moto_guarda_y_vuelve_a_la_lista(self):
        response = self.client.post(
            reverse('crear_moto'),
            {
                'nombre': 'Moto de prueba',
                'marca': 'Marca de prueba',
                'anio': 2024,
                'cilindrada': 250,
                'precio': 3000,
            },
        )

        self.assertRedirects(response, reverse('lista_motos'))
        self.assertTrue(Moto.objects.filter(nombre='Moto de prueba').exists())


class EliminarMotoViewTests(TestCase):
    def setUp(self):
        iniciar_sesion_web(self.client)
        self.moto = Moto.objects.create(
            nombre='Moto de prueba',
            marca='Marca de prueba',
            anio=2024,
            cilindrada=250,
            precio=3000,
        )

    def test_eliminar_moto_muestra_confirmacion(self):
        response = self.client.get(
            reverse('eliminar_moto', args=[self.moto.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Confirmar eliminación')
        self.assertContains(response, 'Moto de prueba')

    def test_eliminar_moto_elimina_y_vuelve_a_la_lista(self):
        response = self.client.post(
            reverse('eliminar_moto', args=[self.moto.pk])
        )

        self.assertRedirects(response, reverse('lista_motos'))
        self.assertFalse(Moto.objects.filter(pk=self.moto.pk).exists())


class DetalleMotoViewTests(TestCase):
    def setUp(self):
        iniciar_sesion_web(self.client)
        self.moto = Moto.objects.create(
            nombre='Moto de prueba',
            marca='Marca de prueba',
            anio=2024,
            cilindrada=250,
            precio=3000,
        )

    def test_detalle_muestra_la_moto_y_acciones(self):
        response = self.client.get(
            reverse('detalle_moto', args=[self.moto.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Moto de prueba')
        self.assertContains(
            response, reverse('editar_moto', args=[self.moto.pk])
        )
        self.assertContains(
            response, reverse('eliminar_moto', args=[self.moto.pk])
        )


class EditarMotoViewTests(TestCase):
    def setUp(self):
        iniciar_sesion_web(self.client)
        self.moto = Moto.objects.create(
            nombre='Moto original',
            marca='Marca original',
            anio=2024,
            cilindrada=250,
            precio=3000,
        )

    def test_editar_muestra_datos_actuales(self):
        response = self.client.get(
            reverse('editar_moto', args=[self.moto.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Moto original')
        self.assertContains(response, 'name="nombre"')
        self.assertContains(response, "method: 'PUT'")

    def test_editar_guarda_cambios_y_vuelve_al_catalogo(self):
        response = self.client.post(
            reverse('editar_moto', args=[self.moto.pk]),
            {
                'nombre': 'Moto actualizada',
                'marca': 'Marca actualizada',
                'anio': 2025,
                'cilindrada': 400,
                'precio': 5000,
            },
        )

        self.assertRedirects(response, reverse('lista_motos'))
        self.moto.refresh_from_db()
        self.assertEqual(self.moto.nombre, 'Moto actualizada')
        self.assertEqual(self.moto.marca, 'Marca actualizada')


class MotoApiMethodTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='moto-api-user',
            password='test-password',
        )
        self.client = APIClient(enforce_csrf_checks=True)
        login_page = self.client.get(reverse('login_pagina'))
        csrf_token = re.search(
            r'name="csrfmiddlewaretoken" value="([^"]+)"',
            login_page.content.decode(),
        ).group(1)

        refresh = RefreshToken.for_user(self.user)
        session = self.client.session
        session['access'] = str(refresh.access_token)
        session['refresh'] = str(refresh)
        session.save()
        self.csrf_token = csrf_token

        self.moto = Moto.objects.create(
            nombre='Moto original',
            marca='Marca original',
            anio=2024,
            cilindrada=250,
            precio=3000,
        )

    def test_put_actualiza_la_moto_por_la_api(self):
        response = self.client.put(
            reverse('api_moto_detalle', args=[self.moto.pk]),
            {
                'nombre': 'Moto actualizada',
                'marca': 'Marca actualizada',
                'anio': 2025,
                'cilindrada': 400,
                'precio': 5000,
            },
            format='multipart',
            HTTP_X_CSRFTOKEN=self.csrf_token,
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.moto.refresh_from_db()
        self.assertEqual(self.moto.nombre, 'Moto actualizada')
        self.assertEqual(self.moto.marca, 'Marca actualizada')

    def test_delete_elimina_la_moto_por_la_api(self):
        response = self.client.delete(
            reverse('api_moto_detalle', args=[self.moto.pk]),
            HTTP_X_CSRFTOKEN=self.csrf_token,
        )

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Moto.objects.filter(pk=self.moto.pk).exists())


class SwaggerDocumentationTests(SimpleTestCase):
    def test_swagger_ui_and_openapi_schema_are_available(self):
        docs_response = self.client.get(reverse('swagger-ui'))
        schema_response = self.client.get(reverse('schema'))

        self.assertEqual(docs_response.status_code, 200)
        self.assertContains(docs_response, 'id="swagger-ui"')
        self.assertEqual(schema_response.status_code, 200)

        schema = yaml.safe_load(schema_response.content)
        self.assertIn('/api/motos/', schema['paths'])
        self.assertIn('/api/motos/{id}/', schema['paths'])
        self.assertIn('put', schema['paths']['/api/motos/{id}/'])
        self.assertIn('delete', schema['paths']['/api/motos/{id}/'])
        self.assertIn('/api/token/', schema['paths'])
        self.assertTrue(schema['paths']['/api/motos/']['post']['requestBody'])
        self.assertIn('jwtAuth', schema['components']['securitySchemes'])
