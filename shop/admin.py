import json
import logging

from django import forms
from django.contrib import admin, messages

from . import ml_search
from .models import Category, Product
from .models import CartItem, WishlistItem
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name')
    search_fields = ('name',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'category', 'part_type', 'price', 'created_at')
    list_filter = ('category', 'part_type')
    search_fields = ('name', 'description')

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        if db_field.name == 'part_type':
            meta = json.loads((ml_search.ARTIFACT_DIR / 'meta.json').read_text(encoding='utf-8'))
            return forms.ChoiceField(
                label='AI төрөл', required=False,
                choices=[('', '— зургаас автоматаар —')] + [(c, c.title()) for c in meta['classes']],
            )
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.image and (obj.vector_image != obj.image.name or not obj.part_type):
            try:
                ml_search.index_product(obj)
                messages.info(request, f'Зургийн вектор бодогдлоо. AI төрөл: {obj.part_type}')
            except Exception:
                logging.exception('index_product failed')
                messages.warning(request, 'Бараа хадгалагдсан ч вектор бодогдсонгүй. '
                                          'python manage.py index_products ажиллуулна уу.')


admin.site.register(CartItem)
admin.site.register(WishlistItem)
