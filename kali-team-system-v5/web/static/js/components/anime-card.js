// Anime Card Component
// Custom element for displaying anime information

class AnimeCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
  }

  connectedCallback() {
    const titulo = this.getAttribute('titulo') ?? '';
    const capaUrl = this.getAttribute('capa-url') ?? '';
    const premium = this.hasAttribute('premium');
    const animeId = this.getAttribute('anime-id') ?? '';

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          background-color: var(--color-bg-surface);
          border-radius: var(--radius-lg);
          overflow: hidden;
          box-shadow: var(--shadow-card);
          transition: transform 0.2s ease, box-shadow 0.2s ease;
          cursor: pointer;
          height: 100%;
        }

        :host:hover {
          transform: scale(1.03);
          box-shadow: 0 8px 32px rgba(0,0,0,0.5);
        }

        .poster {
          width: 100%;
          height: 200px;
          object-fit: cover;
        }

        .content {
          padding: 1rem;
          display: flex;
          flex-direction: column;
          flex-grow: 1;
        }

        .title {
          font-size: var(--text-lg);
          margin-bottom: 0.5rem;
          flex-grow: 1;
          word-wrap: break-word;
        }

        .badge {
          align-self: flex-start;
          padding: 0.25rem 0.75rem;
          font-size: var(--text-xs);
          font-weight: 600;
          text-transform: uppercase;
          letter-spacing: 0.5px;
          margin-bottom: 1rem;
        }

        .badge--premium {
          background-color: var(--color-premium);
          color: #000;
        }

        .badge--free {
          background-color: var(--color-bg-elevated);
          color: var(--color-text-primary);
        }
      </style>
      <img class="poster" src="${capaUrl}" alt="${titulo}" loading="lazy">
      <div class="content">
        <span class="badge ${premium ? 'badge--premium' : 'badge--free'}">
          ${premium ? 'Premium' : 'Free'}
        </span>
        <h3 class="title">${titulo}</h3>
      </div>
    `;

    // Add click handling if needed
    this.addEventListener('click', () => {
      if (animeId) {
        // Dispatch event or navigate to anime detail page
        // This would typically be handled by the parent component
        this.dispatchEvent(new CustomEvent('anime-select', {
          detail: { animeId },
          bubbles: true,
          composed: true
        }));
      }
    });
  }

  // Observe attribute changes
  static get observedAttributes() {
    return ['titulo', 'capa-url', 'premium', 'anime-id'];
  }

  attributeChangedCallback(name, oldValue, newValue) {
    if (oldValue !== newValue) {
      // Re-render if needed
      this.connectedCallback();
    }
  }
}

customElements.define('anime-card', AnimeCard);