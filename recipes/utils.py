"""
Utility functions for AI and Recipe API integrations.
Handles external API calls with proper error handling and fallbacks.
"""
import os
import json
import base64
import requests
from typing import List, Dict, Optional
from django.conf import settings


# Common food ingredients to filter detection results
COMMON_INGREDIENTS = {
    'apple', 'banana', 'orange', 'lemon', 'lime', 'grape', 'berry', 'strawberry',
    'blueberry', 'raspberry', 'blackberry', 'watermelon', 'melon', 'peach', 'pear',
    'plum', 'cherry', 'mango', 'pineapple', 'kiwi', 'avocado', 'coconut', 'pomegranate',
    'tomato', 'potato', 'carrot', 'onion', 'garlic', 'ginger', 'lettuce', 'spinach',
    'kale', 'cabbage', 'broccoli', 'cauliflower', 'asparagus', 'celery', 'cucumber',
    'zucchini', 'eggplant', 'pepper', 'bell pepper', 'chili', 'corn', 'peas', 'beans',
    'green beans', 'mushroom', 'pumpkin', 'squash', 'radish', 'beet', 'turnip',
    'sweet potato', 'yam', 'rice', 'pasta', 'noodle', 'bread', 'flour', 'egg',
    'milk', 'cheese', 'butter', 'cream', 'yogurt', 'chicken', 'beef', 'pork', 'lamb',
    'fish', 'salmon', 'tuna', 'shrimp', 'crab', 'lobster', 'tofu', 'tempeh',
    'oil', 'olive oil', 'vinegar', 'soy sauce', 'sugar', 'salt', 'pepper spice',
    'honey', 'herb', 'basil', 'parsley', 'cilantro', 'mint', 'rosemary', 'thyme',
    'oregano', 'cinnamon', 'cumin', 'turmeric', 'paprika', 'chili powder',
    'peanut', 'almond', 'cashew', 'walnut', 'seed', 'sesame', 'chia', 'flax',
}

# Ingredient synonyms mapping for cleaning
INGREDIENT_SYNONYMS = {
    'bell pepper': 'bell pepper',
    'red pepper': 'bell pepper',
    'green pepper': 'bell pepper',
    'yellow pepper': 'bell pepper',
    'sweet pepper': 'bell pepper',
    'cilantro': 'cilantro',
    'coriander': 'cilantro',
}


def detect_ingredients_from_image(image_path: str) -> List[str]:
    """
    Detect ingredients from an image using Hugging Face Inference API.
    Falls back to mock data if API key is not configured or request fails.

    Args:
        image_path: Absolute path to the uploaded image

    Returns:
        List of detected ingredient names
    """
    api_key = getattr(settings, 'AI_API_KEY', '')

    if not api_key:
        # Return mock ingredients for demo when no API key is set
        return get_mock_ingredients()

    try:
        # Use Hugging Face Inference API for object detection
        api_url = getattr(settings, 'HUGGINGFACE_API_URL', 
                          'https://api-inference.huggingface.co/models/facebook/detr-resnet-50')

        headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/octet-stream'
        }

        with open(image_path, 'rb') as img_file:
            response = requests.post(
                api_url,
                headers=headers,
                data=img_file,
                timeout=30
            )

        if response.status_code != 200:
            raise Exception(f"API returned status {response.status_code}")

        results = response.json()
        ingredients = extract_ingredients_from_detection(results)

        if not ingredients:
            return get_mock_ingredients()

        return ingredients

    except Exception as e:
        # Log error in production; return mock data for demo
        print(f"AI Detection Error: {str(e)}")
        return get_mock_ingredients()


def extract_ingredients_from_detection(api_results: List[Dict]) -> List[str]:
    """
    Extract food ingredient names from detection API response.
    Filters non-food items and cleans labels.
    """
    detected = set()

    for result in api_results:
        if isinstance(result, dict):
            label = result.get('label', '').lower().strip()
            score = result.get('score', 0)

            # Only include high-confidence detections
            if score < 0.3:
                continue

            # Clean and check if it's a food ingredient
            clean_label = clean_ingredient_name(label)
            if is_food_ingredient(clean_label):
                # Map synonyms
                canonical = INGREDIENT_SYNONYMS.get(clean_label, clean_label)
                detected.add(canonical)

    return sorted(list(detected))


def clean_ingredient_name(label: str) -> str:
    """Clean and normalize an ingredient label."""
    # Remove numbers and common suffixes
    label = label.replace('_', ' ').replace('-', ' ')

    # Remove pluralization for common cases
    if label.endswith('es') and len(label) > 3:
        label = label[:-2]
    elif label.endswith('s') and len(label) > 3:
        label = label[:-1]

    return label.strip()


