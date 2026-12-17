from django.core.management.base import BaseCommand

from shop import ml_search
from shop.models import Product


class Command(BaseCommand):
    help = 'Барааны зургуудыг вектор болгоно.'

    def add_arguments(self, parser):
        parser.add_argument('--all', action='store_true', help='Бүх барааг дахин бодох')

    def handle(self, *args, **options):
        for product in Product.objects.order_by('id'):
            if not product.image:
                self.stdout.write(f'{product.id:>4}  ЗУРАГГҮЙ     {product.name}')
                continue
            if product.clip_vector and product.vector_image == product.image.name and not options['all']:
                continue
            auto = not product.part_type
            try:
                ml_search.index_product(product)
            except OSError as e:
                self.stderr.write(f'{product.id:>4}  АЛДАА  {product.name}: {e}')
                continue
            note = '  <- автоматаар, шалгаарай' if auto else ''
            self.stdout.write(f'{product.id:>4}  {product.part_type:<22} {product.name}{note}')
        self.stdout.write('Дууслаа.')