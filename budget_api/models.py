import secrets
from decimal import Decimal
from django.db import models
from django.contrib.auth.models import User
from django.db.models import Sum
from django.db.models.signals import post_save
from django.dispatch import receiver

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
        income_qs = Income.objects.filter(recipient=self.user)
        ext_income_qs = ExternalIncome.objects.filter(recipient=self.user)
        expense_qs = Expense.objects.filter(user=self.user)

        income_currencies = set(income_qs.values_list('currency', flat=True))
        ext_currencies = set(ext_income_qs.values_list('currency', flat=True))
        expense_currencies = set(expense_qs.values_list('currency', flat=True))

        all_currencies = income_currencies | ext_currencies | expense_currencies
        balance_data = {}

        for currency in all_currencies:
            internal_total = income_qs.filter(currency=currency).aggregate(t=Sum('amount'))['t'] or Decimal('0')
            external_total = ext_income_qs.filter(currency=currency).aggregate(t=Sum('amount'))['t'] or Decimal('0')
            expense_total = expense_qs.filter(currency=currency).aggregate(t=Sum('price'))['t'] or Decimal('0')

            balance_data[currency] = internal_total + external_total - expense_total

        return balance_data

class Expense(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expenses')
    date = models.DateField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    type = models.CharField(max_length=100)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, blank=True, null=True)
    price = models.DecimalField(max_digits=100, decimal_places=2)
    currency = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.type} ({self.currency})"

class Income(models.Model):
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_payments')
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='received_payments')
    date = models.DateTimeField(auto_now_add=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=100, default='ليرة سورية')

    def __str__(self):
        return f"{self.sender.username} to {self.recipient.username} - {self.amount} {self.currency}"

class ExternalIncome(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='external_incomes')
    source = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=100)
    date = models.DateField()
    is_initial_balance = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.recipient.username} +{self.amount} {self.currency} ({self.source})"

@receiver(post_save, sender=User)
def manage_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
    else:
        instance.profile.save()
