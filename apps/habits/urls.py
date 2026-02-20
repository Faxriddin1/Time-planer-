from django.urls import path, include
from rest_framework_nested import routers
from .views import HabitViewSet, HabitLogViewSet, ChapterViewSet

router = routers.SimpleRouter()
router.register(r'habits', HabitViewSet, basename='habit')
router.register(r'chapters', ChapterViewSet, basename='chapter')

habits_router = routers.NestedSimpleRouter(router, r'habits', lookup='habit')
habits_router.register(r'logs', HabitLogViewSet, basename='habit-logs')

urlpatterns = [
    path('', include(router.urls)),
    path('', include(habits_router.urls)),
]
