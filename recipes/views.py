import json
import os
from pathlib import Path
from uuid import uuid4
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods, require_POST
from django.contrib import messages
from django.urls import reverse
from django.core.files.storage import default_storage
from django.utils import timezone

from .forms import ImageUploadForm, IngredientForm
from .models import UploadedImage
from .utils import detect_ingredients_from_image, find_recipes_by_ingredients, get_recipe_details


def home_view(request):
    """
    Landing page with image upload form.
    Clears previous session data for fresh start.
    """
    # Clear previous session recipe data for fresh start
    if 'detected_ingredients' in request.session:
        del request.session['detected_ingredients']
    if 'current_recipes' in request.session:
        del request.session['current_recipes']

    form = ImageUploadForm()
    context = {
        'form': form,
    }
    return render(request, 'recipes/upload.html', context)


@require_http_methods(["POST"])
def process_image_ajax(request):
    """
    AJAX endpoint for image upload and ingredient detection.
    Returns detected ingredients as JSON.
    """
    form = ImageUploadForm(request.POST, request.FILES)

    if not form.is_valid():
        errors = []
        for field, error_list in form.errors.items():
            for error in error_list:
                errors.append(str(error))
        return JsonResponse({
            'success': False,
            'error': ' '.join(errors) if errors else 'Invalid upload.'
        }, status=400)

    try:
        is_vercel = os.getenv('VERCEL') == '1'

        if is_vercel:
            image_file = form.cleaned_data['image']
            now = timezone.now()
            ext = Path(image_file.name).suffix or '.jpg'
            storage_path = (
                f"uploads/{now.year}/{now.month:02d}/{now.day:02d}/"
                f"{uuid4().hex}{ext}"
            )
            saved_name = default_storage.save(storage_path, image_file)
            image_path = default_storage.path(saved_name)
            image_url = default_storage.url(saved_name)
            uploaded_id = None
        else:
            uploaded = form.save()
            image_path = uploaded.image.path
            image_url = uploaded.image.url
            uploaded_id = uploaded.id

        # Detect ingredients using AI
        ingredients = detect_ingredients_from_image(image_path)

        if not ingredients:
            return JsonResponse({
                'success': False,
                'error': 'No ingredients detected. Try uploading a clearer image of food items.'
            })

        # Store in session
        request.session['detected_ingredients'] = ingredients
        request.session['uploaded_image_url'] = image_url
        request.session['uploaded_image_id'] = uploaded_id

        return JsonResponse({
            'success': True,
            'ingredients': ingredients,
            'image_url': image_url,
            'message': f'Detected {len(ingredients)} ingredient(s)!'
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Processing failed: {str(e)}'
        }, status=500)


def ingredients_view(request):
    """
    Display detected ingredients with edit capability.
    Allows users to modify the ingredient list before searching recipes.
    """
    ingredients = request.session.get('detected_ingredients', [])
    image_url = request.session.get('uploaded_image_url', '')

    if not ingredients and request.method != 'POST':
        messages.warning(request, 'No ingredients found. Please upload an image first.')
        return redirect('recipes:home')

    if request.method == 'POST':
        # Handle ingredient list updates from form
        raw_input = request.POST.get('ingredients', '')
        # Parse comma-separated or newline-separated ingredients
        ingredients = [
            ing.strip().lower()
            for ing in raw_input.replace(',', '\n').split('\n')
            if ing.strip()
        ]

        # Remove duplicates while preserving order
        seen = set()
        unique_ingredients = []
        for ing in ingredients:
            if ing not in seen:
                seen.add(ing)
                unique_ingredients.append(ing)

        request.session['detected_ingredients'] = unique_ingredients

        # Check if user wants to find recipes
        if 'find_recipes' in request.POST:
            return redirect('recipes:find_recipes')

    context = {
        'ingredients': ingredients,
        'image_url': image_url,
        'ingredients_json': json.dumps(ingredients),
    }
    return render(request, 'recipes/ingredients.html', context)


