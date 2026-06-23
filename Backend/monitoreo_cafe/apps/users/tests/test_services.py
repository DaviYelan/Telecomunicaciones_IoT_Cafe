"""
Tests unitarios para la capa de servicios de usuarios (UserService).
"""

from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase

from apps.users.constants import (
    ROLE_ADMIN,
    ROLE_DATA_MANAGER,
    ROLE_VIEWER,
)
from apps.users.services import UserService

User = get_user_model()


class UserServiceCreateTests(TestCase):
    """Tests de creacion de usuarios via UserService."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            username='admin',
            password='adminpass12345',
        )

    def test_create_user_success(self):
        """Crear un usuario con datos validos a traves del servicio."""
        user = UserService.create_user(
            data={
                'email': 'new@example.com',
                'username': 'newuser',
                'password': 'securepass123!',
                'first_name': 'Juan',
                'last_name': 'Perez',
                'role': ROLE_VIEWER,
            },
            created_by=self.admin,
        )
        self.assertEqual(user.email, 'new@example.com')
        self.assertEqual(user.role, ROLE_VIEWER)
        self.assertEqual(user.created_by, self.admin)

    def test_create_user_default_role_viewer(self):
        """El rol por defecto es Viewer si no se especifica."""
        user = UserService.create_user(
            data={
                'email': 'default@example.com',
                'username': 'defaultuser',
                'password': 'securepass123!',
            },
            created_by=self.admin,
        )
        self.assertEqual(user.role, ROLE_VIEWER)

    def test_create_user_without_email_raises_error(self):
        """Debe lanzar ValidationError si no se proporciona email."""
        with self.assertRaises(ValidationError):
            UserService.create_user(
                data={
                    'email': '',
                    'username': 'nomail',
                    'password': 'securepass123!',
                },
                created_by=self.admin,
            )

    def test_create_user_non_admin_denied(self):
        """Un usuario no admin no puede crear otros usuarios."""
        viewer = User.objects.create_user(
            email='viewer@example.com',
            username='viewer',
            password='viewerpass123!',
            role=ROLE_VIEWER,
        )
        with self.assertRaises(PermissionDenied):
            UserService.create_user(
                data={
                    'email': 'new2@example.com',
                    'username': 'new2',
                    'password': 'securepass123!',
                },
                created_by=viewer,
            )


class UserServiceUpdateTests(TestCase):
    """Tests de actualizacion de usuarios via UserService."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            username='admin',
            password='adminpass12345',
        )
        self.viewer = User.objects.create_user(
            email='viewer@example.com',
            username='viewer',
            password='viewerpass123!',
            role=ROLE_VIEWER,
        )

    def test_admin_can_update_any_user(self):
        """Un admin puede actualizar datos de cualquier usuario."""
        UserService.update_user(
            user=self.viewer,
            data={'first_name': 'Juan', 'last_name': 'Perez'},
            updated_by=self.admin,
        )
        self.viewer.refresh_from_db()
        self.assertEqual(self.viewer.first_name, 'Juan')
        self.assertEqual(self.viewer.last_name, 'Perez')

    def test_user_can_update_own_basic_fields(self):
        """Un usuario puede editar sus propios campos basicos."""
        UserService.update_user(
            user=self.viewer,
            data={'first_name': 'Maria', 'last_name': 'Garcia'},
            updated_by=self.viewer,
        )
        self.viewer.refresh_from_db()
        self.assertEqual(self.viewer.first_name, 'Maria')
        self.assertEqual(self.viewer.last_name, 'Garcia')

    def test_user_cannot_change_own_role(self):
        """Un usuario no admin no puede cambiar su propio rol."""
        UserService.update_user(
            user=self.viewer,
            data={'role': ROLE_ADMIN},
            updated_by=self.viewer,
        )
        self.viewer.refresh_from_db()
        # El campo 'role' no esta en self_editable_fields, no se modifica
        self.assertEqual(self.viewer.role, ROLE_VIEWER)

    def test_non_admin_cannot_update_other_user(self):
        """Un usuario no admin no puede editar a otro usuario."""
        other = User.objects.create_user(
            email='other@example.com',
            username='other',
            password='otherpass123!',
        )
        with self.assertRaises(PermissionDenied):
            UserService.update_user(
                user=other,
                data={'first_name': 'Hacker'},
                updated_by=self.viewer,
            )


