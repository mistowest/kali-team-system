import apiFetch from '../api/client.js';
// Comment Section Component
// Custom element for displaying and adding comments without HTML string injection.

class CommentSection extends HTMLElement {
  constructor() {
    super();
    this.episodeId = null;
    this.comments = [];
  }

  connectedCallback() {
    this.episodeId = this.getAttribute('episode-id');
    if (!this.episodeId) {
      console.error('CommentSection requires episode-id attribute');
      return;
    }
    this.renderShell();
    this.bindEvents();
    this.loadComments();
  }

  renderShell() {
    this.classList.add('comment-section');
    this.replaceChildren();

    const header = document.createElement('div');
    header.className = 'comment-header';

    const title = document.createElement('h3');
    title.className = 'comment-title';
    const icon = document.createElement('span');
    icon.textContent = '💬';
    const label = document.createElement('span');
    label.textContent = 'Comentários';
    title.append(icon, label);

    const count = document.createElement('div');
    count.className = 'comment-count';
    count.id = 'comment-count';
    count.textContent = '0';
    header.append(title, count);

    const list = document.createElement('div');
    list.className = 'comment-list';
    list.id = 'comments-list';
    const loading = document.createElement('div');
    loading.className = 'loading';
    loading.textContent = 'Carregando comentários...';
    list.appendChild(loading);

    const form = document.createElement('div');
    form.className = 'comment-form';
    form.id = 'comment-form';
    const inputGroup = document.createElement('div');
    inputGroup.className = 'comment-input-group';

    const input = document.createElement('input');
    input.type = 'text';
    input.className = 'comment-input';
    input.id = 'comment-input';
    input.placeholder = 'Digite seu comentário...';
    input.maxLength = 500;

    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'comment-button btn btn-primary';
    button.id = 'comment-button';
    button.textContent = 'Comentar';

    inputGroup.append(input, button);
    const message = document.createElement('div');
    message.id = 'form-message';
    form.append(inputGroup, message);
    this.append(header, list, form);
  }

  bindEvents() {
    const button = this.querySelector('#comment-button');
    const input = this.querySelector('#comment-input');
    if (button) button.addEventListener('click', () => this.addComment());
    if (input) input.addEventListener('keypress', (e) => { if (e.key === 'Enter') this.addComment(); });
  }

  async loadComments() {
    try {
      const commentsList = this.querySelector('#comments-list');
      commentsList.replaceChildren();
      const loading = document.createElement('div');
      loading.className = 'loading';
      loading.textContent = 'Carregando comentários...';
      commentsList.appendChild(loading);

      const response = await apiFetch(`/api/v1/comments/${encodeURIComponent(this.episodeId)}`);
      const data = await response.json();
      this.comments = data.data || data || [];
      this.renderComments();
      const countElement = this.querySelector('#comment-count');
      countElement.textContent = String(this.comments.length);
    } catch (error) {
      console.error('Error loading comments:', error);
      this.showError('Erro ao carregar comentários');
    }
  }

  renderComments() {
    const commentsList = this.querySelector('#comments-list');
    commentsList.replaceChildren();

    if (this.comments.length === 0) {
      commentsList.appendChild(this.createEmptyState('💭', 'Nenhum comentário ainda', 'Seja o primeiro a comentar este episódio!'));
      return;
    }

    this.comments.forEach((comment) => {
      const item = document.createElement('div');
      item.className = 'comment-item';

      const avatar = document.createElement('div');
      avatar.className = 'comment-avatar';
      avatar.textContent = '👤';

      const content = document.createElement('div');
      content.className = 'comment-content';

      const author = document.createElement('div');
      author.className = 'comment-author';
      author.textContent = String(comment.display_name || 'Usuário');

      const text = document.createElement('div');
      text.className = 'comment-text';
      text.textContent = comment.texto || '';

      const date = document.createElement('div');
      date.className = 'comment-date';
      date.textContent = this.formatDate(comment.criado_em);

      content.append(author, text, date);
      item.append(avatar, content);
      commentsList.appendChild(item);
    });
  }

  createEmptyState(iconText, titleText, descriptionText) {
    const empty = document.createElement('div');
    empty.className = 'empty-state';
    const icon = document.createElement('div');
    icon.className = 'empty-state-icon';
    icon.textContent = iconText;
    const title = document.createElement('h3');
    title.className = 'empty-state-title';
    title.textContent = titleText;
    const description = document.createElement('p');
    description.className = 'empty-state-description';
    description.textContent = descriptionText;
    empty.append(icon, title, description);
    return empty;
  }

  async addComment() {
    const input = this.querySelector('#comment-input');
    const button = this.querySelector('#comment-button');
    const text = input.value.trim();

    if (!text) {
      this.showMessage('Por favor, digite um comentário', 'error');
      return;
    }
    if (text.length > 500) {
      this.showMessage('Comentário muito longo (máximo 500 caracteres)', 'error');
      return;
    }

    button.disabled = true;
    button.textContent = 'Comentando...';
    this.showMessage('Enviando comentário...', 'success');

    try {
      const response = await apiFetch(`/api/v1/comments/${encodeURIComponent(this.episodeId)}`, {
        method: 'POST',
        body: JSON.stringify({ episodio_id: this.episodeId, texto: text })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.message || 'Erro ao adicionar comentário');

      this.comments.unshift(data.data || data);
      this.renderComments();
      const countElement = this.querySelector('#comment-count');
      countElement.textContent = String(this.comments.length);
      input.value = '';
      this.showMessage('Comentário adicionado com sucesso!', 'success');
    } catch (error) {
      console.error('Error adding comment:', error);
      this.showMessage(error.message || 'Erro ao adicionar comentário', 'error');
    } finally {
      button.disabled = false;
      button.textContent = 'Comentar';
    }
  }

  showMessage(message, type = 'success') {
    const messageDiv = this.querySelector('#form-message');
    messageDiv.className = `${type}-message`;
    messageDiv.textContent = message;
    setTimeout(() => {
      messageDiv.textContent = '';
      messageDiv.className = '';
    }, 3000);
  }

  showError(message) {
    const commentsList = this.querySelector('#comments-list');
    commentsList.replaceChildren();
    const error = document.createElement('div');
    error.className = 'error-message';
    error.textContent = message;
    commentsList.appendChild(error);
  }

  formatDate(dateStr) {
    if (!dateStr) return '';
    const options = { year: 'numeric', month: 'short', day: 'numeric' };
    return new Date(dateStr).toLocaleDateString('pt-BR', options);
  }
}

customElements.define('comment-section', CommentSection);
