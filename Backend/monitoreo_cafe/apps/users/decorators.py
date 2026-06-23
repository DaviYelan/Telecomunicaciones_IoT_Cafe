"""
Decoradores de autorizacion basada en roles para vistas basadas en funciones (FBV).

Proporcionan control de acceso jerarquico reutilizable como decoradores
compatibles con el patron de Django (@login_required, @permission_required).
"""

from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

from .constants import ROLE_ADMIN, ROLE_DATA_MANAGER, ROLE_VIEWER


def role_required(required_role):
    """
    Decorador generico que verifica el rol minimo requerido.

    Uso:
        @role_required('data_manager')
        def mi_vista(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.has_role_or_higher(required_role):
                raise PermissionDenied(
                    'No tiene permisos suficientes para acceder a esta seccion.'
                )
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def viewer_required(view_func):
    """Requiere al menos el rol de Usuario Lector."""
    return role_required(ROLE_VIEWER)(view_func)


def data_manager_required(view_func):
    """Requiere al menos el rol de Gestor de Datos."""
    return role_required(ROLE_DATA_MANAGER)(view_func)


def admin_required(view_func):
    """Requiere el rol de Administrador del Sistema."""
    return role_required(ROLE_ADMIN)(view_func)
