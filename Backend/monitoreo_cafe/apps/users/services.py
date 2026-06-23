"""
Capa de servicios del modulo de usuarios.

Encapsula la logica de negocio separada de las vistas, siguiendo
el patron Service Layer para mantener las vistas delgadas.
"""

import logging

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from .constants import (
    ERROR_MESSAGES,
    ROLE_ADMIN,
    ROLE_HIERARCHY,
    ROLE_VIEWER,
)
from .models import User

logger = logging.getLogger('apps.users')


class UserService:
    """Servicio centralizado para operaciones de gestion de usuarios."""

    @staticmethod
    @transaction.atomic
    def create_user(
        data: dict,
        created_by: User | None = None,
    ) -> User:
        """
        Crea un nuevo usuario con los datos proporcionados.

        Args:
            data: Diccionario con los campos del usuario.
                  Campos requeridos: email, username, password.
                  Campos opcionales: first_name, last_name, role.
            created_by: Usuario administrador que realiza la creacion.

        Returns:
            Instancia del usuario creado.

        Raises:
            ValidationError: Si los datos no pasan las validaciones.
            PermissionDenied: Si el creador no tiene permisos suficientes.
        """
        if created_by and not created_by.has_role_or_higher(ROLE_ADMIN):
            raise PermissionDenied(ERROR_MESSAGES['role_change_denied'])

        email = data.get('email', '').strip()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        role = data.get('role', ROLE_VIEWER)

        if not email:
            raise ValidationError({'email': 'El correo electronico es obligatorio.'})
        if not username:
            raise ValidationError({'username': 'El nombre de usuario es obligatorio.'})
        if not password:
            raise ValidationError({'password': 'La contrasena es obligatoria.'})

        # Validar contrasena contra los validadores de Django
        validate_password(password)

        user = User.objects.create_user(
            email=email,
            username=username,
            password=password,
            role=role,
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            created_by=created_by,
        )

        logger.info(
            'Usuario creado: %s (rol: %s) por %s',
            user.email,
            user.get_role_display_name(),
            created_by.email if created_by else 'sistema',
        )

        return user

    @staticmethod
    @transaction.atomic
    def update_user(
        user: User,
        data: dict,
        updated_by: User,
    ) -> User:
        """
        Actualiza los datos de un usuario existente.

        Args:
            user: Instancia del usuario a actualizar.
            data: Diccionario con los campos a modificar.
            updated_by: Usuario que realiza la actualizacion.

        Returns:
            Instancia del usuario actualizado.

        Raises:
            PermissionDenied: Si el actualizador no tiene permisos.
        """
        is_self_update = user.pk == updated_by.pk
        is_admin = updated_by.has_role_or_higher(ROLE_ADMIN)

        if not is_self_update and not is_admin:
            raise PermissionDenied(ERROR_MESSAGES['role_insufficient'])

        # Campos que un usuario puede editar de si mismo
        self_editable_fields = {
            'first_name', 'last_name',
        }

        # Campos adicionales que solo un admin puede editar
        admin_only_fields = {
            'email', 'username', 'role', 'is_active',
        }

        allowed_fields = self_editable_fields.copy()
        if is_admin:
            allowed_fields |= admin_only_fields

        update_fields = []
        for field, value in data.items():
            if field in allowed_fields and hasattr(user, field):
                setattr(user, field, value)
                update_fields.append(field)

        if update_fields:
            user.save(update_fields=update_fields)
            logger.info(
                'Usuario actualizado: %s | Campos: %s | Por: %s',
                user.email,
                ', '.join(update_fields),
                updated_by.email,
            )

        return user

    @staticmethod
    @transaction.atomic
    def deactivate_user(
        user: User,
        deactivated_by: User,
        reason: str = '',
    ) -> User:
        """
        Desactiva la cuenta de un usuario.

        Args:
            user: Usuario a desactivar.
            deactivated_by: Administrador que realiza la desactivacion.
            reason: Razon de la desactivacion (para auditoria).

        Returns:
            Instancia del usuario desactivado.

        Raises:
            PermissionDenied: Si no es administrador o intenta auto-desactivarse.
        """
        if not deactivated_by.has_role_or_higher(ROLE_ADMIN):
            raise PermissionDenied(ERROR_MESSAGES['role_insufficient'])

        if user.pk == deactivated_by.pk:
            raise PermissionDenied(ERROR_MESSAGES['self_deactivation'])

        user.is_active = False
        user.save(update_fields=['is_active'])

        logger.warning(
            'Usuario desactivado: %s | Por: %s | Razon: %s',
            user.email,
            deactivated_by.email,
            reason or 'No especificada',
        )

        return user

    @staticmethod
    @transaction.atomic
    def activate_user(
        user: User,
        activated_by: User,
    ) -> User:
        """
        Reactiva la cuenta de un usuario previamente desactivado.

        Args:
            user: Usuario a reactivar.
            activated_by: Administrador que realiza la reactivacion.

        Returns:
            Instancia del usuario reactivado.
        """
        if not activated_by.has_role_or_higher(ROLE_ADMIN):
            raise PermissionDenied(ERROR_MESSAGES['role_insufficient'])

        user.is_active = True
        user.save(update_fields=['is_active'])

        logger.info(
            'Usuario reactivado: %s | Por: %s',
            user.email,
            activated_by.email,
        )

        return user

    @staticmethod
    @transaction.atomic
    def change_user_role(
        user: User,
        new_role: str,
        changed_by: User,
    ) -> User:
        """
        Cambia el rol de un usuario.

        Args:
            user: Usuario cuyo rol se va a cambiar.
            new_role: Nuevo rol a asignar.
            changed_by: Administrador que realiza el cambio.

        Returns:
            Instancia del usuario con el nuevo rol.

        Raises:
            PermissionDenied: Si el usuario no es administrador.
            ValidationError: Si el rol proporcionado no es valido.
        """
        if not changed_by.has_role_or_higher(ROLE_ADMIN):
            raise PermissionDenied(ERROR_MESSAGES['role_change_denied'])

        if new_role not in ROLE_HIERARCHY:
            raise ValidationError(
                {'role': f'Rol no valido: {new_role}'}
            )

        old_role = user.role
        user.role = new_role
        user.save(update_fields=['role'])

        logger.info(
            'Rol cambiado: %s | %s -> %s | Por: %s',
            user.email,
            old_role,
            new_role,
            changed_by.email,
        )

        return user

    @staticmethod
    def change_password(
        user: User,
        old_password: str,
        new_password: str,
    ) -> User:
        """
        Cambia la contrasena de un usuario con validacion.

        Args:
            user: Usuario que cambia su contrasena.
            old_password: Contrasena actual.
            new_password: Nueva contrasena.

        Returns:
            Instancia del usuario con la contrasena actualizada.

        Raises:
            ValidationError: Si la contrasena actual es incorrecta
                            o la nueva no cumple los validadores.
        """
        if not user.check_password(old_password):
            raise ValidationError(
                {'old_password': 'La contrasena actual es incorrecta.'}
            )

        validate_password(new_password, user)
        user.set_password(new_password)
        user.save(update_fields=['password'])
        user.mark_password_changed()

        logger.info(
            'Contrasena cambiada para: %s',
            user.email,
        )

        return user
