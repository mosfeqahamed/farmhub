from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from rest_framework.pagination import PageNumberPagination
from django.contrib.auth import login, logout
from django.db.models import Sum, Count, Avg, Q
from django.utils import timezone
from datetime import datetime, timedelta

from .models import CustomUser, Farm, Farmer, Cow, Activity, MilkRecord
from .serializers import (
    UserSerializer, LoginSerializer, FarmSerializer, FarmDetailSerializer,
    FarmerSerializer, FarmerDetailSerializer, CowSerializer, CowDetailSerializer,
    ActivitySerializer, MilkRecordSerializer, DashboardStatsSerializer,
    MilkProductionSummarySerializer
)
from .permissions import (
    FarmPermission, FarmerPermission, CowPermission, ActivityPermission,
    MilkRecordPermission, IsSuperAdmin, IsSuperAdminOrAgent, CanCreateFarm,
    CanCreateFarmer, get_user_farms, get_user_farmers, get_user_cows,
    get_user_activities, get_user_milk_records
)


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100


@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login_view(request):
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        # login(request, user) # <-- Remove or comment out this line
        token, created = Token.objects.get_or_create(user=user)
        
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data,
            'message': 'Login successful'
        })
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsSuperAdmin])
def register_user(request):
    """
    Register new users (SuperAdmin only)
    Can create users with any role: superadmin, agent, farmer
    """
    serializer = UserSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        token, created = Token.objects.get_or_create(user=user)
        
        return Response({
            'user': UserSerializer(user).data,
            'token': token.key,
            'message': f'{user.get_role_display()} registered successfully'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsSuperAdminOrAgent])
