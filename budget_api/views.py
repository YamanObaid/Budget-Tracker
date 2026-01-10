from datetime import datetime, time
from django.contrib.auth.models import User, Group
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from budget_api.permissions import IsProviderUser
from .models import Expense, ExternalIncome, Income, Family
from .serializers import (
    ExternalIncomeSerializer,
    FamilyMemberSerializer,
    ProviderRoleActionSerializer,
    UnifiedIncomeSerializer,
    UserProfileForProviderSerializer,
    UserSerializer,
    ExpenseSerializer,
    IncomeReceiveSerializer,
    UserProfileSerializer,
    IncomeSerializer,
    MyTokenObtainPairSerializer,
    FamilySerializer
)

class ExpenseFilterMixin:
    def filter_expenses(self, queryset):
        params = self.request.query_params
        category = params.get('category')
        start_date = params.get('startDate')
        end_date = params.get('endDate')
        search_query = params.get('search')

        if category:
            queryset = queryset.filter(category__iexact=category)
        
        if start_date and end_date:
            queryset = queryset.filter(date__range=[start_date, end_date])
        elif start_date:
            queryset = queryset.filter(date__gte=start_date)
        elif end_date:
            queryset = queryset.filter(date__lte=end_date)
        
        if search_query:
            queryset = queryset.filter(type__icontains=search_query)
            
        return queryset

class FamilyUsernamesAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        try:
            family = request.user.profile.family
            usernames = User.objects.filter(
                profile__family=family, 
                is_staff=False
            ).exclude(
                username=request.user.username
            ).values_list('username', flat=True)
            
            return Response({
                'status': 'success',
                'usernames': list(usernames),
                'count': len(usernames)
            })
        except AttributeError:
            return Response({'status': 'error', 'message': 'User profile or family not found.'}, status=404)
        except Exception as e:
            return Response({'status': 'error', 'message': str(e)}, status=500)

class CreateFamilyView(generics.CreateAPIView):
    queryset = Family.objects.all()
    serializer_class = FamilySerializer
    permission_classes = [permissions.AllowAny]

class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = UserSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        response_data = {
            "id": user.id,
            "username": user.username,
            "message": "User registered successfully."
        }

        if user.profile.family:
            response_data['family_name'] = user.profile.family.name
            response_data['family_join_code'] = user.profile.family.join_code
            is_provider = user.groups.filter(name='providers').exists()
            response_data['role'] = 'Provider' if is_provider else 'Member'

        headers = self.get_success_headers(serializer.data)
        return Response(response_data, status=status.HTTP_201_CREATED, headers=headers)

class FamilyMemberListView(generics.ListAPIView):
    serializer_class = FamilyMemberSerializer
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def get_queryset(self):
        return User.objects.filter(
            profile__family=self.request.user.profile.family
        ).order_by('username')

class ManageProviderRoleView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def patch(self, request, pk):
        serializer = ProviderRoleActionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        target_user = get_object_or_404(User, pk=pk)
        current_user = request.user

        if current_user.profile.family != target_user.profile.family:
            return Response({"error": "You can only manage users in your own family."}, status=status.HTTP_403_FORBIDDEN)

        action = serializer.validated_data['action']
        provider_group, _ = Group.objects.get_or_create(name='providers')

        if action == 'promote':
            target_user.groups.add(provider_group)
            return Response({"success": f"تم تعيين {target_user.username} كمسؤول"}, status=status.HTTP_200_OK)

        elif action == 'demote':
            family_providers_count = User.objects.filter(
                profile__family=current_user.profile.family, 
                groups__name='providers'
            ).count()

            if family_providers_count <= 1 and target_user.groups.filter(name='providers').exists():
                 return Response({"error": "لا يمكنك إزالة حسابك كمسؤول، حتى وجود مسؤول آخر."}, status=status.HTTP_400_BAD_REQUEST)
            
            target_user.groups.remove(provider_group)
            return Response({"success": f"تم تعيين {target_user.username} كمستخدم عادي"}, status=status.HTTP_200_OK)

class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer

class ExpenseListCreateView(ExpenseFilterMixin, generics.ListCreateAPIView):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Expense.objects.filter(user=self.request.user).order_by('-date')
        return self.filter_expenses(queryset)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ExpenseDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Expense.objects.filter(user=self.request.user)

class IncomeListView(generics.ListAPIView):
    serializer_class = IncomeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        return Income.objects.filter(Q(sender=user) | Q(recipient=user)).order_by('-date')

class ReceivePaymentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = IncomeReceiveSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response({'success': 'Received payment recorded.'}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class IncomeDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = IncomeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Income.objects.filter(recipient=self.request.user)

class UserBalanceView(generics.RetrieveAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user.profile

class StatisticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        params = request.query_params
        start_date_str = params.get('startDate')
        end_date_str = params.get('endDate')
        username = params.get('username')

        if not start_date_str or not end_date_str:
            return Response({'error': 'startDate and endDate parameters are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            start_dt = timezone.make_aware(datetime.combine(datetime.strptime(start_date_str, '%Y-%m-%d').date(), time.min))
            end_dt = timezone.make_aware(datetime.combine(datetime.strptime(end_date_str, '%Y-%m-%d').date(), time.max))
        except (TypeError, ValueError):
            return Response({'error': 'Invalid date format. Expected YYYY-MM-DD.'}, status=status.HTTP_400_BAD_REQUEST)

        target_user = request.user
        if username:
            if not request.user.groups.filter(name='providers').exists():
                return Response({'error': 'Permission denied.'}, status=status.HTTP_403_FORBIDDEN)
            
            target_user = get_object_or_404(User, username=username)
            if target_user.profile.family != request.user.profile.family:
                return Response({'error': 'User not in your family.'}, status=status.HTTP_403_FORBIDDEN)

        stats = self._calculate_stats(target_user, start_dt, end_dt)
        return Response(stats, status=status.HTTP_200_OK)

    def _calculate_stats(self, user, start_dt, end_dt):
        expenses_qs = Expense.objects.filter(user=user, date__range=[start_dt, end_dt])
        incomes_qs = Income.objects.filter(recipient=user, date__range=[start_dt, end_dt])

        all_currencies = set(expenses_qs.values_list('currency', flat=True)) | \
                         set(incomes_qs.values_list('currency', flat=True))

        stats = {}
        for currency in all_currencies:
            curr_expenses = expenses_qs.filter(currency=currency)
            total_expense = curr_expenses.aggregate(sum=Sum('price'))['sum'] or 0
            total_income = incomes_qs.filter(currency=currency).aggregate(sum=Sum('amount'))['sum'] or 0

            category_stats = {}
            if total_expense > 0:
                for entry in curr_expenses.values('category').annotate(sum=Sum('price')):
                    percentage = (entry['sum'] / total_expense) * 100
                    category_stats[entry['category']] = round(percentage, 2)

            stats[currency] = {
                'total_expense': total_expense,
                'total_income': total_income,
                'category_percentages': category_stats
            }
        return stats

class ProviderUserListView(generics.ListAPIView):
    serializer_class = UserProfileForProviderSerializer
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def get_queryset(self):
        return User.objects.filter(
            profile__family=self.request.user.profile.family
        ).select_related('profile')

class ProviderUserExpensesView(ExpenseFilterMixin, generics.ListAPIView):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def get_queryset(self):
        queryset = Expense.objects.filter(
            user_id=self.kwargs['pk'], 
            user__profile__family=self.request.user.profile.family
        ).order_by('-date')
        return self.filter_expenses(queryset)

class FamilyCodeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        family = getattr(request.user.profile, 'family', None)
        if not family:
            return Response({'error': 'User is not assigned to any family.'}, status=status.HTTP_404_NOT_FOUND)

        return Response({
            'family_code': family.join_code,
            'family_name': family.name
        }, status=status.HTTP_200_OK)

class ExternalIncomeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ExternalIncomeSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response({'success': 'External income recorded.'}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ExternalIncomeDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self, pk, user):
        return get_object_or_404(ExternalIncome, pk=pk, recipient=user)

    def put(self, request, pk):
        income = self.get_object(pk, request.user)
        serializer = ExternalIncomeSerializer(income, data=request.data, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk):
        income = self.get_object(pk, request.user)
        serializer = ExternalIncomeSerializer(income, data=request.data, partial=True, context={'request': request})
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk):
        income = self.get_object(pk, request.user)
        income.delete()
        return Response({'success': 'External income deleted.'}, status=status.HTTP_204_NO_CONTENT)

class CombinedIncomeListView(generics.ListAPIView):
    serializer_class = UnifiedIncomeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        internal = Income.objects.filter(Q(sender=user) | Q(recipient=user))
        external = ExternalIncome.objects.filter(recipient=user)

        unified = [
            {
                "id": inc.id,
                "type": "internal",
                "sender": inc.sender.username,
                "recipient": inc.recipient.username,
                "source": None,
                "date": inc.date.date() if hasattr(inc.date, "date") else inc.date,
                "amount": inc.amount,
                "currency": inc.currency,
                "is_initial_balance": False,
            }
            for inc in internal
        ]

        unified.extend([
            {
                "id": ext.id,
                "type": "external",
                "sender": None,
                "recipient": ext.recipient.username,
                "source": ext.source,
                "date": ext.date,
                "amount": ext.amount,
                "currency": ext.currency,
                "is_initial_balance": ext.is_initial_balance,
            }
            for ext in external
        ])

        return sorted(unified, key=lambda x: x["date"], reverse=True)
