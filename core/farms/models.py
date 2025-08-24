from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('superadmin', 'SuperAdmin'),
        ('agent', 'Agent'),
        ('farmer', 'Farmer'),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='farmer')
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"


class Farm(models.Model):
    name = models.CharField(max_length=100)
    location = models.CharField(max_length=200)
    agent = models.ForeignKey(
        CustomUser, 
        on_delete=models.CASCADE, 
        related_name='managed_farms',
        limit_choices_to={'role': 'agent'}
    )
    established_date = models.DateField(default=timezone.now)
    total_area = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} - {self.location}"

    @property
    def farmer_count(self):
        return self.farmers.count()

    @property
    def cow_count(self):
        return sum(farmer.cows.count() for farmer in self.farmers.all())


class Farmer(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='farmer_profile')
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='farmers')
    farmer_id = models.CharField(max_length=20, unique=True)
    date_joined_farm = models.DateField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['farmer_id']
        unique_together = ['user', 'farm']

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.farm.name}"

    def save(self, *args, **kwargs):
        if not self.farmer_id:
            # Auto-generate farmer ID
            last_farmer = Farmer.objects.filter(
                farm=self.farm
            ).order_by('farmer_id').last()
            
            if last_farmer:
                try:
                    last_num = int(last_farmer.farmer_id.split('-')[-1])
                    new_num = last_num + 1
                except (ValueError, IndexError):
                    new_num = 1
            else:
                new_num = 1
            
            self.farmer_id = f"F-{self.farm.id:03d}-{new_num:03d}"
        
        super().save(*args, **kwargs)


class Cow(models.Model):
    BREED_CHOICES = [
        ('holstein', 'Holstein'),
        ('jersey', 'Jersey'),
        ('guernsey', 'Guernsey'),
        ('ayrshire', 'Ayrshire'),
        ('brown_swiss', 'Brown Swiss'),
        ('angus', 'Angus'),
        ('hereford', 'Hereford'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('pregnant', 'Pregnant'),
        ('dry', 'Dry'),
        ('sick', 'Sick'),
        ('sold', 'Sold'),
        ('deceased', 'Deceased'),
    ]

    tag_number = models.CharField(max_length=50, unique=True)
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name='cows')
    breed = models.CharField(max_length=20, choices=BREED_CHOICES)
    date_of_birth = models.DateField()
    acquisition_date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['tag_number']

    def __str__(self):
        return f"{self.tag_number} ({self.get_breed_display()})"

    @property
    def age_months(self):
        """Calculate age in months"""
        today = timezone.now().date()
        return (today.year - self.date_of_birth.year) * 12 + (today.month - self.date_of_birth.month)

    @property
    def farm(self):
        return self.farmer.farm


class Activity(models.Model):
    ACTIVITY_TYPES = [
        ('vaccination', 'Vaccination'),
        ('health_check', 'Health Check'),
        ('treatment', 'Treatment'),
        ('breeding', 'Breeding'),
        ('birth', 'Birth'),
        ('deworming', 'Deworming'),
        ('other', 'Other'),
    ]

    cow = models.ForeignKey(Cow, on_delete=models.CASCADE, related_name='activities')
    activity_type = models.CharField(max_length=20, choices=ACTIVITY_TYPES)
    date = models.DateField()
    description = models.TextField()
    cost = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    veterinarian = models.CharField(max_length=100, blank=True)
    next_due_date = models.DateField(null=True, blank=True)
    recorded_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.get_activity_type_display()} - {self.cow.tag_number} ({self.date})"


class MilkRecord(models.Model):
    cow = models.ForeignKey(Cow, on_delete=models.CASCADE, related_name='milk_records')
    date = models.DateField()
    morning_yield = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        help_text="Milk yield in liters (morning session)"
    )
    evening_yield = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        validators=[MinValueValidator(0)],
        help_text="Milk yield in liters (evening session)"
    )
    quality_grade = models.CharField(
        max_length=10,
        choices=[
            ('A', 'Grade A'),
            ('B', 'Grade B'),
            ('C', 'Grade C'),
        ],
        default='A'
    )
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-date']
        unique_together = ['cow', 'date']

    def __str__(self):
        return f"{self.cow.tag_number} - {self.date} ({self.total_yield}L)"

    @property
    def total_yield(self):
        """Calculate total daily yield"""
        return self.morning_yield + self.evening_yield

    @property
    def farm(self):
        return self.cow.farmer.farm


class FarmAssignment(models.Model):
    """Track agent assignments to farms with history"""
    agent = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='farm_assignments',
        limit_choices_to={'role': 'agent'}
    )
    farm = models.ForeignKey(Farm, on_delete=models.CASCADE, related_name='assignments')
    assigned_date = models.DateField(default=timezone.now)
    unassigned_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-assigned_date']

    def __str__(self):
        return f"{self.agent.username} -> {self.farm.name}"