def is_food_ingredient(label: str) -> bool:
    """Check if a detected label is likely a food ingredient."""
    if not label or len(label) < 2:
        return False

    # Direct match
    if label in COMMON_INGREDIENTS:
        return True

    # Partial match for compound ingredients
    for ingredient in COMMON_INGREDIENTS:
        if ingredient in label or label in ingredient:
            return True

    return False


def get_mock_ingredients() -> List[str]:
    """Return mock ingredients for demo/testing without API keys."""
    return [
        'tomato',
        'onion',
        'garlic',
        'bell pepper',
        'chicken',
        'egg',
        'rice',
        'carrot',
        'potato',
        'spinach',
    ]


def find_recipes_by_ingredients(ingredients: List[str], number: int = 6) -> List[Dict]:
    """
    Find recipes using Spoonacular API by ingredients.
    Falls back to mock recipes if API key is not available.

    Args:
        ingredients: List of ingredient names
        number: Number of recipes to return

    Returns:
        List of recipe dictionaries
    """
    api_key = getattr(settings, 'RECIPE_API_KEY', '')

    if not api_key:
        return get_mock_recipes(ingredients)

    try:
        base_url = getattr(settings, 'SPOONACULAR_BASE_URL', 'https://api.spoonacular.com')
        ingredients_str = ','.join(ingredients)

        url = f"{base_url}/recipes/findByIngredients"
        params = {
            'ingredients': ingredients_str,
            'number': number,
            'ranking': 1,
            'ignorePantry': True,
            'apiKey': api_key,
        }

        response = requests.get(url, params=params, timeout=30)

        if response.status_code != 200:
            raise Exception(f"API returned status {response.status_code}: {response.text}")

        recipes = response.json()

        # Fetch detailed info for each recipe
        detailed_recipes = []
        for recipe in recipes[:number]:
            detail = get_recipe_details(recipe['id'])
            if detail:
                detailed_recipes.append(detail)

        return detailed_recipes if detailed_recipes else get_mock_recipes(ingredients)

    except Exception as e:
        print(f"Recipe API Error: {str(e)}")
        return get_mock_recipes(ingredients)


def get_recipe_details(recipe_id: int) -> Optional[Dict]:
    """Fetch detailed recipe information from Spoonacular."""
    api_key = getattr(settings, 'RECIPE_API_KEY', '')

    if not api_key:
        return None

    try:
        base_url = getattr(settings, 'SPOONACULAR_BASE_URL', 'https://api.spoonacular.com')
        url = f"{base_url}/recipes/{recipe_id}/information"
        params = {'apiKey': api_key}

        response = requests.get(url, params=params, timeout=30)

        if response.status_code != 200:
            return None

        data = response.json()

        return {
            'id': data.get('id'),
            'title': data.get('title', 'Unknown Recipe'),
            'image': data.get('image', ''),
            'readyInMinutes': data.get('readyInMinutes', 30),
            'servings': data.get('servings', 2),
            'sourceUrl': data.get('sourceUrl', ''),
            'instructions': clean_instructions(data.get('instructions', '')),
            'ingredients': [
                {
                    'name': ing.get('name', ''),
                    'amount': ing.get('amount', 0),
                    'unit': ing.get('unit', ''),
                    'original': ing.get('original', ''),
                }
                for ing in data.get('extendedIngredients', [])
            ],
            'summary': clean_html(data.get('summary', '')),
            'healthScore': data.get('healthScore', 0),
        }

    except Exception as e:
        print(f"Recipe Detail Error: {str(e)}")
        return None


def clean_instructions(instructions: str) -> List[str]:
    """Split and clean recipe instructions."""
    if not instructions:
        return ['No instructions available.']

    # Remove HTML tags
    import re
    text = re.sub(r'<[^>]+>', '', instructions)

    # Split into steps
    steps = []
    for line in text.split('.'):
        line = line.strip()
        if line and len(line) > 10:
            steps.append(line + '.')

    return steps if steps else ['No instructions available.']


def clean_html(text: str) -> str:
    """Remove HTML tags from text."""
    import re
    return re.sub(r'<[^>]+>', '', text)


