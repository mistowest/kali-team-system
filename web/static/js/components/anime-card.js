// Anime Card Component
// Custom element for displaying anime information without HTML string injection.

class AnimeCard extends HTMLElement {
  connectedCallback() {
    this.render();
  }

  render() {
    const titulo = this.getAttribute('titulo') ?? '';
    const capaUrl = this.sanitizeImageUrl(this.getAttribute('capa-url') ?? '/media/default-cover.png');
    const premium = this.hasAttribute('premium');
    const animeId = this.getAttribute('anime-id') ?? '';

    this.classList.add('anime-card');
    this.tabIndex = 0;
    this.setAttribute('role', 'button');

    const img = document.createElement('img');
    img.src = capaUrl;
    img.alt = titulo;
    img.loading = 'lazy';
    img.referrerPolicy = 'no-referrer';

    const badge = document.createElement('span');
    badge.className = `badge ${premium ? 'badge--premium' : 'badge--free'}`;
    badge.textContent = premium ? 'Premium' : 'Free';

    const title = document.createElement('h3');
    title.className = 'anime-card__title';
    title.textContent = titulo;

    this.replaceChildren(img, badge, title);

    this.onclick = () => this.emitSelect(animeId);
    this.onkeydown = (event) => {
      if (event.key === 'Enter' || event.key === ' ') {
        event.preventDefault();
        this.emitSelect(animeId);
      }
    };
  }

  emitSelect(animeId) {
    if (!animeId) return;
    this.dispatchEvent(new CustomEvent('anime-select', {
      detail: { animeId },
      bubbles: true,
      composed: true,
    }));
  }

  sanitizeImageUrl(value) {
    try {
      const url = new URL(value, window.location.origin);
      if (url.origin !== window.location.origin) return '/media/default-cover.png';
      if (!['http:', 'https:'].includes(url.protocol)) return '/media/default-cover.png';
      return url.href;
    } catch (error) {
      return '/media/default-cover.png';
    }
  }

  static get observedAttributes() {
    return ['titulo', 'capa-url', 'premium', 'anime-id'];
  }

  attributeChangedCallback(name, oldValue, newValue) {
    if (oldValue !== newValue && this.isConnected) this.render();
  }
}

customElements.define('anime-card', AnimeCard);
