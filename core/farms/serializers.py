from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from .models import CustomUser, Farm, Farmer, Cow, Activity, MilkRecord
from django.utils import timezone 

class UserSerializer(serializers.ModelSerializer):
    # keep password write_only, validate with Django validators
    password = serializers.CharField(write_only=True, validators=[validate_password])
    
    class Meta:
        model = CustomUser
        # 🔧 FIXED: added "password" here to match the declared field
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'phone_number', 'is_active', 'created_at',
            'password'   # <-- added
        ]
        read_only_fields = ['id', 'created_at']

    def create(self, validated_data):
        # pop password so we can set it securely
        password = validated_data.pop('password')
        user = CustomUser.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user



class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField()

    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')

        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise serializers.ValidationError('Invalid credentials')
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled')
            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError('Must include username and password')


class FarmSerializer(serializers.ModelSerializer):
    agent_name = serializers.CharField(source='agent.get_full_name', read_only=True)
    farmer_count = serializers.ReadOnlyField()
    cow_count = serializers.ReadOnlyField()
    
    class Meta:
        model = Farm
        fields = ['id', 'name', 'location', 'agent', 'agent_name', 'established_date',
                 'total_area', 'is_active', 'farmer_count', 'cow_count', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_agent(self, value):
        if value.role != 'agent':
            raise serializers.ValidationError("Selected user must have 'agent' role")
        return value


class FarmerSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    farm_name = serializers.CharField(source='farm.name', read_only=True)
    
    class Meta:
        model = Farmer
        fields = ['id', 'user', 'farm', 'farm_name', 'farmer_id', 'date_joined_farm',
                 'is_active', 'created_at', 'updated_at']
        read_only_fields = ['id', 'farmer_id', 'created_at', 'updated_at']

    def create(self, validated_data):
        user_data = validated_data.pop('user')
        
        # Set a proper default for date_joined_farm if not provided in the request
        if 'date_joined_farm' not in validated_data:
            validated_data['date_joined_farm'] = timezone.now().date()

        user_data['role'] = 'farmer'  # Ensure farmer role
        user = UserSerializer().create(user_data)
        farmer = Farmer.objects.create(user=user, **validated_data)
        return farmer
    
    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', None)
        if user_data:
            user_serializer = UserSerializer(instance.user, data=user_data, partial=True)
            if user_serializer.is_valid():
                user_serializer.save()
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        return instance


class CowSerializer(serializers.ModelSerializer):
    farmer_name = serializers.CharField(source='farmer.user.get_full_name', read_only=True)
    farm_name = serializers.CharField(source='farmer.farm.name', read_only=True)
    age_months = serializers.ReadOnlyField()
    
    class Meta:
        model = Cow
        fields = ['id', 'tag_number', 'farmer', 'farmer_name', 'farm_name', 'breed', 
                 'date_of_birth', 'acquisition_date', 'status', 'weight', 'notes',
                 'age_months', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_tag_number(self, value):
        instance = getattr(self, 'instance', None)
        if Cow.objects.exclude(pk=instance.pk if instance else None).filter(tag_number=value).exists():
            raise serializers.ValidationError("A cow with this tag number already exists.")
        return value


class ActivitySerializer(serializers.ModelSerializer):
    cow_tag = serializers.CharField(source='cow.tag_number', read_only=True)
    recorded_by_name = serializers.CharField(source='recorded_by.get_full_name', read_only=True)
    
    class Meta:
        model = Activity
        fields = ['id', 'cow', 'cow_tag', 'activity_type', 'date', 'description',
                 'cost', 'veterinarian', 'next_due_date', 'recorded_by', 'recorded_by_name',
                 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class MilkRecordSerializer(serializers.ModelSerializer):
    cow_tag = serializers.CharField(source='cow.tag_number', read_only=True)
    farmer_name = serializers.CharField(source='cow.farmer.user.get_full_name', read_only=True)
    farm_name = serializers.CharField(source='cow.farmer.farm.name', read_only=True)
    total_yield = serializers.ReadOnlyField()
    
    class Meta:
        model = MilkRecord
        fields = ['id', 'cow', 'cow_tag', 'farmer_name', 'farm_name', 'date',
                 'morning_yield', 'evening_yield', 'total_yield', 'quality_grade',
                 'notes', 'recorded_by', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate(self, attrs):
        cow = attrs.get('cow')
        date = attrs.get('date')
        
        # Check for duplicate records
        instance = getattr(self, 'instance', None)
        if MilkRecord.objects.exclude(pk=instance.pk if instance else None).filter(
            cow=cow, date=date
        ).exists():
            raise serializers.ValidationError("Milk record for this cow and date already exists.")
        
        return attrs


class FarmDetailSerializer(FarmSerializer):
    farmers = FarmerSerializer(many=True, read_only=True)
    recent_activities = serializers.SerializerMethodField()
    recent_milk_records = serializers.SerializerMethodField()
    
    class Meta(FarmSerializer.Meta):
        fields = FarmSerializer.Meta.fields + ['farmers', 'recent_activities', 'recent_milk_records']

    def get_recent_activities(self, obj):
        activities = Activity.objects.filter(cow__farmer__farm=obj).order_by('-date')[:5]
        return ActivitySerializer(activities, many=True).data

    def get_recent_milk_records(self, obj):
        records = MilkRecord.objects.filter(cow__farmer__farm=obj).order_by('-date')[:5]
        return MilkRecordSerializer(records, many=True).data


class CowDetailSerializer(CowSerializer):
    activities = ActivitySerializer(many=True, read_only=True)
    recent_milk_records = serializers.SerializerMethodField()
    
    class Meta(CowSerializer.Meta):
        fields = CowSerializer.Meta.fields + ['activities', 'recent_milk_records']

    def get_recent_milk_records(self, obj):
        records = obj.milk_records.order_by('-date')[:10]
        return MilkRecordSerializer(records, many=True).data


class FarmerDetailSerializer(FarmerSerializer):
    cows = CowSerializer(many=True, read_only=True)
    
    class Meta(FarmerSerializer.Meta):
        fields = FarmerSerializer.Meta.fields + ['cows']


# Dashboard Serializers
class DashboardStatsSerializer(serializers.Serializer):
    total_farms = serializers.IntegerField()
    total_farmers = serializers.IntegerField()
    total_cows = serializers.IntegerField()
    total_milk_today = serializers.DecimalField(max_digits=10, decimal_places=2)
    active_farms = serializers.IntegerField()
    recent_activities = serializers.IntegerField()


class MilkProductionSummarySerializer(serializers.Serializer):
    date = serializers.DateField()
    total_yield = serializers.DecimalField(max_digits=10, decimal_places=2)
    cow_count = serializers.IntegerField()
    farm_count = serializers.IntegerField()
    average_per_cow = serializers.DecimalField(max_digits=6, decimal_places=2)