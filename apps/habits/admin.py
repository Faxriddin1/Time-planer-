from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Habit, HabitLog, Chapter, AuditLog

@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ('username', 'email', 'timezone', 'language')
    fieldsets = UserAdmin.fieldsets + (
        ('OAuth Info', {'fields': ('google_id', 'google_email', 'google_picture')}),
        ('Preferences', {'fields': ('timezone', 'language', 'data_processing_consent', 'marketing_consent')}),
    )

@admin.register(Habit)
class HabitAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'category', 'frequency', 'is_active')
    list_filter = ('category', 'frequency', 'is_active', 'is_negative_habit')
    search_fields = ('name', 'user__username', 'description')

@admin.register(HabitLog)
class HabitLogAdmin(admin.ModelAdmin):
    list_display = ('habit', 'date', 'status', 'value')
    list_filter = ('status', 'offline_synced')
    search_fields = ('habit__name', 'notes')

@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ('title', 'user', 'month', 'category', 'status')
    list_filter = ('month', 'category', 'status')
    search_fields = ('title', 'description', 'user__username')

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'status', 'timestamp', 'ip_address')
    list_filter = ('action', 'status', 'resource_type')
    search_fields = ('user__username', 'details')
