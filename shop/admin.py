from django.contrib import admin
from.models import Category, Product
from .models import CartItem, WishlistItem
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'price', 'created_at')
    list_filter = ('category',)
    search_fields = ('name', 'description')


admin.site.register(CartItem)
admin.site.register(WishlistItem)
