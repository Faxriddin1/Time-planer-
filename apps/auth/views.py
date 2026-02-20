import logging
from django.conf import settings
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from google.oauth2 import id_token
from google.auth.transport import requests

from apps.habits.models import CustomUser, AuditLog

logger = logging.getLogger(__name__)

def get_tokens_for_user(user):
    refresh = RefreshToken.for_user(user)
    
    # Customize claims
    refresh.payload['sub'] = str(user.id)
    refresh['iss'] = 'habit-tracker'
    refresh['aud'] = 'habit-tracker-app'
    
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
        'expires_in': 900,  # 15 minutes
        'token_type': 'Bearer'
    }

class GoogleLoginCallbackView(APIView):
    permission_classes = [AllowAny]
    
    def post(self, request, *args, **kwargs):
        token = request.data.get('id_token')
        
        if not token:
            return Response({'detail': 'ID token is required'}, status=status.HTTP_400_BAD_REQUEST)
            
        try:
            # Specify the CLIENT_ID of the app that accesses the backend:
            idinfo = id_token.verify_oauth2_token(
                token, requests.Request(), settings.SOCIALACCOUNT_PROVIDERS['google']['KEY']
            )

            # ID token is valid. Get the user's Google Account ID from the decoded token.
            google_id = idinfo['sub']
            google_email = idinfo['email']
            google_name = idinfo.get('name', '')
            google_picture = idinfo.get('picture', '')
            
            # Check if user exists
            user, created = CustomUser.objects.get_or_create(
                google_email=google_email,
                defaults={
                    'username': google_email.split('@')[0], # Basic username generation
                    'google_id': google_id,
                    'google_picture': google_picture,
                    'first_name': google_name.split(' ')[0] if ' ' in google_name else google_name,
                    'last_name': ' '.join(google_name.split(' ')[1:]) if ' ' in google_name else '',
                    'email': google_email
                }
            )
            
            # Update user info if it's an existing user but google data changed
            if not created:
                user.google_id = google_id
                user.google_picture = google_picture
                user.save(update_fields=['google_id', 'google_picture'])
                
            # Log audit
            action = 'REGISTER' if created else 'LOGIN'
            AuditLog.objects.create(
                user=user,
                action=action,
                resource_type='User',
                status='SUCCESS',
                ip_address=request.META.get('REMOTE_ADDR'),
                user_agent=request.META.get('HTTP_USER_AGENT', '')
            )
            
            tokens = get_tokens_for_user(user)
            
            # Create response
            response_data = {
                'access': tokens['access'],
                'user': {
                    'id': str(user.id),
                    'email': user.email,
                    'name': f"{user.first_name} {user.last_name}".strip(),
                    'picture': user.google_picture,
                    'timezone': user.timezone,
                    'language': user.language
                }
            }
            
            response = Response(response_data, status=status.HTTP_200_OK if not created else status.HTTP_201_CREATED)
            
            # Set refresh token in HttpOnly cookie
            response.set_cookie(
                key='refresh_token',
                value=tokens['refresh'],
                httponly=True,
                secure=settings.SESSION_COOKIE_SECURE,
                samesite='Strict',
                max_age=7 * 24 * 60 * 60  # 7 days
            )
            
            return response
            
        except ValueError as e:
            # Invalid token
            logger.error(f"Invalid Google ID token: {e}")
            return Response({'detail': 'Invalid Google ID token'}, status=status.HTTP_401_UNAUTHORIZED)
        except Exception as e:
            logger.error(f"Google login callback error: {e}")
            return Response({'detail': 'Authentication failed'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        # Allow refresh token to be passed in cookie OR request body (standard simplejwt behavior)
        refresh_token = request.COOKIES.get('refresh_token')
        
        if refresh_token and 'refresh' not in request.data:
            mutable_data = request.data.copy()
            mutable_data['refresh'] = refresh_token
            request._full_data = mutable_data
            
        response = super().post(request, *args, **kwargs)
        
        # If response was successful and simplejwt rotates tokens, we need to update the cookie.
        # But by default TokenRefreshView only returns a new access token if ROTATE_REFRESH_TOKENS is False,
        # which we set to True in settings. So simplejwt will return a new refresh token in response.data.
        if response.status_code == status.HTTP_200_OK and 'refresh' in response.data:
            new_refresh = response.data.pop('refresh')  # Remove from JSON response body
            
            response.set_cookie(
                key='refresh_token',
                value=new_refresh,
                httponly=True,
                secure=settings.SESSION_COOKIE_SECURE,
                samesite='Strict',
                max_age=7 * 24 * 60 * 60  # 7 days
            )
            
        return response

class LogoutView(APIView):
    """
    Client should call this endpoint to blacklist the refresh token and clear the cookie.
    """
    def post(self, request, *args, **kwargs):
        try:
            refresh_token = request.COOKIES.get('refresh_token')
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
            
            response = Response({"success": True}, status=status.HTTP_200_OK)
            response.delete_cookie('refresh_token')
            return response
        except Exception as e:
            logger.error(f"Logout error: {e}")
            return Response({"detail": "Error during logout"}, status=status.HTTP_400_BAD_REQUEST)
