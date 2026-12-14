from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter
from rest_framework import status, viewsets, generics, mixins
from rest_framework.exceptions import ValidationError
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, authentication_classes, permission_classes, action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from datetime import date, timedelta
from django.db import transaction
from django.shortcuts import get_object_or_404
from .models import UserProfile, Gym, Membership, Payment
from .permissions import get_role, IsOwner, IsMember, IsObjectOwner
from .serializers import SignupSerializer, LoginSerializer, ProfileSerializer, GymSerializer, MembershipSerializer, PaymentSerializer
from rest_framework.views import APIView

@extend_schema(request=SignupSerializer)
@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def signup(request):
    serializer = SignupSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)    # 400 automatically if invalid
    user = serializer.save()                     # calls create() in the serializer
    token = Token.objects.create(user=user)

    return Response({"message": "User created successfully",
                     "username": user.username,
                     "role": user.userprofile.role,
                     "token": token.key},
                    status=status.HTTP_201_CREATED)

@extend_schema(request=LoginSerializer)
@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)        # 400 if credentials are wrong
    user = serializer.validated_data['user']
    token, _ = Token.objects.get_or_create(user=user)

    return Response({"message": "Login successful",
                     "token": token.key,
                     "username": user.username,
                     "role": get_role(user)})

@extend_schema(request=None, responses={204: None})
@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses=ProfileSerializer)
    def get(self, request):
        return Response(ProfileSerializer(request.user).data)

    @extend_schema(request=ProfileSerializer, responses=ProfileSerializer)
    def put(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

@extend_schema_view(
    list=extend_schema(parameters=[OpenApiParameter('city', str, description='Filter by city (partial match)'),
                                   OpenApiParameter('name', str, description='Filter by name (partial match)')]),
)
class GymViewSet(viewsets.ModelViewSet):
    serializer_class = GymSerializer

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [IsAuthenticated()]
        return [IsOwner()]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Gym.objects.none()
        if self.action in ('update', 'partial_update', 'destroy'):
            return Gym.objects.filter(owner=self.request.user)
        qs = Gym.objects.all()
        city = self.request.query_params.get('city')
        name = self.request.query_params.get('name')
        if city:
            qs = qs.filter(city__icontains=city)
        if name:
            qs = qs.filter(name__icontains=name)
        return qs

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

class MembershipCreateView(generics.CreateAPIView):
    serializer_class = MembershipSerializer
    permission_classes = [IsMember]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class MyMembershipsView(generics.ListAPIView):
    serializer_class = MembershipSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Membership.objects.none()

        if get_role(self.request.user) == 'OWNER':
            return Membership.objects.filter(gym__owner=self.request.user)
        return Membership.objects.filter(user=self.request.user)

class MembershipDetailView(generics.RetrieveDestroyAPIView):
    queryset = Membership.objects.all()
    serializer_class = MembershipSerializer
    permission_classes = [IsAuthenticated, IsObjectOwner]

    def perform_destroy(self, instance):
        if instance.is_active:
            raise ValidationError("A paid membership cannot be cancelled.")
        instance.delete()



def payments_for(user):
    qs = Payment.objects.select_related('user', 'membership', 'membership__gym')
    if get_role(user) == 'OWNER':
        return qs.filter(membership__gym__owner=user)
    return qs.filter(user=user)


class MakePaymentView(generics.CreateAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsMember]

    def perform_create(self, serializer):
        membership = serializer.validated_data['membership']
        amount = membership.gym.monthly_fee * membership.duration_months
        with transaction.atomic():
            serializer.save(user=self.request.user, amount=amount, status='SUCCESS')
            membership.is_active = True
            membership.end_date = date.today() + timedelta(days=30 * membership.duration_months)
            membership.save()


class PaymentListView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Payment.objects.none()
        qs = payments_for(self.request.user)
        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter.upper())
        return qs


class PaymentStatusView(generics.RetrieveAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Payment.objects.none()
        return payments_for(self.request.user)


class MyPaymentHistoryView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsMember]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Payment.objects.none()
        return Payment.objects.filter(user=self.request.user)


class UserPaymentHistoryView(generics.ListAPIView):
    serializer_class = PaymentSerializer
    permission_classes = [IsOwner]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Payment.objects.none()
        return payments_for(self.request.user).filter(user_id=self.kwargs['user_id'])
