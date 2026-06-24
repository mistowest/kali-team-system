// Web Component for anime card
// web/static/js/components/anime-card.js

class AnimeCard extends HTMLElement {
  connectedCallback() {
    const titulo = this.getAttribute('titulo') ?? '';
    const capaUrl = this.getAttribute('capa-url') ?? '';
    const premium = this.hasAttribute('premium');

    // Create elements safely
    const img = document.createElement('img');
    img.src = capaUrl;
    img.alt = titulo;
    img.loading = 'lazy';

    const title = document.createElement('h3');
    title.className = 'anime-card__title';
    title.textContent = titulo; // textContent escapa automaticamente

    const badge = document.createElement('span');
    badge.className = premium ? 'badge badge--premium' : 'badge badge--free';
    badge.textContent = premium ? 'Premium' : 'Free';

    // Append elements
    this.append(img, title, badge);
    this.classList.add('anime-card');
  }
}

customElements.define('anime-card', AnimeCard);