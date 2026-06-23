"""
Configuracion de Django Admin para el modulo de usuarios.

Proporciona una interfaz administrativa completa para la gestion de usuarios,
con fieldsets organizados por secciones, filtros y busqueda avanzada.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from .forms import CustomUserChangeForm, CustomUserCreationForm
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Configuracion administrativa personalizada para el modelo User.

    Organiza los campos en secciones logicas y restringe campos sensibles.
    """

    form = CustomUserChangeForm
    add_form = CustomUserCreationForm

    # ------------------------------------------------------------------
    # Vista de lista
    # ------------------------------------------------------------------
    list_display = (
        'email',
        'username',
        'get_full_name',
        'role',
        'is_active',
        'date_joined',
    )
    list_filter = (
        'role',
        'is_active',
        'is_staff',
        'date_joined',
    )
    search_fields = (
        'email',
        'username',
        'first_name',
        'last_name',
    )
    ordering = ('-date_joined',)
    list_per_page = 25

    # ------------------------------------------------------------------
    # Vista de detalle (edicion)
    # ------------------------------------------------------------------
    fieldsets = (
        (None, {
            'fields': ('email', 'username', 'password'),
        }),
        (_('Informacion personal'), {
            'fields': (
                'first_name',
                'last_name',
            ),
        }),
        (_('Rol y permisos'), {
            'fields': (
                'role',
                'is_active',
                'is_staff',
                'is_superuser',
                'groups',
                'user_permissions',
            ),
        }),
        (_('Trazabilidad'), {
            'fields': (
                'created_by',
                'last_password_change',
                'last_login',
                'date_joined',
            ),
            'classes': ('collapse',),
        }),
    )

    readonly_fields = (
        'last_login',
        'date_joined',
        'last_password_change',
    )

    # ------------------------------------------------------------------
    # Formulario de creacion
    # ------------------------------------------------------------------
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': (
                'email',
                'username',
                'first_name',
                'last_name',
                'password1',
                'password2',
                'role',
            ),
        }),
    )

    # ------------------------------------------------------------------
    # Filtros y acciones
    # ------------------------------------------------------------------
    filter_horizontal = (
        'groups',
        'user_permissions',
    )

    def get_full_name(self, obj):
        """Columna con el nombre completo del usuario."""
        return obj.get_full_name()

    get_full_name.short_description = 'Nombre completo'

    def save_model(self, request, obj, form, change):
        """
        Al crear un usuario desde el admin, registra quien lo creo.
        """
        if not change and not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def save_related(self, request, form, formsets, change):
        """
        Asegura que el grupo correspondiente al rol del usuario se asigne
        correctamente, incluso despues de procesar el formulario ManyToMany (groups) del admin.
        """
        super().save_related(request, form, formsets, change)

        user = form.instance
        from django.contrib.auth.models import Group
        from .constants import ROLE_ADMIN, ROLE_DATA_MANAGER, ROLE_VIEWER

        role_to_group = {
            ROLE_VIEWER: 'Viewer',
            ROLE_DATA_MANAGER: 'Data Manager',
            ROLE_ADMIN: 'Admin',
        }

        group_name = role_to_group.get(user.role)
        if group_name:
            try:
                target_group = Group.objects.get(name=group_name)
                managed_groups = list(role_to_group.values())

                # Asignar el grupo correcto si no lo tiene asignado
                if target_group not in user.groups.all():
                    user.groups.add(target_group)

                # Remover de otros grupos de roles administrados
                groups_to_remove = [
                    g for g in user.groups.all()
                    if g.name in managed_groups and g.name != group_name
                ]
                if groups_to_remove:
                    user.groups.remove(*groups_to_remove)
            except Group.DoesNotExist:
                pass

