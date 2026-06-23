"""
Comando de gestion: create_initial_roles

Crea los tres Grupos de Django (Viewer, Data Manager, Admin)
con permisos predeterminados. Idempotente: puede ejecutarse
multiples veces sin duplicar datos.

Uso:
    python manage.py create_initial_roles
    python manage.py create_initial_roles --create-admin
"""

import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand

from apps.users.constants import ROLE_ADMIN, ROLE_DATA_MANAGER, ROLE_VIEWER

User = get_user_model()


class Command(BaseCommand):
    help = 'Crea los grupos y permisos iniciales del sistema RBAC.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--create-admin',
            action='store_true',
            help=(
                'Crea un superusuario administrador inicial usando las '
                'variables de entorno DJANGO_ADMIN_EMAIL, DJANGO_ADMIN_USERNAME '
                'y DJANGO_ADMIN_PASSWORD.'
            ),
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE('Configurando roles y permisos...'))

        # Obtener permisos del modelo User
        user_ct = ContentType.objects.get_for_model(User)

        # -----------------------------------------------------------------
        # Permisos base disponibles para el modelo User:
        #   - view_user, add_user, change_user, delete_user
        # -----------------------------------------------------------------
        perm_view_user = Permission.objects.get(
            codename='view_user', content_type=user_ct,
        )
        perm_add_user = Permission.objects.get(
            codename='add_user', content_type=user_ct,
        )
        perm_change_user = Permission.objects.get(
            codename='change_user', content_type=user_ct,
        )
        perm_delete_user = Permission.objects.get(
            codename='delete_user', content_type=user_ct,
        )

        # -----------------------------------------------------------------
        # Grupo: Viewer (Usuario Lector)
        # -----------------------------------------------------------------
        viewer_group, created = Group.objects.get_or_create(name='Viewer')
        viewer_group.permissions.set([perm_view_user])
        status = 'creado' if created else 'ya existente'
        self.stdout.write(f'  Grupo "Viewer": {status}')

        # -----------------------------------------------------------------
        # Grupo: Data Manager (Gestor de Datos)
        # -----------------------------------------------------------------
        data_manager_group, created = Group.objects.get_or_create(
            name='Data Manager',
        )
        data_manager_group.permissions.set([perm_view_user])
        status = 'creado' if created else 'ya existente'
        self.stdout.write(f'  Grupo "Data Manager": {status}')

        # -----------------------------------------------------------------
        # Grupo: Admin (Administrador del Sistema)
        # -----------------------------------------------------------------
        admin_group, created = Group.objects.get_or_create(name='Admin')
        admin_group.permissions.set([
            perm_view_user,
            perm_add_user,
            perm_change_user,
            perm_delete_user,
        ])
        status = 'creado' if created else 'ya existente'
        self.stdout.write(f'  Grupo "Admin": {status}')

        self.stdout.write(self.style.SUCCESS(
            'Roles y permisos configurados correctamente.',
        ))

        # -----------------------------------------------------------------
        # Creacion opcional de superusuario admin
        # -----------------------------------------------------------------
        if options['create_admin']:
            self._create_admin_user()

    def _create_admin_user(self):
        """Crea un superusuario administrador a partir de variables de entorno."""
        email = os.environ.get('DJANGO_ADMIN_EMAIL')
        username = os.environ.get('DJANGO_ADMIN_USERNAME')
        password = os.environ.get('DJANGO_ADMIN_PASSWORD')

        if not all([email, username, password]):
            self.stdout.write(self.style.WARNING(
                'Variables de entorno para admin no configuradas. '
                'Se requieren: DJANGO_ADMIN_EMAIL, DJANGO_ADMIN_USERNAME, '
                'DJANGO_ADMIN_PASSWORD.'
            ))
            return

        if User.objects.filter(email=email).exists():
            self.stdout.write(self.style.WARNING(
                f'El usuario admin "{email}" ya existe. Omitiendo creacion.',
            ))
            return

        user = User.objects.create_superuser(
            email=email,
            username=username,
            password=password,
        )

        # Asignar al grupo Admin
        admin_group = Group.objects.get(name='Admin')
        user.groups.add(admin_group)

        self.stdout.write(self.style.SUCCESS(
            f'Superusuario admin creado: {email}',
        ))
