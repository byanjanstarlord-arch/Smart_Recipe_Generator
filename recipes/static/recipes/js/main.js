/**
 * Smart Recipe Generator - Main JavaScript
 * Handles upload, drag-drop, ingredient editing, favorites, and UI interactions
 */

// ============================================
// GLOBAL UTILITIES
// ============================================
function getCSRFToken() {
    const input = document.querySelector('[name=csrfmiddlewaretoken]');
    return input ? input.value : (typeof csrfToken !== 'undefined' ? csrfToken : '');
}

function showLoading(text, subtext) {
    const overlay = document.getElementById('loadingOverlay');
    const textEl = document.getElementById('loadingText');
    const subtextEl = document.getElementById('loadingSubtext');
    if (overlay) {
        if (text) textEl.textContent = text;
        if (subtext) subtextEl.textContent = subtext;
        overlay.classList.add('active');
    }
}

function hideLoading() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) overlay.classList.remove('active');
}

// Auto-dismiss messages after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const messages = document.querySelectorAll('.message');
    messages.forEach(msg => {
        setTimeout(() => {
            msg.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
            msg.style.opacity = '0';
            msg.style.transform = 'translateX(20px)';
            setTimeout(() => msg.remove(), 300);
        }, 5000);
    });
});

// Mobile menu toggle
document.addEventListener('DOMContentLoaded', function() {
    const menuBtn = document.getElementById('mobileMenuBtn');
    const mobileMenu = document.getElementById('mobileMenu');
    if (menuBtn && mobileMenu) {
        menuBtn.addEventListener('click', function() {
            mobileMenu.classList.toggle('open');
        });
    }
});

// Update nav favorite count
document.addEventListener('DOMContentLoaded', function() {
    updateNavFavCount();
});

function updateNavFavCount() {
    const badge = document.getElementById('nav-fav-count');
    // We can't easily get session count from JS without an API call,
    // so we'll just check if favorites page has cards
    // A simple approach: store count in localStorage or check page
    if (badge) {
        // The badge will be updated after toggle operations
    }
}

// ============================================
// UPLOAD PAGE
// ============================================
function initUploadPage() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const previewContainer = document.getElementById('previewContainer');
    const previewImage = document.getElementById('previewImage');
    const removeBtn = document.getElementById('removePreview');
    const analyzeBtn = document.getElementById('analyzeBtn');
    const uploadForm = document.getElementById('uploadForm');
    const uploadError = document.getElementById('uploadError');
    const dropZoneContent = document.getElementById('dropZoneContent');

    if (!dropZone) return;

    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    // Highlight drop zone on drag
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('dragover'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('dragover'), false);
    });

    // Handle dropped files
    dropZone.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length) {
            fileInput.files = files;
            handleFile(files[0]);
        }
    }

    // Handle file input change
    fileInput.addEventListener('change', function() {
        if (this.files.length) {
            handleFile(this.files[0]);
        }
    });

    function handleFile(file) {
        // Validate file type
        const validTypes = ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        if (!validTypes.includes(file.type)) {
            showError('Please upload a valid image (JPG, PNG, GIF, WebP).');
            return;
        }

        // Validate size (10MB)
        if (file.size > 10 * 1024 * 1024) {
            showError('Image is too large. Maximum size is 10MB.');
            return;
        }

        clearError();

        // Show preview
        const reader = new FileReader();
        reader.onload = function(e) {
            previewImage.src = e.target.result;
            dropZone.classList.add('has-image');
            analyzeBtn.disabled = false;
        };
        reader.readAsDataURL(file);
    }

    // Remove preview
    removeBtn.addEventListener('click', function(e) {
        e.preventDefault();
        e.stopPropagation();
        fileInput.value = '';
        previewImage.src = '';
        dropZone.classList.remove('has-image');
        analyzeBtn.disabled = true;
        clearError();
    });

    // Form submission
    uploadForm.addEventListener('submit', function(e) {
        e.preventDefault();

        if (!fileInput.files.length) {
            showError('Please select an image first.');
            return;
        }

        clearError();
        showLoading('Analyzing your ingredients...', 'Our AI is processing your photo');

        const formData = new FormData(uploadForm);

        fetch('/upload/', {
            method: 'POST',
            body: formData,
            headers: {
                'X-CSRFToken': getCSRFToken()
            }
        })
        .then(response => {
            if (!response.ok) {
                return response.json().then(data => {
                    throw new Error(data.error || 'Upload failed');
                });
            }
            return response.json();
        })
        .then(data => {
            hideLoading();
            if (data.success) {
                window.location.href = '/ingredients/';
            } else {
                showError(data.error || 'Analysis failed. Please try again.');
            }
        })
        .catch(error => {
            hideLoading();
            showError(error.message || 'Network error. Please check your connection and try again.');
        });
    });

    function showError(msg) {
        uploadError.textContent = msg;
        uploadError.classList.add('visible');
    }

    function clearError() {
        uploadError.textContent = '';
        uploadError.classList.remove('visible');
    }
}

