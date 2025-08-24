from rest_framework import permissions
from .models import Farm, Farmer, Cow, Activity, MilkRecord


class IsSuperAdmin(permissions.BasePermission):
    """
    Permission class for SuperAdmin users
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'superadmin'


class IsAgent(permissions.BasePermission):
    """
    Permission class for Agent users
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'agent'


class IsFarmer(permissions.BasePermission):
    """
    Permission class for Farmer users
    """
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.role == 'farmer'


class IsSuperAdminOrAgent(permissions.BasePermission):
    """
    Permission for SuperAdmin or Agent roles
    """
    def has_permission(self, request, view):
        return (request.user and request.user.is_authenticated and 
                request.user.role in ['superadmin', 'agent'])


class FarmPermission(permissions.BasePermission):
    """
    Custom permission for Farm operations
    - SuperAdmin: Full access to all farms
    - Agent: Can only access assigned farms
    - Farmer: Read-only access to their farm
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user
        
        # SuperAdmin has full access
        if user.role == 'superadmin':
            return True
        
        # Agent can access their assigned farms
        if user.role == 'agent':
            if request.method in permissions.READONLY_METHODS:
                return obj.agent == user
            else:
                # Write permissions only for assigned farms
                return obj.agent == user
        
        # Farmer can only read their farm
        if user.role == 'farmer':
            if request.method in permissions.READONLY_METHODS:
                return hasattr(user, 'farmer_profile') and user.farmer_profile.farm == obj
            else:
                return False
        
        return False


class FarmerPermission(permissions.BasePermission):
    """
    Custom permission for Farmer operations
    - SuperAdmin: Full access
    - Agent: Can manage farmers in their assigned farms
    - Farmer: Can only view their own profile
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user
        
        # SuperAdmin has full access
        if user.role == 'superadmin':
            return True
        
        # Agent can manage farmers in their farms
        if user.role == 'agent':
            return obj.farm.agent == user
        
        # Farmer can only access their own profile
        if user.role == 'farmer':
            if request.method in permissions.READONLY_METHODS:
                return hasattr(user, 'farmer_profile') and user.farmer_profile == obj
            else:
                # Farmers can update their own basic info
                return hasattr(user, 'farmer_profile') and user.farmer_profile == obj
        
        return False


class CowPermission(permissions.BasePermission):
    """
    Custom permission for Cow operations
    - SuperAdmin: Full access
    - Agent: Can manage cows in their assigned farms
    - Farmer: Can only manage their own cows
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user
        
        # SuperAdmin has full access
        if user.role == 'superadmin':
            return True
        
        # Agent can manage cows in their farms
        if user.role == 'agent':
            return obj.farmer.farm.agent == user
        
        # Farmer can only manage their own cows
        if user.role == 'farmer':
            return (hasattr(user, 'farmer_profile') and 
                   obj.farmer == user.farmer_profile)
        
        return False


class ActivityPermission(permissions.BasePermission):
    """
    Custom permission for Activity operations
    - SuperAdmin: Full access
    - Agent: Can manage activities for cows in their farms
    - Farmer: Can only manage activities for their cows
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user
        
        # SuperAdmin has full access
        if user.role == 'superadmin':
            return True
        
        # Agent can manage activities in their farms
        if user.role == 'agent':
            return obj.cow.farmer.farm.agent == user
        
        # Farmer can only manage activities for their cows
        if user.role == 'farmer':
            return (hasattr(user, 'farmer_profile') and 
                   obj.cow.farmer == user.farmer_profile)
        
        return False


class MilkRecordPermission(permissions.BasePermission):
    """
    Custom permission for MilkRecord operations
    - SuperAdmin: Full access
    - Agent: Can manage milk records for cows in their farms
    - Farmer: Can only manage milk records for their cows
    """
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        user = request.user
        
        # SuperAdmin has full access
        if user.role == 'superadmin':
            return True
        
        # Agent can manage milk records in their farms
        if user.role == 'agent':
            return obj.cow.farmer.farm.agent == user
        
        # Farmer can only manage milk records for their cows
        if user.role == 'farmer':
            return (hasattr(user, 'farmer_profile') and 
                   obj.cow.farmer == user.farmer_profile)
        
        return False


class CanCreateFarm(permissions.BasePermission):
    """
    Permission to create farms - only SuperAdmin and Agent
    """
    def has_permission(self, request, view):
        return (request.user and request.user.is_authenticated and 
                request.user.role in ['superadmin', 'agent'])


class CanCreateFarmer(permissions.BasePermission):
    """
    Permission to create farmers - SuperAdmin and Agent
    """
    def has_permission(self, request, view):
        return (request.user and request.user.is_authenticated and 
                request.user.role in ['superadmin', 'agent'])


class CanCreateUser(permissions.BasePermission):
    """
    Permission to create users - only SuperAdmin
    """
    def has_permission(self, request, view):
        return (request.user and request.user.is_authenticated and 
                request.user.role == 'superadmin')


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object to edit it.
    """
    
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.READONLY_METHODS:
            return True
        
        # Write permissions are only allowed to the owner of the object.
        return obj.recorded_by == request.user


def get_user_farms(user):
    """
    Helper function to get farms accessible to a user based on their role
    """
    if user.role == 'superadmin':
        return Farm.objects.all()
    elif user.role == 'agent':
        return user.managed_farms.all()
    elif user.role == 'farmer' and hasattr(user, 'farmer_profile'):
        return Farm.objects.filter(id=user.farmer_profile.farm.id)
    return Farm.objects.none()


def get_user_farmers(user):
    """
    Helper function to get farmers accessible to a user based on their role
    """
    if user.role == 'superadmin':
        return Farmer.objects.all()
    elif user.role == 'agent':
        return Farmer.objects.filter(farm__agent=user)
    elif user.role == 'farmer' and hasattr(user, 'farmer_profile'):
        return Farmer.objects.filter(id=user.farmer_profile.id)
    return Farmer.objects.none()


def get_user_cows(user):
    """
    Helper function to get cows accessible to a user based on their role
    """
    if user.role == 'superadmin':
        return Cow.objects.all()
    elif user.role == 'agent':
        return Cow.objects.filter(farmer__farm__agent=user)
    elif user.role == 'farmer' and hasattr(user, 'farmer_profile'):
        return Cow.objects.filter(farmer=user.farmer_profile)
    return Cow.objects.none()


def get_user_activities(user):
    """
    Helper function to get activities accessible to a user based on their role
    """
    if user.role == 'superadmin':
        return Activity.objects.all()
    elif user.role == 'agent':
        return Activity.objects.filter(cow__farmer__farm__agent=user)
    elif user.role == 'farmer' and hasattr(user, 'farmer_profile'):
        return Activity.objects.filter(cow__farmer=user.farmer_profile)
    return Activity.objects.none()


def get_user_milk_records(user):
    """
    Helper function to get milk records accessible to a user based on their role
    """
    if user.role == 'superadmin':
        return MilkRecord.objects.all()
    elif user.role == 'agent':
        return MilkRecord.objects.filter(cow__farmer__farm__agent=user)
    elif user.role == 'farmer' and hasattr(user, 'farmer_profile'):
        return MilkRecord.objects.filter(cow__farmer=user.farmer_profile)
    return MilkRecord.objects.none()