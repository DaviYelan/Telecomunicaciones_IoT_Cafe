"""
Tests unitarios para el modelo User y el UserManager.
"""

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

from apps.users.constants import (
    ROLE_ADMIN,
    ROLE_DATA_MANAGER,
    ROLE_VIEWER,
)

User = get_user_model()


class UserManagerTests(TestCase):
    """Tests del manager personalizado UserManager."""

    def test_create_user_basic(self):
        """Crear un usuario con los campos minimos requeridos."""
        user = User.objects.create_user(
            email='test@example.com',
            username='testuser',
            password='securepassword123',
        )
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.username, 'testuser')
        self.assertTrue(user.check_password('securepassword123'))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertEqual(user.role, ROLE_VIEWER)

    def test_create_user_email_normalization(self):
        """El email se normaliza automaticamente (dominio en minusculas)."""
        user = User.objects.create_user(
            email='test@EXAMPLE.COM',
            username='testuser',
            password='securepassword123',
        )
        self.assertEqual(user.email, 'test@example.com')

    def test_create_user_without_email_raises_error(self):
        """Crear un usuario sin email debe lanzar ValueError."""
        with self.assertRaises(ValueError):
            User.objects.create_user(
                email='',
                username='testuser',
                password='securepassword123',
            )

    def test_create_user_without_username_raises_error(self):
        """Crear un usuario sin username debe lanzar ValueError."""
        with self.assertRaises(ValueError):
            User.objects.create_user(
                email='test@example.com',
                username='',
                password='securepassword123',
            )

    def test_create_superuser(self):
        """Crear un superusuario con todos los privilegios."""
        admin = User.objects.create_superuser(
            email='admin@example.com',
            username='adminuser',
            password='supersecure123',
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.role, ROLE_ADMIN)

    def test_create_superuser_without_is_staff_raises_error(self):
        """Superusuario con is_staff=False debe lanzar ValueError."""
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email='admin@example.com',
                username='adminuser',
                password='supersecure123',
                is_staff=False,
            )

    def test_create_superuser_without_is_superuser_raises_error(self):
        """Superusuario con is_superuser=False debe lanzar ValueError."""
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email='admin@example.com',
                username='adminuser',
                password='supersecure123',
                is_superuser=False,
            )

    def test_duplicate_email_raises_error(self):
        """Dos usuarios con el mismo email deben lanzar IntegrityError."""
        User.objects.create_user(
            email='dup@example.com',
            username='user1',
            password='securepassword123',
        )
        with self.assertRaises(IntegrityError):
            User.objects.create_user(
                email='dup@example.com',
                username='user2',
                password='securepassword123',
            )


class UserModelTests(TestCase):
    """Tests del modelo User y sus metodos."""

    def setUp(self):
        """Crea usuarios de prueba con cada rol."""
        self.viewer = User.objects.create_user(
            email='viewer@example.com',
            username='viewer',
            password='testpass12345',
            role=ROLE_VIEWER,
        )
        self.data_manager = User.objects.create_user(
            email='manager@example.com',
            username='manager',
            password='testpass12345',
            role=ROLE_DATA_MANAGER,
        )
        self.admin = User.objects.create_user(
            email='admin@example.com',
            username='admin',
            password='testpass12345',
            role=ROLE_ADMIN,
        )

    def test_str_returns_email(self):
        """__str__ debe retornar el email del usuario."""
        self.assertEqual(str(self.viewer), 'viewer@example.com')

    def test_is_viewer(self):
        """Verificar metodo is_viewer para cada rol."""
        self.assertTrue(self.viewer.is_viewer())
        self.assertFalse(self.data_manager.is_viewer())
        self.assertFalse(self.admin.is_viewer())

    def test_is_data_manager(self):
        """Verificar metodo is_data_manager para cada rol."""
        self.assertFalse(self.viewer.is_data_manager())
        self.assertTrue(self.data_manager.is_data_manager())
        self.assertFalse(self.admin.is_data_manager())

    def test_is_admin_role(self):
        """Verificar metodo is_admin_role para cada rol."""
        self.assertFalse(self.viewer.is_admin_role())
        self.assertFalse(self.data_manager.is_admin_role())
        self.assertTrue(self.admin.is_admin_role())

    def test_has_role_or_higher_viewer(self):
        """Todos los roles tienen nivel >= Viewer."""
        self.assertTrue(self.viewer.has_role_or_higher(ROLE_VIEWER))
        self.assertTrue(self.data_manager.has_role_or_higher(ROLE_VIEWER))
        self.assertTrue(self.admin.has_role_or_higher(ROLE_VIEWER))

    def test_has_role_or_higher_data_manager(self):
        """Solo Data Manager y Admin tienen nivel >= Data Manager."""
        self.assertFalse(self.viewer.has_role_or_higher(ROLE_DATA_MANAGER))
        self.assertTrue(self.data_manager.has_role_or_higher(ROLE_DATA_MANAGER))
        self.assertTrue(self.admin.has_role_or_higher(ROLE_DATA_MANAGER))

    def test_has_role_or_higher_admin(self):
        """Solo Admin tiene nivel >= Admin."""
        self.assertFalse(self.viewer.has_role_or_higher(ROLE_ADMIN))
        self.assertFalse(self.data_manager.has_role_or_higher(ROLE_ADMIN))
        self.assertTrue(self.admin.has_role_or_higher(ROLE_ADMIN))

    def test_get_full_name_with_names(self):
        """get_full_name retorna first + last name si estan definidos."""
        self.viewer.first_name = 'Juan'
        self.viewer.last_name = 'Perez'
        self.viewer.save()
        self.assertEqual(self.viewer.get_full_name(), 'Juan Perez')

    def test_get_full_name_without_names(self):
        """get_full_name retorna username si no hay nombres definidos."""
        self.assertEqual(self.viewer.get_full_name(), 'viewer')

    def test_get_role_display_name(self):
        """get_role_display_name retorna el nombre legible del rol."""
        self.assertEqual(
            self.viewer.get_role_display_name(),
            'Usuario Lector',
        )
        self.assertEqual(
            self.data_manager.get_role_display_name(),
            'Gestor de Datos',
        )
        self.assertEqual(
            self.admin.get_role_display_name(),
            'Administrador del Sistema',
        )

    def test_mark_password_changed(self):
        """mark_password_changed registra la fecha del cambio."""
        self.assertIsNone(self.viewer.last_password_change)
        self.viewer.mark_password_changed()
        self.viewer.refresh_from_db()
        self.assertIsNotNone(self.viewer.last_password_change)

    def test_default_role_is_viewer(self):
        """El rol por defecto al crear un usuario es Viewer."""
        user = User.objects.create_user(
            email='new@example.com',
            username='newuser',
            password='testpass12345',
        )
        self.assertEqual(user.role, ROLE_VIEWER)

    def test_created_by_relationship(self):
        """Un usuario puede registrar quien lo creo."""
        new_user = User.objects.create_user(
            email='created@example.com',
            username='createduser',
            password='testpass12345',
            created_by=self.admin,
        )
        self.assertEqual(new_user.created_by, self.admin)
        self.assertIn(new_user, self.admin.created_users.all())

    def test_first_name_last_name(self):
        """first_name y last_name se almacenan correctamente."""
        user = User.objects.create_user(
            email='names@example.com',
            username='namesuser',
            password='testpass12345',
            first_name='Maria',
            last_name='Lopez',
        )
        self.assertEqual(user.first_name, 'Maria')
        self.assertEqual(user.last_name, 'Lopez')
        self.assertEqual(user.get_full_name(), 'Maria Lopez')

