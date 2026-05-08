# Smart Recipe Generator

An AI-powered Django web application that lets you upload a photo of your ingredients, detects them using AI, and suggests delicious recipes you can cook right now.

![Smart Recipe Generator](https://img.shields.io/badge/Django-4.2-green)
![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![License](https://img.shields.io/badge/License-MIT-yellow)

## Features

- **AI-Powered Ingredient Detection** - Upload a photo of your fridge or pantry and let AI identify the ingredients
- **Editable Ingredients** - Review detected items, remove incorrect ones, or add missing ingredients manually
- **Smart Recipe Search** - Find recipes that match your available ingredients
- **Favorites System** - Save recipes you love for quick access later (stored in session)
- **Beautiful Light UI** - Modern, clean, responsive design with smooth animations
- **Drag & Drop Upload** - Easy image upload with preview
- **Loading States** - Friendly loading messages while AI processes your image
- **Responsive Design** - Works great on desktop, tablet, and mobile

## Tech Stack

- **Backend:** Django 4.2 (Python)
- **Frontend:** HTML, CSS, JavaScript (Django Templates)
- **AI API:** Hugging Face Inference API (object detection)
- **Recipe API:** Spoonacular API
- **Styling:** Custom CSS with CSS variables, gradients, and animations
- **Image Handling:** Pillow

## Project Structure

```
smart_recipe_generator/
├── smart_recipe_generator/      # Django project config
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── recipes/                     # Main Django app
│   ├── models.py                # UploadedImage model
│   ├── views.py                 # All view logic
│   ├── urls.py                  # URL routing
│   ├── forms.py                 # Image upload form
│   ├── utils.py                 # API integrations
│   ├── templates/recipes/       # HTML templates
│   │   ├── base.html
│   │   ├── upload.html
│   │   ├── ingredients.html
│   │   ├── results.html
│   │   ├── recipe_detail.html
│   │   └── favorites.html
│   └── static/recipes/          # CSS & JS
│       ├── css/style.css
│       └── js/main.js
├── media/                       # User uploads
├── .env                         # Environment variables
├── requirements.txt
└── manage.py
```

## Quick Start

### 1. Clone and Setup

```bash
cd smart_recipe_generator
python -m venv venv

# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment Variables

Copy `.env` and add your real API keys:

```bash
# Edit .env with your keys
AI_API_KEY=your_huggingface_token
RECIPE_API_KEY=your_spoonacular_key
```

**Getting API Keys:**
- **Hugging Face** (Free): https://huggingface.co/settings/tokens
- **Spoonacular** (Free tier): https://spoonacular.com/food-api/console#Dashboard

> **Note:** The app works without API keys using built-in mock data for demo purposes.

### 3. Run Database Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create Admin (Optional)

```bash
python manage.py createsuperuser
```

### 5. Run the Server

```bash
python manage.py runserver
```

Open your browser at: http://127.0.0.1:8000/

## How to Use

1. **Upload** - Take a photo of ingredients in your fridge/pantry and upload it
2. **Review** - The AI detects ingredients and shows them as editable chips
3. **Edit** - Add missing ingredients or remove incorrect ones
4. **Discover** - Click "Find Recipes" to get matching recipe suggestions
5. **Cook** - View detailed instructions, save favorites, and start cooking!

## Deployment (Render)

To deploy on Render:

1. Create a new Web Service on Render
2. Connect your GitHub repository
3. Set environment variables in Render dashboard:
   - `DJANGO_SECRET_KEY` - Generate a random secret key
   - `DJANGO_DEBUG` = `False`
   - `DJANGO_ALLOWED_HOSTS` = `your-app-name.onrender.com`
   - `AI_API_KEY` = your Hugging Face token
   - `RECIPE_API_KEY` = your Spoonacular key
4. Build Command: `pip install -r requirements.txt`
5. Start Command: `gunicorn smart_recipe_generator.wsgi:application`
6. Add a PostgreSQL database for production use

## Deployment (Vercel)

This project now includes Vercel-ready configuration files:

- `vercel.json` for routing/build
- `api/index.py` as the Django serverless entrypoint

### Steps

1. Push this project to GitHub.
2. In Vercel, click **Add New Project** and import the repository.
3. In Project Settings -> Environment Variables, set:
   - `DJANGO_SECRET_KEY` = strong random secret
   - `DJANGO_DEBUG` = `False`
   - `DJANGO_ALLOWED_HOSTS` = your domain(s), for example `your-app.vercel.app`
   - `AI_API_KEY` = your Hugging Face token (optional)
   - `RECIPE_API_KEY` = your Spoonacular key (optional)
4. Deploy. Vercel will run the build command from `vercel.json`:
   - `python manage.py collectstatic --noinput`

### Important runtime notes on Vercel

- Static files are served via WhiteNoise.
- Uploaded images are stored in temporary serverless storage (`/tmp`) and are not persistent.
- Session storage uses signed cookies on Vercel to avoid database writes.

## Environment Variables Reference

| Variable | Description | Required |
|----------|-------------|----------|
| `DJANGO_SECRET_KEY` | Random secret for Django | Yes |
| `DJANGO_DEBUG` | `True` or `False` | No (default: True) |
| `DJANGO_ALLOWED_HOSTS` | Comma-separated hosts | No |
| `AI_API_KEY` | Hugging Face API token | No (uses mock data) |
| `RECIPE_API_KEY` | Spoonacular API key | No (uses mock data) |

## Customization

- **Colors:** Edit CSS variables in `recipes/static/recipes/css/style.css`
- **Mock Recipes:** Edit `get_mock_recipes()` in `recipes/utils.py`
- **Mock Ingredients:** Edit `get_mock_ingredients()` in `recipes/utils.py`

## API Integration Details

### Ingredient Detection (Hugging Face)
The app uses the Hugging Face Inference API with a DETR object detection model. Detected objects are filtered against a curated list of common food ingredients.

### Recipe Search (Spoonacular)
The app uses Spoonacular's `findByIngredients` endpoint to search for recipes that maximize the use of provided ingredients.

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Images not displaying | Check `MEDIA_URL` and `MEDIA_ROOT` in settings |
| API errors | Verify your API keys in `.env` |
| Static files not loading | Run `python manage.py collectstatic` |
| Upload fails | Ensure `media/` directory exists and is writable |

## License

MIT License - feel free to use for personal or commercial projects.

---

Built with Django, love, and a little bit of AI magic.