def register_agent(request):
    """
    Register new agent (SuperAdmin only)
    """
    if request.user.role != 'superadmin':
        return Response({'error': 'Only SuperAdmin can register agents'}, 
                       status=status.HTTP_403_FORBIDDEN)
    
    data = request.data.copy()
    data['role'] = 'agent'  # Force agent role
    
    serializer = UserSerializer(data=data)
    if serializer.is_valid():
        user = serializer.save()
        token, created = Token.objects.get_or_create(user=user)
        
        return Response({
            'user': UserSerializer(user).data,
            'token': token.key,
            'message': 'Agent registered successfully'
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsSuperAdminOrAgent])
def register_farmer(request):
    """
    Register new farmer with farm assignment
    SuperAdmin can assign to any farm, Agent can only assign to their farms
    """
    # Get the farm_id from the request data.
    # The serializer's field is 'farm', but we'll accept 'farm_id' from the request for convenience.
    farm_id = request.data.get('farm_id') or request.data.get('farm')

    if not farm_id:
        return Response({'error': 'farm_id is required'}, status=status.HTTP_400_BAD_REQUEST)

    # Check farm access permissions
    try:
        farm = Farm.objects.get(id=farm_id)
        if request.user.role == 'agent' and farm.agent != request.user:
            return Response({'error': 'You can only register farmers to your assigned farms'},
                            status=status.HTTP_403_FORBIDDEN)
    except Farm.DoesNotExist:
        return Response({'error': 'Farm not found'}, status=status.HTTP_404_NOT_FOUND)

    # Prepare data for the serializer. The serializer expects a 'farm' key.
    serializer_data = request.data.copy()
    serializer_data['farm'] = farm_id
    if 'farm_id' in serializer_data:
        del serializer_data['farm_id']

    # Let FarmerSerializer handle the nested creation of both the user and farmer.
    serializer = FarmerSerializer(data=serializer_data)
    if serializer.is_valid():
        farmer = serializer.save()
        token, created = Token.objects.get_or_create(user=farmer.user)

        return Response({
            'farmer': FarmerSerializer(farmer).data,
            'token': token.key,
            'message': 'Farmer registered successfully'
        }, status=status.HTTP_201_CREATED)

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout_view(request):
    try:
        request.user.auth_token.delete()
        logout(request)
        return Response({'message': 'Logout successful'})
    except:
        return Response({'message': 'Logout successful'})


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def profile_view(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats(request):
    user = request.user
    today = timezone.now().date()
    
    if user.role == 'superadmin':
        farms = Farm.objects.all()
        farmers = Farmer.objects.all()
        cows = Cow.objects.all()
        milk_today = MilkRecord.objects.filter(date=today).aggregate(
            total=Sum('morning_yield') + Sum('evening_yield')
        )['total'] or 0
        recent_activities = Activity.objects.filter(date__gte=today - timedelta(days=7)).count()
        
    elif user.role == 'agent':
        farms = user.managed_farms.all()
        farmers = Farmer.objects.filter(farm__agent=user)
        cows = Cow.objects.filter(farmer__farm__agent=user)
        milk_today = MilkRecord.objects.filter(
            cow__farmer__farm__agent=user,
            date=today
        ).aggregate(
            total=Sum('morning_yield') + Sum('evening_yield')
        )['total'] or 0
        recent_activities = Activity.objects.filter(
            cow__farmer__farm__agent=user,
            date__gte=today - timedelta(days=7)
        ).count()
        
    elif user.role == 'farmer' and hasattr(user, 'farmer_profile'):
        farms = Farm.objects.filter(id=user.farmer_profile.farm.id)
        farmers = Farmer.objects.filter(id=user.farmer_profile.id)
        cows = user.farmer_profile.cows.all()
        milk_today = MilkRecord.objects.filter(
            cow__farmer=user.farmer_profile,
            date=today
        ).aggregate(
            total=Sum('morning_yield') + Sum('evening_yield')
        )['total'] or 0
        recent_activities = Activity.objects.filter(
            cow__farmer=user.farmer_profile,
            date__gte=today - timedelta(days=7)
        ).count()
    else:
        # Default empty stats
        farms = Farm.objects.none()
        farmers = Farmer.objects.none()
        cows = Cow.objects.none()
        milk_today = 0
        recent_activities = 0

    stats_data = {
        'total_farms': farms.count(),
        'total_farmers': farmers.count(),
        'total_cows': cows.filter(status='active').count(),
        'total_milk_today': milk_today,
        'active_farms': farms.filter(is_active=True).count(),
        'recent_activities': recent_activities,
    }
    
    serializer = DashboardStatsSerializer(stats_data)
    return Response(serializer.data)


class FarmViewSet(viewsets.ModelViewSet):
    serializer_class = FarmSerializer
    permission_classes = [permissions.IsAuthenticated, FarmPermission]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return get_user_farms(self.request.user).select_related('agent')
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FarmDetailSerializer
        return FarmSerializer
    
    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.IsAuthenticated, CanCreateFarm]
        else:
            permission_classes = [permissions.IsAuthenticated, FarmPermission]
        return [permission() for permission in permission_classes]
    
    def perform_create(self, serializer):
        # If user is agent, assign them as the agent for the farm
        if self.request.user.role == 'agent':
            serializer.save(agent=self.request.user)
        else:
            serializer.save()
    
    @action(detail=True, methods=['get'])
    def milk_summary(self, request, pk=None):
        farm = self.get_object()
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        
        records = MilkRecord.objects.filter(
            cow__farmer__farm=farm,
            date__gte=start_date
        ).values('date').annotate(
            total_yield=Sum('morning_yield') + Sum('evening_yield'),
            cow_count=Count('cow', distinct=True)
        ).order_by('-date')
        
        serializer = MilkProductionSummarySerializer(records, many=True)
        return Response(serializer.data)


class FarmerViewSet(viewsets.ModelViewSet):
    serializer_class = FarmerSerializer
    permission_classes = [permissions.IsAuthenticated, FarmerPermission]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return get_user_farmers(self.request.user).select_related('user', 'farm')
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return FarmerDetailSerializer
        return FarmerSerializer
    
    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.IsAuthenticated, CanCreateFarmer]
        else:
            permission_classes = [permissions.IsAuthenticated, FarmerPermission]
        return [permission() for permission in permission_classes]
    
    @action(detail=True, methods=['get'])
    def cows(self, request, pk=None):
        farmer = self.get_object()
        cows = farmer.cows.all()
        serializer = CowSerializer(cows, many=True)
        return Response(serializer.data)


