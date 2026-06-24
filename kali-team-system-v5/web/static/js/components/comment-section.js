// Comment Section Component
// Custom element for displaying and adding comments

class CommentSection extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this.episodeId = null;
    this.comments = [];
  }

  connectedCallback() {
    this.episodeId = this.getAttribute('episode-id');
    if (!this.episodeId) {
      console.error('CommentSection requires episode-id attribute');
      return;
    }

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
          background-color: var(--color-bg-surface);
          border-radius: var(--radius-lg);
          overflow: hidden;
          box-shadow: var(--shadow-card);
        }

        .header {
          padding: 1.5rem;
          border-bottom: 1px solid rgba(255,255,255,0.1);
          display: flex;
          justify-content: space-between;
          align-items: center;
        }

        .title {
          font-size: var(--text-xl);
          margin: 0;
          display: flex;
          align-items: center;
          gap: 0.5rem;
        }

        .comment-count {
          background-color: var(--color-bg-elevated);
          color: var(--color-text-primary);
          padding: 0.25rem 0.5rem;
          border-radius: var(--radius-sm);
          font-size: var(--text-xs);
        }

        .comments-list {
          max-height: 400px;
          overflow-y: auto;
          padding: 1.5rem;
        }

        .comment-item {
          display: flex;
          gap: 1rem;
          margin-bottom: 1.5rem;
          padding-bottom: 1.5rem;
          border-bottom: 1px solid rgba(255,255,255,0.1);
        }

        .comment-avatar {
          width: 40px;
          height: 40px;
          background-color: var(--color-bg-elevated);
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }

        .comment-content {
          flex-grow: 1;
        }

        .comment-author {
          font-weight: 600;
          margin-bottom: 0.25rem;
        }

        .comment-text {
          margin-bottom: 0.75rem;
          line-height: 1.5;
        }

        .comment-date {
          font-size: var(--text-xs);
          color: var(--color-text-muted);
        }

        .comment-form {
          padding: 1.5rem;
          border-top: 1px solid rgba(255,255,255,0.1);
        }

        .comment-input-group {
          display: flex;
          gap: 1rem;
          margin-bottom: 1rem;
        }

        .comment-input {
          flex-grow: 1;
          padding: 0.75rem;
          background-color: var(--color-bg-elevated);
          border: 1px solid rgba(255,255,255,0.1);
          border-radius: var(--radius-md);
          color: var(--color-text-primary);
          font-size: var(--text-base);
        }

        .comment-input:focus {
          outline: none;
          border-color: var(--color-accent);
          box-shadow: 0 0 0 2px rgba(230, 57, 70, 0.2);
        }

        .comment-input::placeholder {
          color: var(--color-text-muted);
        }

        .comment-button {
          align-self: flex-end;
          padding: 0.75rem 1.5rem;
          background-color: var(--color-accent);
          color: #000;
          border: none;
          border-radius: var(--radius-md);
          font-size: var(--text-base);
          cursor: pointer;
        }

        .comment-button:hover {
          background-color: var(--color-accent-hover);
        }

        .comment-button:disabled {
          background-color: var(--color-bg-elevated);
          color: var(--color-text-muted);
          cursor: not-allowed;
        }

        .loading {
          text-align: center;
          padding: 2rem;
          color: var(--color-text-muted);
        }

        .empty-state {
          text-align: center;
          padding: 3rem 1rem;
        }

        .empty-state-icon {
          width: 48px;
          height: 48px;
          margin: 0 auto 1.5rem;
          color: var(--color-text-muted);
        }

        .empty-state-title {
          font-size: var(--text-xl);
          margin-bottom: 1rem;
        }

        .empty-state-description {
          color: var(--color-text-muted);
          margin-bottom: 2rem;
        }

        .error-message {
          background-color: rgba(230, 57, 70, 0.1);
          color: var(--color-error);
          padding: 1rem;
          border-radius: var(--radius-md);
          margin-bottom: 1rem;
        }

        .success-message {
          background-color: rgba(45, 198, 83, 0.1);
          color: var(--color-success);
          padding: 1rem;
          border-radius: var(--radius-md);
          margin-bottom: 1rem;
        }
      </style>
      <div class="header">
        <div class="title">
          <span>💬</span>
          <h3>Comentários</h3>
        </div>
        <div class="comment-count" id="comment-count">0</div>
      </div>
      <div class="comments-list" id="comments-list">
        <div class="loading">Carregando comentários...</div>
      </div>
      <div class="comment-form" id="comment-form">
        <div class="comment-input-group">
          <input type="text" class="comment-input" id="comment-input" placeholder="Digite seu comentário..." maxlength="500">
          <button class="comment-button" id="comment-button">Comentar</button>
        </div>
        <div id="form-message"></div>
      </div>
    `;

    // Bind event listeners
    this.shadowRoot.getElementById('comment-button').addEventListener('click', () => this.addComment());
    this.shadowRoot.getElementById('comment-input').addEventListener('keypress', (e) => {
      if (e.key === 'Enter') {
        this.addComment();
      }
    });

    // Load initial comments
    this.loadComments();
  }

  /**
   * Load comments for the episode
   */
  async loadComments() {
    try {
      const commentsList = this.shadowRoot.getElementById('comments-list');
      commentsList.innerHTML = '<div class="loading">Carregando comentários...</div>';

      const response = await window.apiFetch(`/api/v1/episodes/${this.episodeId}/comments`);
      const data = await response.json();

      this.comments = data.data || [];
      this.renderComments();

      // Update comment count
      const countElement = this.shadowRoot.getElementById('comment-count');
      countElement.textContent = this.comments.length;
    } catch (error) {
      console.error('Error loading comments:', error);
      this.showError('Erro ao carregar comentários');
    }
  }

  /**
   * Render comments list
   */
  renderComments() {
    const commentsList = this.shadowRoot.getElementById('comments-list');

    if (this.comments.length === 0) {
      commentsList.innerHTML = `
        <div class="empty-state">
          <div class="empty-state-icon">💭</div>
          <h3 class="empty-state-title">Nenhum comentário ainda</h3>
          <p class="empty-state-description">Seja o primeiro a comentar este episódio!</p>
        </div>
      `;
      return;
    }

    commentsList.innerHTML = this.comments.map(comment => `
      <div class="comment-item">
        <div class="comment-avatar">👤</div>
        <div class="comment-content">
          <div class="comment-author">${this.escapeHtml(comment.usuario_id)}</div>
          <div class="comment-text">${this.escapeHtml(comment.texto)}</div>
          <div class="comment-date">${this.formatDate(comment.criado_em)}</div>
        </div>
      </div>
    `).join('');
  }

  /**
   * Add a new comment
   */
  async addComment() {
    const input = this.shadowRoot.getElementById('comment-input');
    const messageDiv = this.shadowRoot.getElementById('form-message');
    const button = this.shadowRoot.getElementById('comment-button');

    const text = input.value.trim();

    if (!text) {
      this.showMessage('Por favor, digite um comentário', 'error');
      return;
    }

    if (text.length > 500) {
      this.showMessage('Comentário muito longo (máximo 500 caracteres)', 'error');
      return;
    }

    // Disable button and show loading
    button.disabled = true;
    button.textContent = 'Comentando...';
    this.showMessage('Enviando comentário...', 'success');

    try {
      const commentData = {
        episodio_id: this.episodeId,
        texto: text
      };

      const response = await window.apiFetch(`/api/v1/episodes/${this.episodeId}/comments`, {
        method: 'POST',
        body: JSON.stringify(commentData)
      });

      const data = await response.json();

      if (response.ok) {
        // Add new comment to beginning of list
        this.comments.unshift(data.data);
        this.renderComments();

        // Update count
        const countElement = this.shadowRoot.getElementById('comment-count');
        countElement.textContent = this.comments.length;

        // Clear input
        input.value = '';

        this.showMessage('Comentário adicionado com sucesso!', 'success');
      } else {
        throw new Error(data.message || 'Erro ao adicionar comentário');
      }
    } catch (error) {
      console.error('Error adding comment:', error);
      this.showMessage(error.message || 'Erro ao adicionar comentário', 'error');
    } finally {
      // Re-enable button
      button.disabled = false;
      button.textContent = 'Comentar';
    }
  }

  /**
   * Show message in form
   * @param {string} message - Message to show
   * @param {string} type - Message type (success, error)
   */
  showMessage(message, type = 'success') {
    const messageDiv = this.shadowRoot.getElementById('form-message');
    messageDiv.className = `${type}-message`;
    messageDiv.textContent = message;

    // Clear message after 3 seconds
    setTimeout(() => {
      messageDiv.textContent = '';
      messageDiv.className = '';
    }, 3000);
  }

  /**
   * Show error in comments list
   * @param {string} message - Error message
   */
  showError(message) {
    const commentsList = this.shadowRoot.getElementById('comments-list');
    commentsList.innerHTML = `
      <div class="error-message">
        ${this.escapeHtml(message)}
      </div>
    `;
  }

  /**
   * Escape HTML to prevent XSS
   * @param {string} str - String to escape
   * @returns {string} Escaped string
   */
  escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  }

  /**
   * Format date string
   * @param {string} dateStr - Date string
   * @returns {string} Formatted date
   */
  formatDate(dateStr) {
    if (!dateStr) return '';
    const options = { year: 'numeric', month: 'short', day: 'numeric' };
    return new Date(dateStr).toLocaleDateString('pt-BR', options);
  }
}

customElements.define('comment-section', CommentSection);