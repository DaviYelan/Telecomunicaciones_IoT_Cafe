"""
Modelo de usuario personalizado para la plataforma de Monitoreo IoT Cafe.

Extiende AbstractUser para agregar campos institucionales, sistema RBAC
con tres roles jerarquicos y trazabilidad de cuentas.
"""

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone

from .constants import (
    ROLE_ADMIN,
    ROLE_CHOICES,
    ROLE_DATA_MANAGER,
    ROLE_HIERARCHY,
    ROLE_VIEWER,
)


class UserManager(BaseUserManager):
    """
    Manager personalizado que utiliza email como identificador unico
    para autenticacion en lugar de username.
    """

    def _create_user(self, email, username, password=None, **extra_fields):
        """Metodo base para creacion de usuarios con validacion."""
        if not email:
            raise ValueError('El campo email es obligatorio.')
        if not username:
            raise ValueError('El campo username es obligatorio.')

        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, username, password=None, **extra_fields):
        """Crea un usuario regular con rol Viewer por defecto."""
        extra_fields.setdefault('is_staff', False)
        extra_fields.setdefault('is_superuser', False)
        extra_fields.setdefault('role', ROLE_VIEWER)
        return self._create_user(email, username, password, **extra_fields)

    def create_superuser(self, email, username, password=None, **extra_fields):
        """Crea un superusuario con rol Admin y todos los privilegios."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', ROLE_ADMIN)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Un superusuario debe tener is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Un superusuario debe tener is_superuser=True.')

        return self._create_user(email, username, password, **extra_fields)


class User(AbstractUser):
    """
    Modelo de usuario personalizado.

    Utiliza email como campo principal de autenticacion (USERNAME_FIELD).
    Implementa RBAC con tres niveles jerarquicos:
      1. Viewer       - Acceso de solo lectura al dashboard.
      2. Data Manager - Lectura + reportes avanzados + exportacion.
      3. Admin        - Control total del sistema.
    """

    # ------------------------------------------------------------------
    # Campos de autenticacion
    # ------------------------------------------------------------------
    email = models.EmailField(
        'correo electronico',
        unique=True,
        error_messages={
            'unique': 'Ya existe un usuario con este correo electronico.',
        },
    )

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    # ------------------------------------------------------------------
    # RBAC - Control de acceso basado en roles
    # ------------------------------------------------------------------
    role = models.CharField(
        'rol del sistema',
        max_length=20,
        choices=ROLE_CHOICES,
        default=ROLE_VIEWER,
        db_index=True,
        help_text='Rol que determina los permisos del usuario en la plataforma.',
    )

    # ------------------------------------------------------------------
    # Trazabilidad y estado de la cuenta
    # ------------------------------------------------------------------
    created_by = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_users',
        verbose_name='creado por',
        help_text='Administrador que registro esta cuenta.',
    )
    last_password_change = models.DateTimeField(
        'ultimo cambio de contrasena',
        null=True,
        blank=True,
    )

    # ------------------------------------------------------------------
    # Manager personalizado
    # ------------------------------------------------------------------
    objects = UserManager()

    class Meta:
        db_table = 'users'
        verbose_name = 'usuario'
        verbose_name_plural = 'usuarios'
        ordering = ['-date_joined']
        indexes = [
            models.Index(fields=['role'], name='idx_user_role'),
            models.Index(fields=['email'], name='idx_user_email'),
            models.Index(fields=['-date_joined'], name='idx_user_joined'),
        ]

    def __str__(self):
        return self.email

    # ------------------------------------------------------------------
    # Metodos de verificacion de rol
    # ------------------------------------------------------------------
    def is_viewer(self) -> bool:
        """Retorna True si el usuario tiene rol Viewer."""
        return self.role == ROLE_VIEWER

    def is_data_manager(self) -> bool:
        """Retorna True si el usuario tiene rol Data Manager."""
        return self.role == ROLE_DATA_MANAGER

    def is_admin_role(self) -> bool:
        """Retorna True si el usuario tiene rol Admin."""
        return self.role == ROLE_ADMIN

    def has_role_or_higher(self, required_role: str) -> bool:
        """
        Verifica si el usuario tiene el rol requerido o uno superior
        en la jerarquia definida.

        Args:
            required_role: Rol minimo necesario (viewer, data_manager, admin).

        Returns:
            True si el nivel del rol del usuario es >= al requerido.
        """
        user_level = ROLE_HIERARCHY.get(self.role, 0)
        required_level = ROLE_HIERARCHY.get(required_role, 0)
        return user_level >= required_level

    def get_role_display_name(self) -> str:
        """Retorna el nombre legible del rol actual."""
        role_map = dict(ROLE_CHOICES)
        return role_map.get(self.role, self.role)

    # ------------------------------------------------------------------
    # Utilidades
    # ------------------------------------------------------------------
    def get_full_name(self) -> str:
        """Retorna el nombre completo del usuario."""
        full_name = f'{self.first_name} {self.last_name}'.strip()
        return full_name or self.username

    def mark_password_changed(self):
        """Registra la fecha del ultimo cambio de contrasena."""
        self.last_password_change = timezone.now()
        self.save(update_fields=['last_password_change'])