class CowViewSet(viewsets.ModelViewSet):
    serializer_class = CowSerializer
    permission_classes = [permissions.IsAuthenticated, CowPermission]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        queryset = get_user_cows(self.request.user).select_related('farmer__user', 'farmer__farm')
        
        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
            
        # Filter by breed
        breed_filter = self.request.query_params.get('breed')
        if breed_filter:
            queryset = queryset.filter(breed=breed_filter)
            
        return queryset
    
    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CowDetailSerializer
        return CowSerializer
    
    def perform_create(self, serializer):
        # If user is farmer, assign them as the farmer
        if self.request.user.role == 'farmer' and hasattr(self.request.user, 'farmer_profile'):
            serializer.save(farmer=self.request.user.farmer_profile)
        else:
            serializer.save()
    
    @action(detail=True, methods=['get'])
    def milk_history(self, request, pk=None):
        cow = self.get_object()
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        
        records = cow.milk_records.filter(date__gte=start_date).order_by('-date')
        serializer = MilkRecordSerializer(records, many=True)
        return Response(serializer.data)


class ActivityViewSet(viewsets.ModelViewSet):
    serializer_class = ActivitySerializer
    permission_classes = [permissions.IsAuthenticated, ActivityPermission]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        queryset = get_user_activities(self.request.user).select_related('cow', 'recorded_by')
        
        # Filter by activity type
        activity_type = self.request.query_params.get('activity_type')
        if activity_type:
            queryset = queryset.filter(activity_type=activity_type)
            
        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)
            
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """Get upcoming activities based on next_due_date"""
        days_ahead = int(request.query_params.get('days', 7))
        end_date = timezone.now().date() + timedelta(days=days_ahead)
        
        activities = get_user_activities(request.user).filter(
            next_due_date__lte=end_date,
            next_due_date__gte=timezone.now().date()
        ).order_by('next_due_date')
        
        serializer = self.get_serializer(activities, many=True)
        return Response(serializer.data)


class MilkRecordViewSet(viewsets.ModelViewSet):
    serializer_class = MilkRecordSerializer
    permission_classes = [permissions.IsAuthenticated, MilkRecordPermission]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        queryset = get_user_milk_records(self.request.user).select_related('cow', 'recorded_by')
        
        # Filter by date range
        start_date = self.request.query_params.get('start_date')
        end_date = self.request.query_params.get('end_date')
        
        if start_date:
            queryset = queryset.filter(date__gte=start_date)
        if end_date:
            queryset = queryset.filter(date__lte=end_date)
            
        # Filter by cow
        cow_id = self.request.query_params.get('cow_id')
        if cow_id:
            queryset = queryset.filter(cow_id=cow_id)
            
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def summary(self, request):
        """Get milk production summary"""
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now().date() - timedelta(days=days)
        
        records = get_user_milk_records(request.user).filter(
            date__gte=start_date
        ).values('date').annotate(
            total_yield=Sum('morning_yield') + Sum('evening_yield'),
            cow_count=Count('cow', distinct=True),
            farm_count=Count('cow__farmer__farm', distinct=True),
            average_per_cow=Avg('morning_yield') + Avg('evening_yield')
        ).order_by('-date')
        
        serializer = MilkProductionSummarySerializer(records, many=True)
        return Response(serializer.data)


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return CustomUser.objects.all().order_by('-created_at')
    
    @action(detail=False, methods=['get'])
    def agents(self, request):
        agents = CustomUser.objects.filter(role='agent')
        serializer = self.get_serializer(agents, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def farmers(self, request):
        farmers = CustomUser.objects.filter(role='farmer')
        serializer = self.get_serializer(farmers, many=True)
        return Response(serializer.data)