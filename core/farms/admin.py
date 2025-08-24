from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html
from django.db.models import Sum, Count
from .models import CustomUser, Farm, Farmer, Cow, Activity, MilkRecord, FarmAssignment

@admin.register(CustomUser)  
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'is_active', 'created_at']
    list_filter = ['role', 'is_active', 'created_at']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    ordering = ['-created_at']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'phone_number')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Additional Info', {
            'fields': ('role', 'phone_number')
        }),
    )


class FarmerInline(admin.TabularInline):
    model = Farmer
    extra = 0
    readonly_fields = ['farmer_id', 'created_at']
    fields = ['user', 'farmer_id', 'date_joined_farm', 'is_active']


class FarmAssignmentInline(admin.TabularInline):
    model = FarmAssignment
    extra = 0
    readonly_fields = ['created_at']


@admin.register(Farm)
class FarmAdmin(admin.ModelAdmin):
    list_display = ['name', 'location', 'agent', 'farmer_count', 'cow_count', 'is_active', 'created_at']
    list_filter = ['is_active', 'established_date', 'agent']
    search_fields = ['name', 'location', 'agent__username']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [FarmerInline, FarmAssignmentInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'location', 'agent')
        }),
        ('Details', {
            'fields': ('established_date', 'total_area', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def farmer_count(self, obj):
        return obj.farmers.count()
    farmer_count.short_description = 'Farmers'
    
    def cow_count(self, obj):
        return sum(farmer.cows.count() for farmer in obj.farmers.all())
    cow_count.short_description = 'Total Cows'
    
    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related('agent').prefetch_related('farmers__cows')


class CowInline(admin.TabularInline):
    model = Cow
    extra = 0
    readonly_fields = ['created_at', 'age_months']
    fields = ['tag_number', 'breed', 'date_of_birth', 'status', 'age_months']


@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ['user', 'farm', 'farmer_id', 'cow_count', 'is_active', 'date_joined_farm']
    list_filter = ['is_active', 'date_joined_farm', 'farm']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'farmer_id']
    readonly_fields = ['farmer_id', 'created_at', 'updated_at']
    inlines = [CowInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('user', 'farm', 'farmer_id')
        }),
        ('Status', {
            'fields': ('date_joined_farm', 'is_active')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def cow_count(self, obj):
        count = obj.cows.count()
        return format_html(
            '<span style="color: {};">{}</span>',
            'green' if count > 0 else 'red',
            count
        )
    cow_count.short_description = 'Cows'
    
    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        return queryset.select_related('user', 'farm').prefetch_related('cows')


class ActivityInline(admin.TabularInline):
    model = Activity
    extra = 0
    readonly_fields = ['created_at']
    fields = ['activity_type', 'date', 'description', 'cost', 'next_due_date']


class MilkRecordInline(admin.TabularInline):
    model = MilkRecord
    extra = 0
    readonly_fields = ['total_yield', 'created_at']
    fields = ['date', 'morning_yield', 'evening_yield', 'total_yield', 'quality_grade']