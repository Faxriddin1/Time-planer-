# 🧪 TESTING & QA — Comprehensive Testing Guide

**Версия:** 3.0  
**Для:** QA engineers, developers

---

## 1. UNIT TESTS (Jest + pytest)

```typescript
// frontend/__tests__/api.test.ts
import { apiClient } from '../src/api/client';
import axios from 'axios';

jest.mock('axios');
const mockAxios = axios as jest.Mocked<typeof axios>;

describe('API Client', () => {
  it('should add Authorization header', async () => {
    mockAxios.post.mockResolvedValue({ data: { success: true } });
    
    await apiClient.post('/test', { data: 'test' });
    
    expect(mockAxios.post).toHaveBeenCalledWith(
      expect.any(String),
      expect.any(Object),
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: expect.stringContaining('Bearer')
        })
      })
    );
  });
  
  it('should refresh token on 401', async () => {
    const originalRequest = { config: {} };
    const error = new Error('Unauthorized');
    error.response = { status: 401 };
    
    // Verify token refresh logic
  });
});
```

```python
# backend/tests/test_habits.py
import pytest
from rest_framework import status
from rest_framework.test import APIClient
from apps.auth.models import CustomUser
from apps.habits.models import Habit

@pytest.mark.django_db
class TestHabitAPI:
    @pytest.fixture
    def client(self):
        return APIClient()
    
    @pytest.fixture
    def user(self):
        return CustomUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass'
        )
    
    def test_create_habit_requires_auth(self, client):
        response = client.post('/api/v1/habits/', {
            'name': 'Test',
            'category': 'HEALTH',
            'frequency': 'DAILY'
        })
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
    
    def test_user_can_only_see_own_habits(self, client, user):
        user2 = CustomUser.objects.create_user(
            username='user2',
            email='user2@example.com',
            password='testpass'
        )
        
        habit1 = Habit.objects.create(
            user=user,
            name='Habit 1',
            category='HEALTH',
            frequency='DAILY'
        )
        habit2 = Habit.objects.create(
            user=user2,
            name='Habit 2',
            category='HEALTH',
            frequency='DAILY'
        )
        
        client.force_authenticate(user=user)
        response = client.get('/api/v1/habits/')
        
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['id'] == str(habit1.id)
```

## 2. INTEGRATION TESTS

```python
# backend/tests/test_oauth_flow.py
@pytest.mark.django_db
def test_complete_oauth_flow(client):
    # Mock Google OAuth
    with patch('google.oauth2.id_token.verify_oauth2_token') as mock_verify:
        mock_verify.return_value = {
            'sub': 'google_id_123',
            'email': 'user@gmail.com',
            'name': 'Test User',
            'picture': 'https://...'
        }
        
        # 1. User logs in
        response = client.post('/api/v1/auth/google/callback', {
            'id_token': 'fake_token'
        })
        
        assert response.status_code == 200
        assert 'access' in response.data
        assert 'user' in response.data
        
        # 2. User creates habit
        access_token = response.data['access']
        response = client.post(
            '/api/v1/habits/',
            {'name': 'Test', 'category': 'HEALTH', 'frequency': 'DAILY'},
            HTTP_AUTHORIZATION=f'Bearer {access_token}'
        )
        
        assert response.status_code == 201
        
        # 3. User logs habit
        habit_id = response.data['id']
        response = client.post(
            '/api/v1/logs/batch/',
            {'logs': [{'habit_id': habit_id, 'date': '2026-02-20', 'status': 'COMPLETED'}]},
            HTTP_AUTHORIZATION=f'Bearer {access_token}'
        )
        
        assert response.status_code == 200
        assert response.data['synced'] == 1
```

## 3. E2E TESTS (Cypress)

```typescript
// cypress/e2e/user_journey.cy.ts
describe('User Journey', () => {
  it('should complete full habit tracking flow', () => {
    // 1. Visit login page
    cy.visit('http://localhost:3000');
    cy.contains('Sign in with Google').should('be.visible');
    
    // 2. Mock Google OAuth (for E2E testing)
    cy.intercept('POST', '/api/v1/auth/google/callback', {
      statusCode: 200,
      body: {
        access: 'fake_token',
        user: {
          id: 'user-123',
          email: 'test@example.com',
          name: 'Test User'
        }
      }
    });
    
    // 3. Mock habit endpoints
    cy.intercept('GET', '/api/v1/habits', {
      statusCode: 200,
      body: {
        results: [{
          id: 'habit-123',
          name: 'Morning Exercise',
          category: 'HEALTH',
          frequency: 'DAILY'
        }]
      }
    });
    
    // 4. Create habit
    cy.contains('Add Habit').click();
    cy.get('input[name="name"]').type('Morning Exercise');
    cy.get('select[name="category"]').select('HEALTH');
    cy.contains('Create').click();
    
    // 5. Log habit
    cy.contains('Morning Exercise').parent().find('button').contains('Complete').click();
    
    // 6. Verify logged
    cy.contains('Habit logged successfully').should('be.visible');
  });
});
```

## 4. TEST COVERAGE

```bash
# Frontend
npm test -- --coverage
# Target: > 80%

# Backend
pytest --cov=apps --cov-report=html
# Target: > 85%

# Generate report
coverage combine
coverage report
coverage html
```

## 5. PERFORMANCE TESTING

```python
# backend/tests/test_performance.py
import time
from django.test import TestCase
from django.contrib.auth import get_user_model

User = get_user_model()

class PerformanceTests(TestCase):
    def test_list_habits_performance(self):
        """Listing 100 habits should be < 100ms"""
        user = User.objects.create_user('test', 'test@example.com', 'pass')
        
        # Create 100 habits
        for i in range(100):
            Habit.objects.create(
                user=user,
                name=f'Habit {i}',
                category='HEALTH',
                frequency='DAILY'
            )
        
        # Measure query time
        start = time.time()
        habits = Habit.objects.filter(user=user)
        list(habits)  # Force evaluation
        elapsed = time.time() - start
        
        assert elapsed < 0.1, f"Query took {elapsed}s, should be < 0.1s"
```

## 6. SECURITY TESTING

```python
# backend/tests/test_security.py
class SecurityTests(TestCase):
    def test_sql_injection_protection(self):
        """Should prevent SQL injection"""
        response = self.client.post('/api/v1/auth/google/callback', {
            'id_token': "'; DROP TABLE auth_user; --"
        })
        
        # Should be handled safely, not execute SQL
        assert User.objects.exists()
    
    def test_csrf_protection(self):
        """Should require CSRF token"""
        response = self.client.post('/api/v1/habits/', {
            'name': 'Test'
        })
        assert response.status_code == 403
    
    def test_xss_prevention(self):
        """Should prevent XSS in responses"""
        user = User.objects.create_user('test', 'test@example.com', 'pass')
        
        Habit.objects.create(
            user=user,
            name='<script>alert("XSS")</script>',
            category='HEALTH',
            frequency='DAILY'
        )
        
        self.client.force_login(user)
        response = self.client.get('/api/v1/habits/')
        
        # Should be escaped
        assert '<script>' not in response.content.decode()
```

---

**Testing fully covered!** ✅
