from drf_spectacular.extensions import OpenApiAuthenticationExtension


class SessionJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "motosapp.views.SessionJWTAuthentication"
    name = "sessionCookieAuth"

    def get_security_definition(self, auto_schema):
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": "sessionid",
            "description": (
                "Autenticación por sesión Django. Las solicitudes que modifican "
                "datos también requieren el encabezado X-CSRFToken."
            ),
        }
