from django.contrib import messages
from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    FormView,
    ListView,
    TemplateView,
    UpdateView,
    View,
)

from .forms import (
    AdminUserUpdateForm,
    CustomUserCreationForm,
    PasswordChangeForm,
    UserProfileUpdateForm,
    UserRegisterForm,
)
from .mixins import AdminRequiredMixin
from .models import User
from .services import UserService


class UserRegisterView(FormView):
    """Vista para el registro publico de usuarios con rol Viewer."""

    template_name = 'users/register.html'
    form_class = UserRegisterForm
    success_url = reverse_lazy('users:dashboard')

    def form_valid(self, form):
        data = {
            'email': form.cleaned_data.get('email'),
            'username': form.cleaned_data.get('username'),
            'first_name': form.cleaned_data.get('first_name', ''),
            'last_name': form.cleaned_data.get('last_name', ''),
            'password': form.cleaned_data.get('password1'),
        }
        try:
            user = UserService.create_user(data, created_by=None)
            login(self.request, user)
            messages.success(self.request, 'Registro completado exitosamente.')
        except (ValidationError, PermissionDenied) as e:
            if hasattr(e, 'message_dict') and isinstance(e.message_dict, dict):
                for field, errors in e.message_dict.items():
                    form.add_error(field, errors)
            else:
                form.add_error(None, str(e))
            return self.form_invalid(form)
        return super().form_valid(form)


class UserDashboardView(LoginRequiredMixin, TemplateView):
    """Vista para el panel de control del usuario autenticado."""

    template_name = 'users/dashboard.html'


class UserListView(AdminRequiredMixin, ListView):
    """Vista para listar todos los usuarios registrados (solo admin)."""

    model = User
    template_name = 'users/user_list.html'
    context_object_name = 'users'
    paginate_by = 10


class UserCreateView(AdminRequiredMixin, FormView):
    """Vista para registrar nuevos usuarios por parte del administrador."""

    template_name = 'users/user_form.html'
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('users:user_list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Crear Usuario'
        context['button_text'] = 'Crear'
        return context

    def form_valid(self, form):
        data = {
            'email': form.cleaned_data.get('email'),
            'username': form.cleaned_data.get('username'),
            'first_name': form.cleaned_data.get('first_name', ''),
            'last_name': form.cleaned_data.get('last_name', ''),
            'role': form.cleaned_data.get('role'),
            'password': form.cleaned_data.get('password1'),
        }
        try:
            UserService.create_user(data, created_by=self.request.user)
            messages.success(self.request, 'Usuario creado exitosamente.')
        except (ValidationError, PermissionDenied) as e:
            if hasattr(e, 'message_dict') and isinstance(e.message_dict, dict):
                for field, errors in e.message_dict.items():
                    form.add_error(field, errors)
            else:
                form.add_error(None, str(e))
            return self.form_invalid(form)
        return super().form_valid(form)


class UserUpdateView(LoginRequiredMixin, UpdateView):
    """Vista para actualizar los datos de perfil de usuario."""

    model = User
    template_name = 'users/user_form.html'
    success_url = reverse_lazy('users:dashboard')

    def get_success_url(self):
        if self.request.user.has_role_or_higher('admin'):
            return reverse_lazy('users:user_list')
        return reverse_lazy('users:dashboard')

    def dispatch(self, request, *args, **kwargs):
        obj = self.get_object()
        if obj.pk != request.user.pk and not request.user.has_role_or_higher('admin'):
            raise PermissionDenied('No tiene permisos para editar este perfil.')
        return super().dispatch(request, *args, **kwargs)

    def get_form_class(self):
        if self.request.user.has_role_or_higher('admin'):
            return AdminUserUpdateForm
        return UserProfileUpdateForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Editar Usuario'
        context['button_text'] = 'Actualizar'
        return context

    def form_valid(self, form):
        user = self.get_object()
        data = form.cleaned_data
        try:
            UserService.update_user(user, data, updated_by=self.request.user)
            messages.success(self.request, 'Usuario actualizado exitosamente.')
        except PermissionDenied as e:
            form.add_error(None, str(e))
            return self.form_invalid(form)
        return redirect(self.get_success_url())


class UserToggleActiveView(AdminRequiredMixin, View):
    """Vista para activar o desactivar usuarios (solo admin)."""

    def post(self, request, pk, *args, **kwargs):
        user = get_object_or_404(User, pk=pk)
        try:
            if user.is_active:
                UserService.deactivate_user(
                    user,
                    deactivated_by=request.user,
                    reason='Desactivado desde el panel administrativo.',
                )
                messages.warning(self.request, f'Usuario {user.email} desactivado.')
            else:
                UserService.activate_user(user, activated_by=request.user)
                messages.success(self.request, f'Usuario {user.email} activado.')
        except PermissionDenied as e:
            messages.error(self.request, str(e))
        return redirect('users:user_list')


class UserPasswordChangeView(LoginRequiredMixin, FormView):
    """Vista para cambiar la contraseña del usuario logueado."""

    template_name = 'users/password_change.html'
    form_class = PasswordChangeForm
    success_url = reverse_lazy('users:dashboard')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.save()
        update_session_auth_hash(self.request, self.request.user)
        messages.success(self.request, 'Contraseña cambiada exitosamente.')
        return super().form_valid(form)
