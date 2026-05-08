from django.urls import path
from . import views

app_name = 'recipes'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('upload/', views.process_image_ajax, name='upload_ajax'),
    path('ingredients/', views.ingredients_view, name='ingredients'),
    path('ingredients/update/', views.update_ingredients_ajax, name='update_ingredients_ajax'),
    path('recipes/', views.find_recipes_view, name='find_recipes'),
    path('recipes/<str:recipe_id>/', views.recipe_detail_view, name='recipe_detail'),
    path('favorites/', views.favorites_view, name='favorites'),
    path('favorites/toggle/', views.toggle_favorite_ajax, name='toggle_favorite_ajax'),
    path('clear/', views.clear_session_view, name='clear_session'),
]
