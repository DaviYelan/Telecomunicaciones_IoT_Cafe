"""
Tests unitarios para signals de auditoria del modulo de usuarios.
"""

import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_login_failed
from django.test import RequestFactory, TestCase

User = get_user_model()


class UserSignalTests(TestCase):
    """Tests de signals de auditoria."""

    def setUp(self):
        self.factory = RequestFactory()

    def test_user_creation_logs_info(self):
        """La creacion de un usuario genera un log de nivel INFO."""
        with self.assertLogs('apps.users.audit', level='INFO') as log_cm:
            User.objects.create_user(
                email='signaltest@example.com',
                username='signaluser',
                password='testpass12345',
            )
        self.assertTrue(
            any('Nuevo usuario creado' in msg for msg in log_cm.output),
        )

    def test_failed_login_logs_warning(self):
        """Un intento de login fallido genera un log de nivel WARNING."""
        request = self.factory.post('/accounts/login/')
        request.META['REMOTE_ADDR'] = '192.168.1.100'
        request.META['HTTP_USER_AGENT'] = 'TestAgent/1.0'

        with self.assertLogs('apps.users.audit', level='WARNING') as log_cm:
            user_login_failed.send(
                sender=self.__class__,
                credentials={'email': 'fake@example.com'},
                request=request,
            )
        self.assertTrue(
            any('Intento de inicio de sesion fallido' in msg for msg in log_cm.output),
        )
        self.assertTrue(
            any('192.168.1.100' in msg for msg in log_cm.output),
        )


class UserGroupSyncTests(TestCase):
    """Tests para la sincronizacion automatica de roles y grupos de Django."""

    def setUp(self):
        from django.core.management import call_command
        # Ejecutar el comando para crear los grupos iniciales
        call_command('create_initial_roles')

    def test_group_assigned_on_creation(self):
        """Al crear un usuario se le asigna el grupo de Django correspondiente a su rol."""
        from apps.users.constants import ROLE_DATA_MANAGER
        user = User.objects.create_user(
            email='manager@example.com',
            username='manager',
            password='testpassword123',
            role=ROLE_DATA_MANAGER,
        )
        self.assertTrue(user.groups.filter(name='Data Manager').exists())
        self.assertFalse(user.groups.filter(name='Viewer').exists())

    def test_group_updated_on_role_change(self):
        """Al cambiar el rol, el usuario se transfiere al nuevo grupo y se remueve del anterior."""
        from apps.users.constants import ROLE_ADMIN, ROLE_VIEWER
        user = User.objects.create_user(
            email='user@example.com',
            username='user',
            password='testpassword123',
            role=ROLE_VIEWER,
        )
        self.assertTrue(user.groups.filter(name='Viewer').exists())

        # Cambiar el rol a Admin
        user.role = ROLE_ADMIN
        user.save()

        # Debe estar en el grupo Admin y no en el de Viewer
        self.assertTrue(user.groups.filter(name='Admin').exists())
        self.assertFalse(user.groups.filter(name='Viewer').exists())

    def test_sync_no_error_if_groups_do_not_exist(self):
        """Si los grupos de Django no estan creados, la creacion de usuario no falla."""
        from django.contrib.auth.models import Group
        # Eliminar todos los grupos para simular un estado vacio
        Group.objects.all().delete()

        from apps.users.constants import ROLE_VIEWER
        try:
            User.objects.create_user(
                email='no_groups@example.com',
                username='nogroups',
                password='testpassword123',
                role=ROLE_VIEWER,
            )
        except Exception as e:
            self.fail(f'La creacion del usuario fallo cuando los grupos no existen: {e}')

