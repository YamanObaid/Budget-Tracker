from django.contrib.auth.models import User, Group
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from datetime import datetime, time
from django.utils import timezone
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.views.decorators.http import require_GET
from budget_api.permissions import IsProviderUser
from .models import Expense, ExternalIncome, Income, UserProfile, Family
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

class FamilyUsernamesAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, *args, **kwargs):
        try:
            family = request.user.profile.family
            usernames = list(User.objects.filter(
                profile__family=family, 
                is_staff=False
            ).exclude(
                username=request.user.username
            ).values_list('username', flat=True))
            return Response({
                'status': 'success',
                'usernames': usernames,
                'count': len(usernames)
            })
        
        except AttributeError:
            return Response({
                'status': 'error',
                'message': 'User profile or family not found.'
            }, status=404)
            
        except Exception as e:
            return Response({
                'status': 'error',
                'message': str(e)
            }, status=500)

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
        
        headers = self.get_success_headers(serializer.data)
        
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

        return Response(response_data, status=status.HTTP_201_CREATED, headers=headers)


class FamilyMemberListView(generics.ListAPIView):
    """
    Lists all members of the current user's family with their status.
    Only accessible by Providers.
    """
    serializer_class = FamilyMemberSerializer
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def get_queryset(self):
        return User.objects.filter(
            profile__family=self.request.user.profile.family
        ).order_by('username')

class ManageProviderRoleView(APIView):
    """
    Promote or Demote a user within the family.
    """
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def patch(self, request, pk):
        current_user = request.user
        serializer = ProviderRoleActionSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            target_user = User.objects.get(pk=pk)
        except User.DoesNotExist:
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        if current_user.profile.family != target_user.profile.family:
            return Response({"error": "You can only manage users in your own family."}, status=status.HTTP_403_FORBIDDEN)

        action = serializer.validated_data['action']
        provider_group, _ = Group.objects.get_or_create(name='providers')

        if action == 'promote':
            target_user.groups.add(provider_group)
            return Response({"success": f"{target_user.username} is now a Provider."}, status=status.HTTP_200_OK)

        elif action == 'demote':
            family_providers_count = User.objects.filter(
                profile__family=current_user.profile.family, 
                groups__name='providers'
            ).count()

            if family_providers_count <= 1 and target_user.groups.filter(name='providers').exists():
                 return Response(
                     {"error": "Cannot demote the last provider. Assign another provider first."}, 
                     status=status.HTTP_400_BAD_REQUEST
                 )
            
            target_user.groups.remove(provider_group)
            return Response({"success": f"{target_user.username} is no longer a Provider."}, status=status.HTTP_200_OK)


class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer

class ExpenseListCreateView(generics.ListCreateAPIView):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        queryset = Expense.objects.filter(user=user)
        
        category = self.request.query_params.get('category', None)
        start_date = self.request.query_params.get('startDate', None)
        end_date = self.request.query_params.get('endDate', None)
        search_query = self.request.query_params.get('search', None)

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

        return queryset.order_by('-date')
    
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
        user = self.request.user
        return Income.objects.filter(recipient=user)