// ============================================
// INGREDIENTS EDITOR
// ============================================
let currentIngredients = [];

document.addEventListener('DOMContentLoaded', function() {
    const chipsContainer = document.getElementById('ingredientsChips');
    if (!chipsContainer) return;

    // Initialize from template variable if available
    if (typeof initialIngredients !== 'undefined') {
        currentIngredients = [...initialIngredients];
    } else {
        // Parse from DOM
        const chips = chipsContainer.querySelectorAll('.ingredient-chip');
        chips.forEach(chip => {
            const name = chip.getAttribute('data-ingredient');
            if (name) currentIngredients.push(name);
        });
    }

    updateIngredientCount();

    // Setup input enter key
    const input = document.getElementById('newIngredientInput');
    if (input) {
        input.addEventListener('keydown', function(e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                addIngredientFromInput();
            }
        });
    }
});

function updateIngredientCount() {
    const countEl = document.getElementById('ingredientCount');
    if (countEl) {
        countEl.textContent = currentIngredients.length + ' item' + (currentIngredients.length !== 1 ? 's' : '');
    }
}

function renderChips() {
    const container = document.getElementById('ingredientsChips');
    if (!container) return;

    container.innerHTML = '';

    if (currentIngredients.length === 0) {
        container.innerHTML = '<p class="no-ingredients-hint">No ingredients detected. Add some below!</p>';
        updateIngredientCount();
        return;
    }

    currentIngredients.forEach(ing => {
        const chip = document.createElement('div');
        chip.className = 'ingredient-chip';
        chip.setAttribute('data-ingredient', ing);
        chip.innerHTML = `
            <span class="chip-text">${capitalizeWords(ing)}</span>
            <button type="button" class="chip-remove" onclick="removeIngredient(this)" aria-label="Remove ${ing}">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </button>
        `;
        container.appendChild(chip);
    });

    updateIngredientCount();
}

function capitalizeWords(str) {
    return str.replace(/\b\w/g, l => l.toUpperCase());
}

function removeIngredient(btn) {
    const chip = btn.closest('.ingredient-chip');
    const ingredient = chip.getAttribute('data-ingredient');
    currentIngredients = currentIngredients.filter(i => i !== ingredient);
    chip.style.transform = 'scale(0.8)';
    chip.style.opacity = '0';
    setTimeout(() => {
        renderChips();
        syncIngredientsToSession();
    }, 200);
}

function addIngredientFromInput() {
    const input = document.getElementById('newIngredientInput');
    const value = input.value.trim().toLowerCase();

    if (!value) return;

    // Handle comma-separated values
    const newItems = value.split(',').map(s => s.trim()).filter(s => s);
    let added = false;

    newItems.forEach(item => {
        if (!currentIngredients.includes(item)) {
            currentIngredients.push(item);
            added = true;
        }
    });

    if (added) {
        input.value = '';
        renderChips();
        syncIngredientsToSession();
        input.focus();
    }
}

function quickAdd(ingredient) {
    const ing = ingredient.toLowerCase().trim();
    if (!currentIngredients.includes(ing)) {
        currentIngredients.push(ing);
        renderChips();
        syncIngredientsToSession();
    }
}

