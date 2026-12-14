from django.contrib.auth.models import User
from django.db import models
import uuid

class UserProfile(models.Model):
    ROLE_CHOICES = [('USER', 'User'), ('OWNER', 'Gym Owner')]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='USER')
    phone = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.role})"


class Gym(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='gyms')
    name = models.CharField(max_length=100)
    city = models.CharField(max_length=50)
    address = models.CharField(max_length=200, blank=True)
    monthly_fee = models.DecimalField(max_digits=8, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Membership(models.Model):
    DURATION_CHOICES = [(1, '1 month'), (3, '3 months'), (12, '12 months')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='memberships')
    gym = models.ForeignKey(Gym, on_delete=models.CASCADE, related_name='memberships')
    duration_months = models.IntegerField(choices=DURATION_CHOICES, default=1)
    start_date = models.DateField(auto_now_add=True)
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} -> {self.gym.name}"


class Payment(models.Model):
    METHOD_CHOICES = [('UPI', 'UPI'), ('CARD', 'Card'), ('CASH', 'Cash')]
    STATUS_CHOICES = [('PENDING', 'Pending'), ('SUCCESS', 'Success'), ('FAILED', 'Failed')]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='payments')
    membership = models.ForeignKey(Membership, on_delete=models.CASCADE, related_name='payments')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    transaction_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    paid_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-paid_at']

    def __str__(self):
        return f"{self.transaction_id} ({self.status})"
