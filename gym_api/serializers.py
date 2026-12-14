from rest_framework import serializers
from .models import UserProfile, Gym, Membership, Payment
from django.contrib.auth.models import User
from django.contrib.auth import authenticate

class SignupSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=6)
    email = serializers.EmailField(required=False, allow_blank=True)
    role = serializers.ChoiceField(choices=['USER', 'OWNER'], default='USER')
    phone = serializers.CharField(max_length=15, required=False, allow_blank=True)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists")
        return value

    def create(self, validated_data):
        role = validated_data.pop('role')
        phone = validated_data.pop('phone', '')
        user = User.objects.create_user(**validated_data)   # hashes the password
        UserProfile.objects.create(user=user, role=role, phone=phone)
        return user

class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if user is None:
            raise serializers.ValidationError("Invalid username or password")
        data['user'] = user #add the authenticated user to validated data
        return data

class ProfileSerializer(serializers.Serializer):
    username = serializers.CharField(read_only=True)
    role = serializers.CharField(source='userprofile.role', read_only=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    phone = serializers.CharField(source='userprofile.phone', required=False,
                                  allow_blank=True, max_length=15)

    def update(self, instance, validated_data):
        profile_data = validated_data.get('userprofile', {})

        if 'email' in validated_data:
            instance.email = validated_data['email']
            instance.save()
        if 'phone' in profile_data:
            profile = instance.userprofile
            profile.phone = profile_data['phone']
            profile.save()
        return instance

class GymSerializer(serializers.ModelSerializer):
    owner = serializers.ReadOnlyField(source='owner.username')

    class Meta:
        model = Gym
        fields = '__all__'

class MembershipSerializer(serializers.ModelSerializer):
    gym_name = serializers.ReadOnlyField(source='gym.name')
    class Meta:
        model = Membership
        fields = '__all__'
        read_only_fields = ['user', 'start_date', 'end_date', 'is_active']

    def validate(self, attrs):
        request = self.context['request']
        if Membership.objects.filter(user=request.user, gym=attrs['gym']).exists():
            raise serializers.ValidationError("You already have a membership for this gym")
        return attrs

class PaymentSerializer(serializers.ModelSerializer):

    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['user', 'amount', 'status', 'transaction_id', 'paid_at']

    def validate_membership(self, value):
        request = self.context['request']
        if value.user != request.user:
            raise serializers.ValidationError("Invalid membership.")
        if value.is_active:
            raise serializers.ValidationError("Membership is already paid.")
        return value
