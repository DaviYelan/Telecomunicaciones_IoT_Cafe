"""
Mixins de autorizacion basada en roles para vistas basadas en clases (CBV).

Proporcionan control de acceso jerarquico reutilizable.
Cada mixin verifica que el usuario autenticado posea al menos
el nivel de rol requerido.
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied

from .constants import ROLE_ADMIN, ROLE_DATA_MANAGER, ROLE_VIEWER


class RoleRequiredMixin(LoginRequiredMixin):
    """
    Mixin generico que verifica el rol minimo requerido.

    Uso:
        class MiVista(RoleRequiredMixin, View):
            required_role = 'data_manager'
    """

    required_role = ROLE_VIEWER

    def dispatch(self, request, *args, **kwargs):
        """Verifica autenticacion y nivel de rol antes de despachar."""
        response = super().dispatch(request, *args, **kwargs)

        # Si LoginRequiredMixin ya redirige, respetar esa respuesta
        if not request.user.is_authenticated:
            return response

        if not request.user.has_role_or_higher(self.required_role):
            raise PermissionDenied(
                'No tiene permisos suficientes para acceder a esta seccion.'
            )

        return response


class ViewerRequiredMixin(RoleRequiredMixin):
    """Requiere al menos el rol de Usuario Lector."""

    required_role = ROLE_VIEWER


class DataManagerRequiredMixin(RoleRequiredMixin):
    """Requiere al menos el rol de Gestor de Datos."""

    required_role = ROLE_DATA_MANAGER


class AdminRequiredMixin(RoleRequiredMixin):
    """Requiere el rol de Administrador del Sistema."""

    required_role = ROLE_ADMIN
