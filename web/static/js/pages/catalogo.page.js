// Catalog page - Browse and search animes

import { getAnimes } from '../api/animes.js';
import { clearElement, createElement } from '../utils/dom.js';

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

let currentPage = 1;
const limit = 20;
let totalPages = 1;
let currentAnimes = [];
let currentFilters = {
  search: '',
  category: '',
  sort: 'popular'
};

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

function initCatalogPage() {
  populateCategorySelect();
  if (searchForm) searchForm.addEventListener('submit', handleSearch);
  if (searchInput) searchInput.addEventListener('input', () => { currentFilters.search = searchInput.value.trim(); });
  if (categorySelect) categorySelect.addEventListener('change', handleFilterChange);
  if (sortSelect) sortSelect.addEventListener('change', handleFilterChange);
  if (prevPageBtn) prevPageBtn.addEventListener('click', () => { if (currentPage > 1) { currentPage -= 1; loadAnimes(); } });
  if (nextPageBtn) nextPageBtn.addEventListener('click', () => { if (currentPage < totalPages) { currentPage += 1; loadAnimes(); } });
  loadAnimes();
}

function populateCategorySelect() {
  if (!categorySelect) return;
  clearElement(categorySelect);
  for (const category of categories) {
    const option = createElement('option', { text: category.name, attrs: { value: category.id } });
    categorySelect.appendChild(option);
  }
}

function handleSearch(e) {
  e.preventDefault();
  currentFilters.search = searchInput ? searchInput.value.trim() : '';
  currentPage = 1;
  loadAnimes();
}

function handleFilterChange() {
  currentFilters.category = categorySelect ? categorySelect.value : '';
  currentFilters.sort = sortSelect ? sortSelect.value : 'popular';
  currentPage = 1;
  loadAnimes();
}

async function loadAnimes() {
  showLoading();
  try {
    const params = { skip: (currentPage - 1) * limit, limit };
    if (currentFilters.sort) params.sort = currentFilters.sort;

    const response = await getAnimes(params);
    const data = Array.isArray(response.data) ? response.data : [];
    let filteredAnimes = data;

    if (currentFilters.search) {
      const searchTerm = currentFilters.search.toLowerCase();
      filteredAnimes = filteredAnimes.filter((anime) => String(anime.titulo || '').toLowerCase().includes(searchTerm));
    }

    currentAnimes = filteredAnimes;
    totalPages = Math.max(1, Math.ceil(data.length / limit));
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

function createAnimeCard(anime) {
  const card = document.createElement('anime-card');
  card.setAttribute('titulo', String(anime.titulo || ''));
  card.setAttribute('capa-url', String(anime.capa_url || '/media/default-cover.png'));
  card.setAttribute('anime-id', String(anime.id || ''));
  if (anime.premium_only) card.setAttribute('premium', '');
  card.addEventListener('anime-select', (e) => {
    const animeId = e.detail?.animeId;
    if (animeId) window.location.href = `/anime/${encodeURIComponent(animeId)}`;
  });
  return card;
}

function renderAnimes() {
  if (!animesGrid) return;
  clearElement(animesGrid);

  if (currentAnimes.length === 0) {
    animesGrid.appendChild(createElement('p', { className: 'text-center', text: 'Nenhum anime encontrado' }));
    if (noResults) noResults.classList.remove('is-hidden');
    return;
  }

  if (noResults) noResults.classList.add('is-hidden');
  for (const anime of currentAnimes) {
    animesGrid.appendChild(createAnimeCard(anime));
  }
}

function updatePagination() {
  if (pageInfo) pageInfo.textContent = `Página ${currentPage} de ${totalPages}`;
  if (prevPageBtn) prevPageBtn.disabled = currentPage <= 1;
  if (nextPageBtn) nextPageBtn.disabled = currentPage >= totalPages;
}

function updateResultsCount() {
  if (resultsCount) resultsCount.textContent = `${currentAnimes.length} animes encontrados`;
}

function showLoading() { if (loadingIndicator) loadingIndicator.classList.remove('is-hidden'); }
function hideLoading() { if (loadingIndicator) loadingIndicator.classList.add('is-hidden'); }

function showError(message) {
  if (!animesGrid) return;
  clearElement(animesGrid);
  animesGrid.appendChild(createElement('p', { className: 'error-message text-center', text: message }));
}

document.addEventListener('DOMContentLoaded', initCatalogPage);