@require_http_methods(["POST"])
def update_ingredients_ajax(request):
    """
    AJAX endpoint to update ingredients list from JS editor.
    """
    try:
        data = json.loads(request.body)
        ingredients = data.get('ingredients', [])

        # Validate and clean
        cleaned = []
        for ing in ingredients:
            ing = str(ing).strip().lower()
            if ing and len(ing) < 100:
                cleaned.append(ing)

        request.session['detected_ingredients'] = cleaned

        return JsonResponse({
            'success': True,
            'ingredients': cleaned,
            'count': len(cleaned)
        })
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'error': 'Invalid data format.'
        }, status=400)
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


def find_recipes_view(request):
    """
    Search for recipes using the current ingredient list.
    Stores results in session for detail views.
    """
    ingredients = request.session.get('detected_ingredients', [])

    if not ingredients:
        messages.warning(request, 'Please add ingredients first.')
        return redirect('recipes:ingredients')

    try:
        recipes = find_recipes_by_ingredients(ingredients, number=8)

        if not recipes:
            messages.info(request, 'No recipes found with these ingredients. Try adding more common items.')

        # Store recipes in session for favorites/detail views
        request.session['current_recipes'] = recipes

        # Get favorites for heart icons
        favorites = request.session.get('favorite_recipes', [])
        favorite_ids = [f['id'] for f in favorites]

        context = {
            'recipes': recipes,
            'ingredients': ingredients,
            'favorite_ids': favorite_ids,
            'has_api_key': bool(request.session.get('RECIPE_API_KEY', '')),
        }
        return render(request, 'recipes/results.html', context)

    except Exception as e:
        messages.error(request, f'Could not fetch recipes: {str(e)}')
        return redirect('recipes:ingredients')


def recipe_detail_view(request, recipe_id):
    """
    Display detailed recipe information.
    First checks session cache, then tries API.
    """
    recipes = request.session.get('current_recipes', [])
    recipe = None

    # Try to find in session cache
    for r in recipes:
        if str(r.get('id')) == str(recipe_id):
            recipe = r
            break

    # If not in session, try API
    if not recipe:
        try:
            recipe_id_int = int(recipe_id)
            recipe = get_recipe_details(recipe_id_int)
        except (ValueError, TypeError):
            pass

    if not recipe:
        messages.error(request, 'Recipe not found.')
        return redirect('recipes:find_recipes')

    # Check if in favorites
    favorites = request.session.get('favorite_recipes', [])
    is_favorite = any(str(f.get('id')) == str(recipe_id) for f in favorites)

    context = {
        'recipe': recipe,
        'is_favorite': is_favorite,
    }
    return render(request, 'recipes/recipe_detail.html', context)


@require_POST
def toggle_favorite_ajax(request):
    """
    AJAX endpoint to add/remove recipe from session-based favorites.
    """
    try:
        data = json.loads(request.body)
        recipe_id = data.get('recipe_id')
        recipe_data = data.get('recipe_data', {})

        if not recipe_id:
            return JsonResponse({'success': False, 'error': 'Recipe ID required.'}, status=400)

        favorites = request.session.get('favorite_recipes', [])

        # Check if already in favorites
        existing_index = None
        for i, fav in enumerate(favorites):
            if str(fav.get('id')) == str(recipe_id):
                existing_index = i
                break

        if existing_index is not None:
            # Remove from favorites
            favorites.pop(existing_index)
            is_favorite = False
        else:
            # Add to favorites (store minimal data)
            favorites.append({
                'id': recipe_id,
                'title': recipe_data.get('title', 'Recipe'),
                'image': recipe_data.get('image', ''),
                'readyInMinutes': recipe_data.get('readyInMinutes', 30),
            })
            is_favorite = True

        request.session['favorite_recipes'] = favorites
        request.session.modified = True

        return JsonResponse({
            'success': True,
            'is_favorite': is_favorite,
            'total_favorites': len(favorites)
        })

    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON.'}, status=400)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=500)


def favorites_view(request):
    """
    Display all favorite recipes stored in session.
    """
    favorites = request.session.get('favorite_recipes', [])
    context = {
        'favorites': favorites,
    }
    return render(request, 'recipes/favorites.html', context)


def clear_session_view(request):
    """Clear all session data and redirect home."""
    keys_to_clear = [
        'detected_ingredients', 'current_recipes', 'uploaded_image_url',
        'uploaded_image_id'
    ]
    for key in keys_to_clear:
        if key in request.session:
            del request.session[key]

    messages.success(request, 'Session cleared. Start fresh!')
    return redirect('recipes:home')
