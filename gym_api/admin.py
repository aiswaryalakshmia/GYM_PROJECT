from django.contrib import admin
from .models import UserProfile, Gym, Membership, Payment

admin.site.register(UserProfile)
admin.site.register(Gym)
admin.site.register(Membership)
admin.site.register(Payment)