from django.contrib import admin
from .models import Family, UserProfile, Expense, Income

@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = ('name', 'join_code', 'created_at')
    search_fields = ('name', 'join_code')
    readonly_fields = ('join_code', 'created_at')

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'family', 'get_balances_display')
    search_fields = ('user__username', 'family__name')
    list_filter = ('family',)
    
    def get_balances_display(self, obj):
        # Helper to show balances in the admin list
        # Returns a string like: "USD: 100.00 | EUR: 50.00"
        balances = obj.balances
        if not balances:
            return "0"
        return " | ".join([f"{curr}: {amt}" for curr, amt in balances.items()])
    get_balances_display.short_description = 'Balances'

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('user', 'type', 'price', 'currency', 'category', 'date')
    list_filter = ('currency', 'category', 'date', 'user')
    search_fields = ('type', 'user__username')
    date_hierarchy = 'date'

@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ('sender', 'recipient', 'amount', 'currency', 'date')
    list_filter = ('currency', 'date', 'sender', 'recipient')
    search_fields = ('sender__username', 'recipient__username')
    date_hierarchy = 'date'
