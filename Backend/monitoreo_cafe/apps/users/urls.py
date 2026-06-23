"""
Configuracion de URLs del modulo de usuarios.

Define las rutas de autenticacion y gestion de usuarios.
"""

from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'users'

urlpatterns = [
    # Autenticacion
    path(
        'login/',
        auth_views.LoginView.as_view(
            template_name='users/login.html',
        ),
        name='login',
    ),
    path(
        'logout/',
        auth_views.LogoutView.as_view(),
        name='logout',
    ),
    path(
        'register/',
        views.UserRegisterView.as_view(),
        name='register',
    ),

    path(
        'password-change/',
        views.UserPasswordChangeView.as_view(),
        name='password_change',
    ),
    # Administracion y perfil de usuario
    path(
        'dashboard/',
        views.UserDashboardView.as_view(),
        name='dashboard',
    ),
    path(
        'list/',
        views.UserListView.as_view(),
        name='user_list',
    ),
    path(
        'create/',
        views.UserCreateView.as_view(),
        name='user_create',
    ),
    path(
        '<int:pk>/update/',
        views.UserUpdateView.as_view(),
        name='user_update',
    ),
    path(
        '<int:pk>/toggle-active/',
        views.UserToggleActiveView.as_view(),
        name='user_toggle_active',
    ),
]

