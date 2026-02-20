from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.timezone import now
import uuid

class CustomUser(AbstractUser):
    """Extended Django User with OAuth fields"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    google_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    google_email = models.EmailField(unique=True, null=True, blank=True)
    google_picture = models.URLField(null=True, blank=True)
    
    timezone = models.CharField(max_length=50, default='UTC')
    language = models.CharField(max_length=10, default='en')
    
    data_processing_consent = models.BooleanField(default=False)
    marketing_consent = models.BooleanField(default=False)
    
    # Removing created_at to avoid clashing with auth_user or we can keep it as is
    # AbstractUser doesn't have created_at, but we'll add it
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']

class Habit(models.Model):
    CATEGORY_CHOICES = [
        ('HEALTH', 'Health'),
        ('WORK', 'Work'),
        ('PERSONAL', 'Personal'),
        ('CREATIVE', 'Creative'),
        ('RELATIONSHIPS', 'Relationships'),
        ('FINANCE', 'Finance'),
        ('SPIRITUAL', 'Spiritual'),
    ]
    
    FREQUENCY_CHOICES = [
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='habits')
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    frequency = models.CharField(max_length=10, choices=FREQUENCY_CHOICES)
    
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=10)
    color = models.CharField(max_length=7, default='#4F46E5')
    
    difficulty_level = models.IntegerField(default=2, choices=[(1, 'Easy'), (2, 'Medium'), (3, 'Hard')])
    is_negative_habit = models.BooleanField(default=False)
    
    trigger_time = models.TimeField(null=True, blank=True)
    trigger_type = models.CharField(max_length=20, null=True, blank=True)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    archived_at = models.DateTimeField(null=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_active']),
        ]
        unique_together = [('user', 'name')]


class HabitLog(models.Model):
    STATUS_CHOICES = [
        ('COMPLETED', 'Completed'),
        ('SKIPPED', 'Skipped'),
        ('PARTIAL', 'Partial'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    habit = models.ForeignKey(Habit, on_delete=models.CASCADE, related_name='logs')
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    value = models.IntegerField(null=True, blank=True)
    
    energy_level = models.IntegerField(null=True, blank=True, choices=[(i, str(i)) for i in range(1, 6)])
    notes = models.TextField(null=True, blank=True)
    
    logged_at = models.DateTimeField(auto_now_add=True)
    offline_synced = models.BooleanField(default=False)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-date']
        indexes = [
            models.Index(fields=['habit', '-date']),
        ]
        unique_together = [('habit', 'date')]


class Chapter(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'),
        ('ABANDONED', 'Abandoned'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='chapters')
    month = models.CharField(max_length=7)  # "2026-02"
    
    title = models.CharField(max_length=200)
    description = models.TextField(null=True, blank=True)
    category = models.CharField(max_length=20, choices=Habit.CATEGORY_CHOICES)
    
    habits = models.ManyToManyField(Habit, related_name='chapters')
    target_completion_rate = models.DecimalField(max_digits=3, decimal_places=2, default=0.75)
    
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ACTIVE')
    completed_at = models.DateTimeField(null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-month']
        unique_together = [('user', 'month')]


class AuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='audit_logs')
    action = models.CharField(max_length=50)  # LOGIN, CREATE_HABIT, DELETE_DATA
    resource_type = models.CharField(max_length=50, null=True)
    resource_id = models.CharField(max_length=36, null=True)
    
    status = models.CharField(max_length=20, choices=[('SUCCESS', 'Success'), ('FAILURE', 'Failure')])
    details = models.JSONField(null=True)
    
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', '-timestamp']),
            models.Index(fields=['action', '-timestamp']),
        ]
