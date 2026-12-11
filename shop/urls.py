from django.urls import path
from . import views
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('', views.home, name='home'),
    path('product/<int:id>/', views.product_detail, name='product_detail'),
    path('shopping/', views.shopping, name='shopping'),
    path('search/', views.search_result, name='search_result'),
    path('about/', views.about, name="about"),

    #account
    path('account/', views.account, name='account'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(
        template_name='shop/login.html',
        redirect_authenticated_user=True,
    ), name='login'),

    
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('category/<int:id>/', views.category_detail, name="category_detail"),

    path('cart/add/<int:id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<int:item_id>/', views.remove_cart_item, name='remove_cart_item'),
    path('wishlist/toggle/<int:id>/', views.toggle_wishlist, name='toggle_wishlist'),

    path('image-search/', views.image_search, name='image_search'),

]