from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from decimal import Decimal
from django.db.models import Sum
import secrets

class Family(models.Model):
    name = models.CharField(max_length=100, unique=True)
    join_code = models.CharField(max_length=10, unique=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.join_code:
            while True:
                code = secrets.token_hex(4).upper()
                if not Family.objects.filter(join_code=code).exists():
                    self.join_code = code
                    break
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    family = models.ForeignKey(Family, on_delete=models.CASCADE, related_name='members', null=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

    @property
    def balances(self):
        income_currencies = set(
            Income.objects.filter(recipient=self.user)
            .values_list('currency', flat=True)
        ) | set(
            ExternalIncome.objects.filter(recipient=self.user)
            .values_list('currency', flat=True)
        )

        expense_currencies = set(
            Expense.objects.filter(user=self.user)
            .values_list('currency', flat=True)
        )

        all_currencies = income_currencies | expense_currencies
        balance_data = {}

        for currency in all_currencies:
            internal_income = (
                Income.objects.filter(
                    recipient=self.user, currency=currency
                ).aggregate(total=Sum('amount'))['total']
                or Decimal('0')
            )

            external_income = (
                ExternalIncome.objects.filter(
                    recipient=self.user, currency=currency
                ).aggregate(total=Sum('amount'))['total']
                or Decimal('0')
            )

            expenses = (
                Expense.objects.filter(
                    user=self.user, currency=currency
                ).aggregate(total=Sum('price'))['total']
                or Decimal('0')
            )

            balance_data[currency] = internal_income + external_income - expenses

        return balance_data

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    instance.profile.save()

class Expense(models.Model):
    CATEGORY_CHOICES = [
        ('بقالة', 'بقالة'),
        ('مواصلات', 'مواصلات'),
        ('ملابس', 'ملابس'),
        ('وقود', 'وقود'),
        ('تسالي', 'تسالي'),
        ('فواتير', 'فواتير'),
        ('صيدلية', 'صيدلية'),
        ('مأكولات ومشروبات', 'مأكولات ومشروبات'),
        ('رصيد هاتف', 'رصيد هاتف'),
        ('أغراض شخصية', 'أغراض شخصية'),
        ('غير ذلك', 'غير ذلك'),
        ('دفعة إلى فرد من العائلة', 'دفعة إلى فرد من العائلة'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expenses')
    date = models.DateField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    type = models.CharField(max_length=100, help_text="The name of the expense, e.g., 'Apples'")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1.00)
    unit = models.CharField(max_length=20, blank=True, null=True, help_text="e.g., 'kg', 'item', 'liter'")
    price = models.DecimalField(max_digits=100, decimal_places=2, help_text="Total cost of the expense")
    currency = models.CharField(max_length=100, blank=True, null=True, help_text="Currency code e.g. USD, SYP")

    def __str__(self):
        return f"{self.user.username} - {self.type} ({self.currency})"

class Income(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_payments')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_payments')
    date = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=100, default='USD', help_text="Currency code e.g. USD, SYP")

    def __str__(self):
        return f"{self.sender.username} to {self.recipient.username} - {self.amount} {self.currency}"

class ExternalIncome(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='external_incomes')
    source = models.CharField(max_length=255, help_text="Income source, e.g. Salary, Gift, Initial Balance")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=100, help_text="Currency code e.g. USD, SYP")
    date = models.DateField()
    is_initial_balance = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.recipient.username} +{self.amount} {self.currency} ({self.source})"