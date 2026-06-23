"""
Signals del modulo de usuarios.

Registra eventos de autenticacion y cambios en cuentas de usuario
para propositos de auditoria y seguridad.
"""

import logging

from django.contrib.auth.models import Group
from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.db.models.signals import post_save
from django.dispatch import receiver

from .constants import ROLE_ADMIN, ROLE_DATA_MANAGER, ROLE_VIEWER
from .models import User

logger = logging.getLogger('apps.users.audit')


def _get_client_info(request) -> dict:
    """Extrae informacion del cliente de la solicitud HTTP."""
    if request is None:
        return {'ip': 'desconocida', 'user_agent': 'desconocido'}
    return {
        'ip': request.META.get('REMOTE_ADDR', 'desconocida'),
        'user_agent': request.META.get('HTTP_USER_AGENT', 'desconocido')[:200],
    }


# ---------------------------------------------------------------------------
# Signals de creacion y sincronizacion de usuario
# ---------------------------------------------------------------------------
@receiver(post_save, sender=User)
def sync_user_role_groups(sender, instance, created, **kwargs):
    """
    Sincroniza el rol del usuario con los grupos de Django correspondientes
    para asegurar el funcionamiento del sistema de permisos nativo.
    """
    role_to_group = {
        ROLE_VIEWER: 'Viewer',
        ROLE_DATA_MANAGER: 'Data Manager',
        ROLE_ADMIN: 'Admin',
    }

    group_name = role_to_group.get(instance.role)
    if not group_name:
        return

    try:
        target_group = Group.objects.get(name=group_name)
    except Group.DoesNotExist:
        # Se omite de forma segura si los grupos no existen (ej. antes de ejecutar commands)
        return

    managed_groups = list(role_to_group.values())
    user_groups = instance.groups.all()

    # Agregar el grupo objetivo si no esta asociado
    if target_group not in user_groups:
        instance.groups.add(target_group)

    # Remover de otros grupos de roles gestionados por el sistema
    groups_to_remove = [
        g for g in user_groups
        if g.name in managed_groups and g.name != group_name
    ]
    if groups_to_remove:
        instance.groups.remove(*groups_to_remove)


@receiver(post_save, sender=User)
def log_user_creation(sender, instance, created, **kwargs):
    """Registra la creacion de nuevos usuarios."""
    if created:
        logger.info(
            'Nuevo usuario creado: email=%s, username=%s, rol=%s',
            instance.email,
            instance.username,
            instance.role,
        )


# ---------------------------------------------------------------------------
# Signals de autenticacion
# ---------------------------------------------------------------------------
@receiver(user_logged_in)
def log_user_login(sender, request, user, **kwargs):
    """Registra inicios de sesion exitosos."""
    client = _get_client_info(request)
    logger.info(
        'Inicio de sesion exitoso: email=%s, ip=%s, user_agent=%s',
        user.email,
        client['ip'],
        client['user_agent'],
    )


@receiver(user_logged_out)
def log_user_logout(sender, request, user, **kwargs):
    """Registra cierres de sesion."""
    if user is None:
        return

    client = _get_client_info(request)
    logger.info(
        'Cierre de sesion: email=%s, ip=%s',
        user.email,
        client['ip'],
    )


@receiver(user_login_failed)
def log_failed_login(sender, credentials, request, **kwargs):
    """
    Registra intentos fallidos de inicio de sesion.

    Nivel WARNING para facilitar la deteccion de ataques de fuerza bruta
    en sistemas de monitoreo de logs.
    """
    client = _get_client_info(request)
    # No registrar la contrasena, solo el identificador utilizado
    identifier = credentials.get('email', credentials.get('username', 'desconocido'))
    logger.warning(
        'Intento de inicio de sesion fallido: identificador=%s, ip=%s, user_agent=%s',
        identifier,
        client['ip'],
        client['user_agent'],
    )
