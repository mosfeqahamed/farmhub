# farms/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'farms', views.FarmViewSet, basename='farm')
router.register(r'farmers', views.FarmerViewSet, basename='farmer')
router.register(r'cows', views.CowViewSet, basename='cow')
router.register(r'activities', views.ActivityViewSet, basename='activity')
router.register(r'milk-records', views.MilkRecordViewSet, basename='milkrecord')
router.register(r'users', views.UserViewSet, basename='user')

urlpatterns = [
    # API routes
    path('api/', include(router.urls)),
    
    # Authentication
    path('api/auth/login/', views.login_view, name='login'),
    path('api/auth/logout/', views.logout_view, name='logout'),
    path('api/auth/profile/', views.profile_view, name='profile'),
    
    # Registration endpoints
    path('api/auth/register/user/', views.register_user, name='register-user'),
    path('api/auth/register/agent/', views.register_agent, name='register-agent'),
    path('api/auth/register/farmer/', views.register_farmer, name='register-farmer'),
    
    # Dashboard
    path('api/dashboard/stats/', views.dashboard_stats, name='dashboard-stats'),
]
