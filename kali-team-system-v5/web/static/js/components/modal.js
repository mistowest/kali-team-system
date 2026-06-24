// Modal Component
// Custom element for creating modals

class AppModal extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.isOpen = false;
  }

  connectedCallback() {
    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: none;
          position: fixed;
          top: 0;
          left: 0;
          width: 100%;
          height: 100%;
          background-color: rgba(0,0,0,0.7);
          justify-content: center;
          align-items: center;
          z-index: 1000;
          opacity: 0;
          pointer-events: none;
          transition: opacity 0.3s ease;
        }

        :host([open]) {
          display: flex;
          opacity: 1;
          pointer-events: all;
          animation: modalFadeIn 0.3s ease;
        }

        @keyframes modalFadeIn {
          from {
            opacity: 0;
            transform: translateY(-20px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        .modal {
          background-color: var(--color-bg-surface);
          border-radius: var(--radius-xl);
          max-width: 90%;
          width: 500px;
          max-height: 90vh;
          overflow-y: auto;
          box-shadow: var(--shadow-modal);
          position: relative;
        }

        .modal-header {
          padding: 1.5rem;
          border-bottom: 1px solid rgba(255,255,255,0.1);
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .modal-title {
          font-size: var(--text-2xl);
          margin: 0;
        }

        .modal-close {
          background: none;
          border: none;
          font-size: var(--text-lg);
          color: var(--color-text-muted);
          width: 30px;
          height: 30px;
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 50%;
        }

        .modal-close:hover {
          background-color: var(--color-bg-elevated);
          color: var(--color-text-primary);
        }

        .modal-body {
          padding: 1.5rem;
        }

        .modal-footer {
          padding: 1.5rem;
          border-top: 1px solid rgba(255,255,255,0.1);
          display: flex;
          justify-content: flex-end;
          gap: 1rem;
        }
      </style>
      <div class="modal">
        <div class="modal-header">
          <h2 class="modal-title"><slot name="title">Modal Title</slot></h2>
          <button class="modal-close" part="close">&times;</button>
        </div>
        <div class="modal-body">
          <slot></slot>
        </div>
        <div class="modal-footer">
          <slot name="footer"></slot>
        </div>
      </div>
    `;

    // Add event listeners
    const closeButton = this.shadowRoot.querySelector('.modal-close');
    closeButton.addEventListener('click', () => this.hide());

    // Close on backdrop click
    this.addEventListener('click', (e) => {
      if (e.target === this) {
        this.hide();
      }
    });
  }

  /**
   * Show the modal
   */
  show() {
    this.setAttribute('open', '');
    this.isOpen = true;
  }

  /**
   * Hide the modal
   */
  hide() {
    this.removeAttribute('open');
    this.isOpen = false;
  }

  /**
   * Toggle modal visibility
   */
  toggle() {
    this.isOpen ? this.hide() : this.show();
  }
}

customElements.define('app-modal', AppModal);