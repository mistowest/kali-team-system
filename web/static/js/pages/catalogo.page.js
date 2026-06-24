// Catalog page - Browse and search animes

import { getAnimes } from '../api/animes.js';
import { getUser, isUserAuthenticated } from '../state/authStore.js';

// DOM elements
const searchForm = document.getElementById('search-form');
const searchInput = document.getElementById('search-input');
const categorySelect = document.getElementById('category-select');
const sortSelect = document.getElementById('sort-select');
const animesGrid = document.getElementById('animes-grid');
const loadingIndicator = document.getElementById('loading');
const noResults = document.getElementById('no-results');
const resultsCount = document.getElementById('results-count');
const prevPageBtn = document.getElementById('prev-page');
const nextPageBtn = document.getElementById('next-page');
const pageInfo = document.getElementById('page-info');

// State
let currentPage = 1;
let limit = 20;
let totalPages = 1;
let currentAnimes = [];
let currentFilters = {
  search: '',
  category: '',
  sort: 'popular'
};

// Categories (would ideally come from API)
const categories = [
  { id: '', name: 'Todos os Gêneros' },
  { id: 'action', name: 'Ação' },
  { id: 'adventure', name: 'Aventura' },
  { id: 'comedy', name: 'Comédia' },
  { id: 'drama', name: 'Drama' },
  { id: 'fantasy', name: 'Fantasia' },
  { id: 'romance', name: 'Romance' },
  { id: 'horror', name: 'Terror' },
  { id: 'mystery', name: 'Mistério' },
  { id: 'sci-fi', name: 'Ficção Científica' },
  { id: 'slice-of-life', name: 'Slice of Life' },
  { id: 'sports', name: 'Esportes' },
  { id: 'supernatural', name: 'Sobrenatural' },
  { id: 'thriller', name: 'Thriller' }
];

/**
 * Initialize the catalog page
 */
function initCatalogPage() {
  // Populate category select
  populateCategorySelect();

  // Set up event listeners
  if (searchForm) {
    searchForm.addEventListener('submit', handleSearch);
  }

  if (categorySelect) {
    categorySelect.addEventListener('change', handleFilterChange);
  }

  if (sortSelect) {
    sortSelect.addEventListener('change', handleFilterChange);
  }

  if (prevPageBtn) {
    prevPageBtn.addEventListener('click', () => {
      if (currentPage > 1) {
        currentPage--;
        loadAnimes();
      }
    });
  }

  if (nextPageBtn) {
    nextPageBtn.addEventListener('click', () => {
      if (currentPage < totalPages) {
        currentPage++;
        loadAnimes();
      }
    });
  }

  // Load initial animes
  loadAnimes();
}

/**
 * Populate category dropdown
 */
function populateCategorySelect() {
  if (!categorySelect) return;

  categorySelect.innerHTML = categories.map(cat => `
    <option value="${cat.id}">${cat.name}</option>
  `).join('');
}

/**
 * Handle form submission (search)
 * @param {Event} e - Form submit event
 */
function handleSearch(e) {
  e.preventDefault();
  currentPage = 1; // Reset to first page on new search
  loadAnimes();
}

/**
 * Handle filter changes (category, sort)
 */
function handleFilterChange() {
  currentPage = 1; // Reset to first page on filter change
  loadAnimes();
}

/**
 * Load animes based on current filters and page
 */
async function loadAnimes() {
  showLoading();

  try {
    // Build query parameters
    const params = {
      skip: (currentPage - 1) * limit,
      limit: limit
    };

    // Add search if provided
    if (currentFilters.search) {
      // Assuming the API supports search via titulo parameter
      // This would need to be implemented in the backend
      // For now, we'll filter client-side as a placeholder
    }

    // Add category filter (would need backend support)
    // Add sort parameter
    if (currentFilters.sort) {
      params.sort = currentFilters.sort;
    }

    // Fetch animes
    const response = await getAnimes(params);
    const data = response.data || [];

    // Apply client-side filters as placeholder
    let filteredAnimes = data;

    // Apply search filter
    if (currentFilters.search) {
      const searchTerm = currentFilters.search.toLowerCase();
      filteredAnimes = filteredAnimes.filter(anime =>
        anime.titulo.toLowerCase().includes(searchTerm)
      );
    }

    // Apply category filter (placeholder - would need backend support)
    // In real implementation, this would be done via API

    // Update state
    currentAnimes = filteredAnimes;

    // Calculate total pages (placeholder)
    // In real implementation, this would come from API response
    totalPages = Math.max(1, Math.ceil(data.length / limit));

    // Render results
    renderAnimes();
    updatePagination();
    updateResultsCount();

  } catch (error) {
    console.error('Error loading animes:', error);
    showError('Erro ao carregar animes');
  } finally {
    hideLoading();
  }
}

/**
 * Render animes grid
 */
function renderAnimes() {
  if (!animesGrid) return;

  if (currentAnimes.length === 0) {
    animesGrid.innerHTML = '<p class="text-center">Nenhum anime encontrado</p>';
    noResults.style.display = 'block';
    return;
  }

  noResults.style.display = 'none';

  animesGrid.innerHTML = currentAnimes.map(anime => `
    <anime-card
      titulo="${escapeHtml(anime.titulo)}"
      capa-url="${escapeHtml(anime.capa_url || '/media/default-cover.png')}"
      ${anime.premium_only ? 'premium' : ''}
      anime-id="${anime.id}"
    ></anime-card>
  `).join('');

  // Add click listeners to anime cards
  const cards = animesGrid.querySelectorAll('anime-card');
  cards.forEach(card => {
    card.addEventListener('anime-select', (e) => {
      const animeId = e.detail.animeId;
      window.location.href = `/anime/${animeId}`;
    });
  });
}

/**
 * Update pagination controls
 */
function updatePagination() {
  if (pageInfo) {
    pageInfo.textContent = `Página ${currentPage} de ${totalPages}`;
  }

  if (prevPageBtn) {
    prevPageBtn.disabled = currentPage <= 1;
  }

  if (nextPageBtn) {
    nextPageBtn.disabled = currentPage >= totalPages;
  }
}

/**
 * Update results count
 */
function updateResultsCount() {
  if (resultsCount) {
    resultsCount.textContent = `${currentAnimes.length} animes encontrados`;
  }
}

/**
 * Show loading indicator
 */
function showLoading() {
  if (loadingIndicator) loadingIndicator.style.display = 'block';
}

/**
 * Hide loading indicator
 */
function hideLoading() {
  if (loadingIndicator) loadingIndicator.style.display = 'none';
}

/**
 * Show error message
 * @param {string} message - Error message to show
 */
function showError(message) {
  if (animesGrid) {
    animesGrid.innerHTML = `<p class="error-message text-center">${escapeHtml(message)}</p>`;
  }
}

/**
 * Escape HTML to prevent XSS
 * @param {string} str - String to escape
 * @returns {string} Escaped string
 */
function escapeHtml(str) {
  if (!str) return '';
  const div = document.createElement('div');
  div.textContent = str;
  return div.innerHTML;
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', initCatalogPage);