function syncIngredientsToSession() {
    const url = typeof updateUrl !== 'undefined' ? updateUrl : '/ingredients/update/';

    fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCSRFToken()
        },
        body: JSON.stringify({ ingredients: currentIngredients })
    })
    .then(response => response.json())
    .then(data => {
        if (!data.success) {
            console.warn('Failed to sync ingredients:', data.error);
        }
    })
    .catch(err => {
        console.warn('Sync error:', err);
    });
}

function findRecipes() {
    // First sync, then submit form
    syncIngredientsToSession();
    showLoading('Fetching delicious recipes...', 'Searching for the best matches');

    // Give a moment for sync to complete, then navigate
    setTimeout(() => {
        const form = document.getElementById('ingredientsForm');
        const field = document.getElementById('ingredientsField');
        if (form && field) {
            field.value = currentIngredients.join(',');
            form.submit();
        } else {
            window.location.href = '/recipes/';
        }
    }, 300);
}

// ============================================
// FAVORITES
// ============================================
function toggleFavorite(btn, recipeId, title, image, readyInMinutes) {
    const url = typeof toggleFavUrl !== 'undefined' ? toggleFavUrl : '/favorites/toggle/';
    const isActive = btn.classList.contains('active');
    const svg = btn.querySelector('svg');

    // Optimistic UI update
    if (isActive) {
        btn.classList.remove('active');
        svg.setAttribute('fill', 'none');
    } else {
        btn.classList.add('active');
        svg.setAttribute('fill', 'currentColor');
    }

    fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCSRFToken()
        },
        body: JSON.stringify({
            recipe_id: recipeId,
            recipe_data: {
                id: recipeId,
                title: title,
                image: image,
                readyInMinutes: readyInMinutes || 30
            }
        })
    })
    .then(response => response.json())
    .then(data => {
        if (!data.success) {
            // Revert on error
            if (isActive) {
                btn.classList.add('active');
                svg.setAttribute('fill', 'currentColor');
            } else {
                btn.classList.remove('active');
                svg.setAttribute('fill', 'none');
            }
            console.warn('Favorite toggle failed:', data.error);
        } else {
            // On favorites page, remove the card if unfavorited
            const isFavoritesPage = document.querySelector('.favorites-section') !== null ||
                window.location.pathname.includes('/favorites');
            if (isFavoritesPage && !data.is_favorite) {
                const card = btn.closest('.recipe-card');
                if (card) {
                    card.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
                    card.style.opacity = '0';
                    card.style.transform = 'scale(0.95)';
                    setTimeout(() => {
                        card.remove();
                        // Check if empty
                        const grid = document.querySelector('.recipes-grid');
                        if (grid && grid.children.length === 0) {
                            location.reload();
                        }
                    }, 300);
                }
            }
        }
    })
    .catch(err => {
        console.warn('Favorite error:', err);
        // Revert
        if (isActive) {
            btn.classList.add('active');
            svg.setAttribute('fill', 'currentColor');
        } else {
            btn.classList.remove('active');
            svg.setAttribute('fill', 'none');
        }
    });
}

function toggleDetailFavorite(btn, recipeId, title, image, readyInMinutes) {
    const url = typeof toggleFavUrl !== 'undefined' ? toggleFavUrl : '/favorites/toggle/';
    const isActive = btn.classList.contains('btn-secondary'); // Saved state

    fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCSRFToken()
        },
        body: JSON.stringify({
            recipe_id: recipeId,
            recipe_data: {
                id: recipeId,
                title: title,
                image: image,
                readyInMinutes: readyInMinutes || 30
            }
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            const svg = btn.querySelector('svg');
            if (data.is_favorite) {
                btn.classList.remove('btn-primary');
                btn.classList.add('btn-secondary');
                btn.innerHTML = `
                    <svg viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>
                    </svg>
                    Saved
                `;
            } else {
                btn.classList.remove('btn-secondary');
                btn.classList.add('btn-primary');
                btn.innerHTML = `
                    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                        <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path>
                    </svg>
                    Save to Favorites
                `;
            }
        }
    })
    .catch(err => {
        console.warn('Favorite toggle error:', err);
    });
}
