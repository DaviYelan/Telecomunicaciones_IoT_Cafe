from django.apps import AppConfig


class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.users'
    verbose_name = 'Gestion de Usuarios'

    def ready(self):
        """Importa signals cuando la aplicacion esta lista."""
        import apps.users.signals  # noqa: F401
