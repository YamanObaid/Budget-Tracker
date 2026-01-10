from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    CombinedIncomeListView,
    ExternalIncomeDetailView,
    ExternalIncomeView,
    FamilyCodeView,
    FamilyMemberListView,
    FamilyUsernamesAPIView,
    IncomeDetailView,
    ManageProviderRoleView,
    MyTokenObtainPairView,
    ProviderUserExpensesView,
    ProviderUserListView,
    RegisterView,
    ExpenseListCreateView,
    ExpenseDetailView,
    ReceivePaymentView,
    UserBalanceView,
    IncomeListView,
    StatisticsView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('token/', MyTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/usernames/', FamilyUsernamesAPIView.as_view(), name='get_all_usernames'),

    path('family/members/', FamilyMemberListView.as_view(), name='family-members'),
    path('family/members/<int:pk>/role/', ManageProviderRoleView.as_view(), name='manage-member-role'),
    path('family/code/', FamilyCodeView.as_view(), name='family-code'),

    path('expenses/', ExpenseListCreateView.as_view(), name='expense-list-create'),
    path('expenses/<int:pk>/', ExpenseDetailView.as_view(), name='expense-detail'),

    path('income/receive/', ReceivePaymentView.as_view(), name='receive-payment'),
    path('income/history/', IncomeListView.as_view(), name='income-history'),
    path('income/<int:pk>/', IncomeDetailView.as_view(), name='income-detail'),
    path('income/external/', ExternalIncomeView.as_view(), name='income-external'),
    path('income/external/<int:pk>/', ExternalIncomeDetailView.as_view(), name='external-income-detail'),
    path('income/list/', CombinedIncomeListView.as_view(), name='combined-income'),

    path('balance/', UserBalanceView.as_view(), name='user-balance'),
    path('statistics/', StatisticsView.as_view(), name='user-statistics'),

    path('provider/all-user-profiles/', ProviderUserListView.as_view(), name='provider-user-profile'),
    path('provider/users/<int:pk>/expenses/', ProviderUserExpensesView.as_view(), name='provider-user-expenses'),
]