def get_mock_recipes(ingredients: List[str]) -> List[Dict]:
    """Return mock recipes for demo/testing without API keys."""
    return [
        {
            'id': 1,
            'title': 'Classic Vegetable Stir Fry',
            'image': 'https://spoonacular.com/recipeImages/595736-556x370.jpg',
            'readyInMinutes': 25,
            'servings': 2,
            'sourceUrl': '#',
            'instructions': [
                'Heat oil in a large wok or skillet over medium-high heat.',
                'Add onion and garlic, stir fry for 1 minute until fragrant.',
                'Add bell pepper, carrot, and broccoli. Stir fry for 3-4 minutes.',
                'Add soy sauce and toss everything together.',
                'Serve hot over steamed rice or noodles.',
            ],
            'ingredients': [
                {'name': 'onion', 'amount': 1, 'unit': 'medium', 'original': '1 medium onion'},
                {'name': 'garlic', 'amount': 2, 'unit': 'cloves', 'original': '2 cloves garlic'},
                {'name': 'bell pepper', 'amount': 1, 'unit': '', 'original': '1 bell pepper'},
                {'name': 'carrot', 'amount': 2, 'unit': '', 'original': '2 carrots'},
                {'name': 'soy sauce', 'amount': 2, 'unit': 'tbsp', 'original': '2 tbsp soy sauce'},
                {'name': 'oil', 'amount': 1, 'unit': 'tbsp', 'original': '1 tbsp oil'},
            ],
            'summary': 'A quick and healthy vegetable stir fry perfect for weeknight dinners.',
            'healthScore': 85,
        },
        {
            'id': 2,
            'title': 'Hearty Chicken and Rice Soup',
            'image': 'https://spoonacular.com/recipeImages/716429-556x370.jpg',
            'readyInMinutes': 45,
            'servings': 4,
            'sourceUrl': '#',
            'instructions': [
                'In a large pot, bring chicken broth to a boil.',
                'Add diced chicken and cook for 5 minutes.',
                'Add chopped carrots, celery, and onion.',
                'Stir in rice and reduce heat to low.',
                'Simmer for 20-25 minutes until rice is tender.',
                'Season with salt, pepper, and fresh herbs.',
            ],
            'ingredients': [
                {'name': 'chicken', 'amount': 2, 'unit': 'breasts', 'original': '2 chicken breasts'},
                {'name': 'rice', 'amount': 1, 'unit': 'cup', 'original': '1 cup rice'},
                {'name': 'carrot', 'amount': 3, 'unit': '', 'original': '3 carrots'},
                {'name': 'onion', 'amount': 1, 'unit': 'medium', 'original': '1 medium onion'},
                {'name': 'celery', 'amount': 2, 'unit': 'stalks', 'original': '2 celery stalks'},
                {'name': 'chicken broth', 'amount': 6, 'unit': 'cups', 'original': '6 cups chicken broth'},
            ],
            'summary': 'Comforting chicken soup loaded with vegetables and rice.',
            'healthScore': 90,
        },
        {
            'id': 3,
            'title': 'Garden Fresh Omelette',
            'image': 'https://spoonacular.com/recipeImages/715538-556x370.jpg',
            'readyInMinutes': 15,
            'servings': 1,
            'sourceUrl': '#',
            'instructions': [
                'Crack eggs into a bowl and whisk with a pinch of salt and pepper.',
                'Heat butter in a non-stick skillet over medium heat.',
                'Pour in eggs and let them set slightly.',
                'Add chopped tomato, spinach, and cheese to one half.',
                'Fold the omelette and cook for another minute.',
                'Slide onto a plate and serve immediately.',
            ],
            'ingredients': [
                {'name': 'egg', 'amount': 3, 'unit': '', 'original': '3 eggs'},
                {'name': 'tomato', 'amount': 1, 'unit': 'medium', 'original': '1 medium tomato'},
                {'name': 'spinach', 'amount': 1, 'unit': 'handful', 'original': '1 handful spinach'},
                {'name': 'cheese', 'amount': 0.5, 'unit': 'cup', 'original': '1/2 cup cheese'},
                {'name': 'butter', 'amount': 1, 'unit': 'tbsp', 'original': '1 tbsp butter'},
            ],
            'summary': 'A fluffy omelette packed with fresh garden vegetables.',
            'healthScore': 78,
        },
        {
            'id': 4,
            'title': 'Garlic Butter Shrimp and Vegetables',
            'image': 'https://spoonacular.com/recipeImages/644387-556x370.jpg',
            'readyInMinutes': 20,
            'servings': 2,
            'sourceUrl': '#',
            'instructions': [
                'Melt butter in a large skillet over medium heat.',
                'Add minced garlic and sauté for 30 seconds.',
                'Add shrimp and cook for 2-3 minutes per side.',
                'Toss in zucchini and bell pepper slices.',
                'Cook for another 3-4 minutes until vegetables are tender.',
                'Squeeze fresh lemon juice over everything before serving.',
            ],
            'ingredients': [
                {'name': 'shrimp', 'amount': 1, 'unit': 'lb', 'original': '1 lb shrimp'},
                {'name': 'garlic', 'amount': 4, 'unit': 'cloves', 'original': '4 cloves garlic'},
                {'name': 'butter', 'amount': 3, 'unit': 'tbsp', 'original': '3 tbsp butter'},
                {'name': 'zucchini', 'amount': 1, 'unit': 'medium', 'original': '1 medium zucchini'},
                {'name': 'bell pepper', 'amount': 1, 'unit': '', 'original': '1 bell pepper'},
                {'name': 'lemon', 'amount': 0.5, 'unit': '', 'original': '1/2 lemon'},
            ],
            'summary': 'Quick and flavorful shrimp dish with garlic butter and fresh vegetables.',
            'healthScore': 82,
        },
    ]
