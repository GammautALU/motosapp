from django.apps import AppConfig


class MotosappConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'motosapp'

    def ready(self):
        from . import schema
