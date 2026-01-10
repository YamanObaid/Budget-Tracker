from rest_framework import serializers
from django.contrib.auth.models import User, Group
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Expense, ExternalIncome, Income, UserProfile, Family

class FamilySerializer(serializers.ModelSerializer):
    class Meta:
        model = Family
        fields = ('id', 'name', 'join_code', 'created_at')
        read_only_fields = ('join_code', 'created_at')

class UserSerializer(serializers.ModelSerializer):
    family_code = serializers.CharField(write_only=True, required=False)
    family_name = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ('id', 'username', 'password', 'family_code', 'family_name')
        extra_kwargs = {'password': {'write_only': True}}

    def validate(self, data):
        has_code = bool(data.get('family_code'))
        has_name = bool(data.get('family_name'))

        if has_code == has_name:
            raise serializers.ValidationError(
                "You must provide either 'family_code' (to join) or 'family_name' (to create a new family)."
            )
        return data

    def create(self, validated_data):
        family_code = validated_data.pop('family_code', None)
        family_name = validated_data.pop('family_name', None)
        password = validated_data.pop('password')
        
        user = User.objects.create_user(
            username=validated_data['username'],
            password=password
        )

        if family_name:
            family = Family.objects.create(name=family_name)
            provider_group, _ = Group.objects.get_or_create(name='providers')
            user.groups.add(provider_group)
        else:
            try:
                family = Family.objects.get(join_code=family_code)
            except Family.DoesNotExist:
                user.delete()
                raise serializers.ValidationError({"family_code": "كود خاطئ"})

        user.profile.family = family
        user.profile.save()
        return user

class FamilyMemberSerializer(serializers.ModelSerializer):
    is_provider = serializers.SerializerMethodField()
    balance_overview = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'is_provider', 'balance_overview')

    def get_is_provider(self, obj):
        return obj.groups.filter(name='providers').exists()
    
    def get_balance_overview(self, obj):
        return obj.profile.balances

class ProviderRoleActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['promote', 'demote'])

class ExpenseSerializer(serializers.ModelSerializer):
    user = serializers.ReadOnlyField(source='user.username')

    class Meta:
        model = Expense
        fields = ('id', 'user', 'date', 'category', 'type', 'quantity', 'unit', 'price', 'currency')

class IncomeReceiveSerializer(serializers.ModelSerializer):
    sender_username = serializers.CharField(max_length=150, write_only=True)

    class Meta:
        model = Income
        fields = ['sender_username', 'amount', 'currency']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("يجب أن تكون القيمة موجبة.")
        return value

    def create(self, validated_data):
        sender_username = validated_data.pop('sender_username')
        try:
            sender = User.objects.get(username=sender_username)
        except User.DoesNotExist:
            raise serializers.ValidationError({'sender_username': 'Sender not found.'})
        
        recipient = self.context['request'].user
        
        if sender.profile.family != recipient.profile.family:
             raise serializers.ValidationError({'sender_username': 'Sender must be in the same family.'})

        if sender == recipient:
            raise serializers.ValidationError({'sender_username': 'Sender and recipient cannot be the same.'})

        return Income.objects.create(sender=sender, recipient=recipient, **validated_data)

class IncomeSerializer(serializers.ModelSerializer):
    sender = serializers.StringRelatedField()
    recipient = serializers.StringRelatedField()

    class Meta:
        model = Income
        fields = ('id', 'sender', 'recipient', 'date', 'amount', 'currency')

class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    balances = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = ('username', 'balances')

    def get_balances(self, obj):
        return obj.balances

class UserProfileForProviderSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'profile']

class MyTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['groups'] = list(self.user.groups.values_list('name', flat=True))
        return data

class ExternalIncomeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExternalIncome
        fields = ['id', 'amount', 'currency', 'source', 'date', 'is_initial_balance']
        read_only_fields = ['id']

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("يجب أن تكون القيمة موجبة.")
        return value

    def create(self, validated_data):
        return ExternalIncome.objects.create(
            recipient=self.context['request'].user,
            **validated_data
        )

class UnifiedIncomeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    type = serializers.CharField()
    sender = serializers.CharField(allow_null=True)
    recipient = serializers.CharField()
    source = serializers.CharField(allow_null=True)
    date = serializers.DateField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    currency = serializers.CharField()
    is_initial_balance = serializers.BooleanField(default=False)