class UserBalanceView(generics.RetrieveAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user.profile

class StatisticsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        requesting_user = request.user
        start_date = request.query_params.get('startDate')
        end_date = request.query_params.get('endDate')
        username = request.query_params.get('username')

        if not start_date or not end_date:
            return Response(
                {'error': 'startDate and endDate parameters are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except (TypeError, ValueError):
            return Response(
                {'error': 'Invalid date format. Expected YYYY-MM-DD.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        start_dt = timezone.make_aware(
            datetime.combine(start_date, time.min)
        )

        end_dt = timezone.make_aware(
            datetime.combine(end_date, time.max)
        )
        target_user = requesting_user

        if username:
            is_provider = requesting_user.groups.filter(name='providers').exists()

            if not is_provider:
                return Response(
                    {'error': 'You do not have permission to view other users statistics.'},
                    status=status.HTTP_403_FORBIDDEN
                )

            try:
                target_user = User.objects.select_related('profile').get(username=username)
            except User.DoesNotExist:
                return Response(
                    {'error': 'User not found.'},
                    status=status.HTTP_404_NOT_FOUND
                )
            provider_family = getattr(requesting_user.profile, 'family', None)
            target_family = getattr(target_user.profile, 'family', None)

            if not provider_family or provider_family != target_family:
                return Response(
                    {'error': 'User does not belong to your family.'},
                    status=status.HTTP_403_FORBIDDEN
                )
        expenses_qs = Expense.objects.filter(
            user=target_user,
            date__range=[start_dt, end_dt]
        )

        incomes_qs = Income.objects.filter(
            recipient=target_user,
            date__range=[start_dt, end_dt]
        )
        exp_currencies = expenses_qs.values_list('currency', flat=True).distinct()
        inc_currencies = incomes_qs.values_list('currency', flat=True).distinct()
        all_currencies = set(exp_currencies) | set(inc_currencies)

        stats = {}

        for currency in all_currencies:
            total_expense = (
                expenses_qs.filter(currency=currency)
                .aggregate(sum=Sum('price'))['sum'] or 0
            )

            total_income = (
                incomes_qs.filter(currency=currency)
                .aggregate(sum=Sum('amount'))['sum'] or 0
            )

            category_stats = {}
            if total_expense > 0:
                cat_aggregates = (
                    expenses_qs
                    .filter(currency=currency)
                    .values('category')
                    .annotate(sum=Sum('price'))
                )

                for entry in cat_aggregates:
                    percentage = (entry['sum'] / total_expense) * 100
                    category_stats[entry['category']] = round(percentage, 2)

            stats[currency] = {
                'total_expense': total_expense,
                'total_income': total_income,
                'category_percentages': category_stats
            }

        return Response(stats, status=status.HTTP_200_OK)
    
class ProviderUserListView(generics.ListAPIView):
    serializer_class = UserProfileForProviderSerializer
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def get_queryset(self):
        provider_family = self.request.user.profile.family
        return User.objects.filter(profile__family=provider_family).select_related('profile')

class ProviderUserExpensesView(generics.ListAPIView):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated, IsProviderUser]

    def get_queryset(self):
        provider_family = self.request.user.profile.family
        user_pk = self.kwargs['pk']
        queryset = Expense.objects.filter(user_id=user_pk, user__profile__family=provider_family)
        
        category = self.request.query_params.get('category', None)
        start_date = self.request.query_params.get('startDate', None)
        end_date = self.request.query_params.get('endDate', None)
        search_query = self.request.query_params.get('search', None)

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

        return queryset.order_by('-date')

class FamilyCodeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        profile = getattr(user, 'profile', None)
        family = getattr(profile, 'family', None)

        if not family:
            return Response(
                {'error': 'User is not assigned to any family.'},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(
            {'family_code': family.join_code,
             'family_name': family.name},
            status=status.HTTP_200_OK
        )

class ExternalIncomeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ExternalIncomeSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(
                {'success': 'External income recorded.'},
                status=status.HTTP_201_CREATED
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CombinedIncomeListView(generics.ListAPIView):
    serializer_class = UnifiedIncomeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        internal_incomes = Income.objects.filter(
            Q(sender=user) | Q(recipient=user)
        )

        external_incomes = ExternalIncome.objects.filter(
            recipient=user
        )

        unified = []

        for income in internal_incomes:
            unified.append({
                "id": income.id,
                "type": "internal",
                "sender": income.sender.username,
                "recipient": income.recipient.username,
                "source": None,
                "date": income.date.date() if hasattr(income.date, "date") else income.date,
                "amount": income.amount,
                "currency": income.currency,
                "is_initial_balance": False,
            })

        for income in external_incomes:
            unified.append({
                "id": income.id,
                "type": "external",
                "sender": None,
                "recipient": income.recipient.username,
                "source": income.source,
                "date": income.date,
                "amount": income.amount,
                "currency": income.currency,
                "is_initial_balance": income.is_initial_balance,
            })

        unified.sort(key=lambda x: x["date"], reverse=True)

        return unified