class UserServiceDeactivateTests(TestCase):
    """Tests de activacion/desactivacion de usuarios."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            username='admin',
            password='adminpass12345',
        )
        self.viewer = User.objects.create_user(
            email='viewer@example.com',
            username='viewer',
            password='viewerpass123!',
        )

    def test_admin_can_deactivate_user(self):
        """Un admin puede desactivar la cuenta de un usuario."""
        UserService.deactivate_user(
            user=self.viewer,
            deactivated_by=self.admin,
            reason='Prueba de desactivacion',
        )
        self.viewer.refresh_from_db()
        self.assertFalse(self.viewer.is_active)

    def test_admin_cannot_self_deactivate(self):
        """Un admin no puede desactivar su propia cuenta."""
        with self.assertRaises(PermissionDenied):
            UserService.deactivate_user(
                user=self.admin,
                deactivated_by=self.admin,
            )

    def test_non_admin_cannot_deactivate(self):
        """Un usuario no admin no puede desactivar a otro."""
        with self.assertRaises(PermissionDenied):
            UserService.deactivate_user(
                user=self.admin,
                deactivated_by=self.viewer,
            )

    def test_admin_can_reactivate_user(self):
        """Un admin puede reactivar un usuario desactivado."""
        self.viewer.is_active = False
        self.viewer.save()

        UserService.activate_user(
            user=self.viewer,
            activated_by=self.admin,
        )
        self.viewer.refresh_from_db()
        self.assertTrue(self.viewer.is_active)


class UserServiceRoleChangeTests(TestCase):
    """Tests de cambio de roles via UserService."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email='admin@example.com',
            username='admin',
            password='adminpass12345',
        )
        self.viewer = User.objects.create_user(
            email='viewer@example.com',
            username='viewer',
            password='viewerpass123!',
            role=ROLE_VIEWER,
        )

    def test_admin_can_change_role(self):
        """Un admin puede cambiar el rol de un usuario."""
        UserService.change_user_role(
            user=self.viewer,
            new_role=ROLE_DATA_MANAGER,
            changed_by=self.admin,
        )
        self.viewer.refresh_from_db()
        self.assertEqual(self.viewer.role, ROLE_DATA_MANAGER)

    def test_invalid_role_raises_error(self):
        """Un rol invalido debe lanzar ValidationError."""
        with self.assertRaises(ValidationError):
            UserService.change_user_role(
                user=self.viewer,
                new_role='invalid_role',
                changed_by=self.admin,
            )

    def test_non_admin_cannot_change_role(self):
        """Un usuario no admin no puede cambiar roles."""
        with self.assertRaises(PermissionDenied):
            UserService.change_user_role(
                user=self.viewer,
                new_role=ROLE_ADMIN,
                changed_by=self.viewer,
            )


class UserServicePasswordChangeTests(TestCase):
    """Tests de cambio de contrasena via UserService."""

    def setUp(self):
        self.user = User.objects.create_user(
            email='user@example.com',
            username='testuser',
            password='oldpassword123!',
        )

    def test_change_password_success(self):
        """Cambio de contrasena exitoso con contrasena actual correcta."""
        UserService.change_password(
            user=self.user,
            old_password='oldpassword123!',
            new_password='newsecurepass456!',
        )
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newsecurepass456!'))
        self.assertIsNotNone(self.user.last_password_change)

    def test_change_password_wrong_current(self):
        """Contrasena actual incorrecta debe lanzar ValidationError."""
        with self.assertRaises(ValidationError):
            UserService.change_password(
                user=self.user,
                old_password='wrongpassword',
                new_password='newsecurepass456!',
            )
