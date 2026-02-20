from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from .models import Habit, HabitLog, Chapter
from .serializers import HabitSerializer, HabitLogSerializer, ChapterSerializer, HabitLogBatchSerializer
from django.utils.timezone import now

class HabitViewSet(viewsets.ModelViewSet):
    serializer_class = HabitSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        category = self.request.query_params.get('category')
        is_active = self.request.query_params.get('is_active')
        
        queryset = Habit.objects.filter(user=self.request.user)
        
        if category:
            queryset = queryset.filter(category=category)
        if is_active is not None:
            is_active_bool = is_active.lower() == 'true'
            queryset = queryset.filter(is_active=is_active_bool)
            
        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def destroy(self, request, *args, **kwargs):
        # Soft delete
        habit = self.get_object()
        habit.is_active = False
        habit.archived_at = now()
        habit.save()
        return Response({'success': True, 'archived_at': habit.archived_at}, status=status.HTTP_200_OK)


class HabitLogViewSet(viewsets.ModelViewSet):
    serializer_class = HabitLogSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        habit_id = self.kwargs.get('habit_pk')
        if habit_id:
            return HabitLog.objects.filter(habit__user=self.request.user, habit_id=habit_id)
        return HabitLog.objects.filter(habit__user=self.request.user)
        
    @action(detail=False, methods=['post'], url_path='batch')
    def batch_sync(self, request, habit_pk=None):
        serializer = HabitLogBatchSerializer(data=request.data)
        if serializer.is_valid():
            logs_data = serializer.validated_data['logs']
            synced = 0
            failed = 0
            errors = []
            
            for log_data in logs_data:
                try:
                    habit_id = habit_pk or log_data.get('habit_id')
                    habit = Habit.objects.get(id=habit_id, user=request.user)
                    
                    log, created = HabitLog.objects.update_or_create(
                        habit=habit,
                        date=log_data.get('date'),
                        defaults={
                            'status': log_data.get('status'),
                            'value': log_data.get('value'),
                            'notes': log_data.get('notes'),
                            'energy_level': log_data.get('energy_level'),
                            'offline_synced': True
                        }
                    )
                    synced += 1
                except Exception as e:
                    failed += 1
                    errors.append(str(e))
                    
            return Response({
                'synced': synced,
                'failed': failed,
                'errors': errors
            })
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChapterViewSet(viewsets.ModelViewSet):
    serializer_class = ChapterSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Chapter.objects.filter(user=self.request.user)
        
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
