"""
Formularios del modulo de usuarios.

Proporciona formularios de creacion y edicion de usuarios compatibles
con Django Admin y reutilizables en vistas personalizadas.
"""

from django import forms
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.password_validation import validate_password

from .models import User


class CustomUserCreationForm(UserCreationForm):
    """
    Formulario de creacion de usuarios con campos adicionales.

    Extiende UserCreationForm para incluir email (obligatorio) y rol.
    """

    class Meta:
        model = User
        fields = (
            'email',
            'username',
            'first_name',
            'last_name',
            'role',
        )


class CustomUserChangeForm(UserChangeForm):
    """
    Formulario de edicion de usuarios.

    Extiende UserChangeForm para incluir los campos de rol
    definidos en el modelo personalizado.
    """

    class Meta:
        model = User
        fields = '__all__'


class PasswordChangeForm(forms.Form):
    """
    Formulario para cambio de contrasena con validacion completa.

    Verifica la contrasena actual, aplica los validadores de Django
    y confirma que las nuevas contrasenas coincidan.
    """

    old_password = forms.CharField(
        label='Contrasena actual',
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )
    new_password1 = forms.CharField(
        label='Nueva contrasena',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
        help_text='La contrasena debe tener al menos 10 caracteres.',
    )
    new_password2 = forms.CharField(
        label='Confirmar nueva contrasena',
        widget=forms.PasswordInput(attrs={'autocomplete': 'new-password'}),
    )

    def __init__(self, user, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        """Verifica que la contrasena actual sea correcta."""
        old_password = self.cleaned_data.get('old_password')
        if not self.user.check_password(old_password):
            raise forms.ValidationError(
                'La contrasena actual es incorrecta.'
            )
        return old_password

    def clean_new_password1(self):
        """Aplica los validadores de contrasena de Django."""
        password = self.cleaned_data.get('new_password1')
        validate_password(password, self.user)
        return password

    def clean(self):
        """Verifica que las nuevas contrasenas coincidan."""
        cleaned_data = super().clean()
        password1 = cleaned_data.get('new_password1')
        password2 = cleaned_data.get('new_password2')
        if password1 and password2 and password1 != password2:
            self.add_error(
                'new_password2',
                'Las contrasenas no coinciden.',
            )
        return cleaned_data

    def save(self):
        """Aplica la nueva contrasena y registra el cambio."""
        password = self.cleaned_data['new_password1']
        self.user.set_password(password)
        self.user.mark_password_changed()
        return self.user


class UserProfileUpdateForm(forms.ModelForm):
    """Formulario para que un usuario actualice su propio perfil."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name')


class AdminUserUpdateForm(forms.ModelForm):
    """Formulario para que un administrador edite los datos de cualquier usuario."""

    class Meta:
        model = User
        fields = (
            'email',
            'username',
            'first_name',
            'last_name',
            'role',
            'is_active',
        )


class UserRegisterForm(UserCreationForm):
    """Formulario para el autoregistro de usuarios de forma publica."""

    class Meta:
        model = User
        fields = (
            'email',
            'username',
            'first_name',
            'last_name',
        )


