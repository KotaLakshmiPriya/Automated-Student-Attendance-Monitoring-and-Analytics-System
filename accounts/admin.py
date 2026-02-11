from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    model = User
    list_display = ('email', 'user_id_code', 'role', 'is_active', 'is_verified', 'has_face_data')
    list_filter = ('role', 'is_active', 'is_verified', 'has_face_data')
    ordering = ('email',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('user_id_code', 'role', 'profile_picture')}),
        ('Status', {'fields': ('is_active', 'is_verified', 'has_face_data', 'login_count')}),
        ('Permissions', {'fields': ('is_staff', 'is_superuser', 'groups', 'user_permissions')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password', 'role', 'user_id_code'),
        }),
    )
    search_fields = ('email', 'user_id_code')