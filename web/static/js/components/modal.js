// Modal Component
// Custom element for creating modals without inline style blocks or HTML string injection.

class AppModal extends HTMLElement {
  constructor() {
    super();
    this.isOpen = false;
  }

  connectedCallback() {
    if (!this.dataset.rendered) this.render();
    const closeButton = this.querySelector('.modal-close');
    if (closeButton) closeButton.addEventListener('click', () => this.hide());
    this.addEventListener('click', (e) => { if (e.target === this) this.hide(); });
  }

  render() {
    const children = Array.from(this.childNodes);
    const titleNodes = children.filter((node) => node.nodeType === Node.ELEMENT_NODE && node.getAttribute('slot') === 'title');
    const footerNodes = children.filter((node) => node.nodeType === Node.ELEMENT_NODE && node.getAttribute('slot') === 'footer');
    const bodyNodes = children.filter((node) => !titleNodes.includes(node) && !footerNodes.includes(node));

    this.classList.add('modal-overlay');
    this.replaceChildren();

    const modal = document.createElement('div');
    modal.className = 'modal';

    const header = document.createElement('div');
    header.className = 'modal-header';
    const title = document.createElement('h2');
    title.className = 'modal-title';
    if (titleNodes.length) title.append(...titleNodes);
    else title.textContent = 'Modal Title';
    const close = document.createElement('button');
    close.className = 'modal-close';
    close.type = 'button';
    close.textContent = '×';
    header.append(title, close);

    const body = document.createElement('div');
    body.className = 'modal-body';
    body.append(...bodyNodes);

    const footer = document.createElement('div');
    footer.className = 'modal-footer';
    footer.append(...footerNodes);

    modal.append(header, body, footer);
    this.appendChild(modal);
    this.dataset.rendered = 'true';
  }

  show() {
    this.setAttribute('open', '');
    this.classList.add('active');
    this.isOpen = true;
  }

  hide() {
    this.removeAttribute('open');
    this.classList.remove('active');
    this.isOpen = false;
  }

  toggle() {
    this.isOpen ? this.hide() : this.show();
  }
}

customElements.define('app-modal', AppModal);
