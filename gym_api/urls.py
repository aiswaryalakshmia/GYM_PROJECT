from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    signup, login, logout,
    ProfileView,
    GymViewSet,
    MembershipCreateView, MyMembershipsView, MembershipDetailView,
    MakePaymentView, PaymentListView, PaymentStatusView,
    MyPaymentHistoryView, UserPaymentHistoryView
)

router = DefaultRouter()
router.register('gyms', GymViewSet, basename='gym')

urlpatterns = [
    # authentication and profile
    path('signup/', signup),
    path('login/', login),
    path('logout/', logout),
    path('profile/', ProfileView.as_view()),

    # memberships
    path('memberships/', MembershipCreateView.as_view()),
    path('memberships/my/', MyMembershipsView.as_view()),
    path('memberships/<int:pk>/', MembershipDetailView.as_view()),

    # payments
    path('payments/', PaymentListView.as_view()),
    path('payments/pay/', MakePaymentView.as_view()),
    path('payments/history/', MyPaymentHistoryView.as_view()),
    path('payments/user/<int:user_id>/', UserPaymentHistoryView.as_view()),
    path('payments/<int:pk>/status/', PaymentStatusView.as_view()),

    path('', include(router.urls)),
]
