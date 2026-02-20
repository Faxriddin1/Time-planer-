from rest_framework import serializers
from .models import Habit, HabitLog, Chapter, CustomUser

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'email', 'first_name', 'last_name', 'google_picture', 'timezone', 'language']
        read_only_fields = ['id', 'email', 'google_picture']

class HabitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Habit
        fields = '__all__'
        read_only_fields = ['id', 'user', 'created_at', 'archived_at']
        
    def validate(self, attrs):
        user = self.context['request'].user
        name = attrs.get('name')
        
        # if creating, check for duplicate name
        if not self.instance:
            if Habit.objects.filter(user=user, name=name).exists():
                raise serializers.ValidationError({"name": "You already have a habit with this name."})
        return attrs

class HabitLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = HabitLog
        fields = '__all__'
        read_only_fields = ['id', 'logged_at', 'created_at', 'updated_at']

class HabitLogBatchSerializer(serializers.Serializer):
    logs = serializers.ListField(
        child=serializers.DictField()
    )

class ChapterSerializer(serializers.ModelSerializer):
    habits = HabitSerializer(many=True, read_only=True)
    habit_ids = serializers.PrimaryKeyRelatedField(
        queryset=Habit.objects.all(), source='habits', many=True, write_only=True, required=False
    )
    
    class Meta:
        model = Chapter
        fields = '__all__'
        read_only_fields = ['id', 'user', 'completed_at', 'created_at']
