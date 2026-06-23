"""
Constantes centralizadas para el modulo de usuarios.

Define roles, jerarquias y opciones reutilizables en todo el modulo.
"""


# ---------------------------------------------------------------------------
# Roles del sistema (RBAC)
# ---------------------------------------------------------------------------
ROLE_VIEWER = 'viewer'
ROLE_DATA_MANAGER = 'data_manager'
ROLE_ADMIN = 'admin'

ROLE_CHOICES = [
    (ROLE_VIEWER, 'Usuario Lector'),
    (ROLE_DATA_MANAGER, 'Gestor de Datos'),
    (ROLE_ADMIN, 'Administrador del Sistema'),
]

# Mapa de jerarquia numerica: mayor valor = mayor privilegio.
ROLE_HIERARCHY = {
    ROLE_VIEWER: 1,
    ROLE_DATA_MANAGER: 2,
    ROLE_ADMIN: 3,
}


# ---------------------------------------------------------------------------
# Mensajes de error reutilizables
# ---------------------------------------------------------------------------
ERROR_MESSAGES = {
    'role_insufficient': 'No tiene permisos suficientes para realizar esta accion.',
    'account_inactive': 'Esta cuenta ha sido desactivada. Contacte al administrador.',
    'password_mismatch': 'Las contrasenas no coinciden.',
    'role_change_denied': 'Solo un administrador puede cambiar roles de usuario.',
    'self_deactivation': 'No puede desactivar su propia cuenta.',
}
