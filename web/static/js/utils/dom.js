// DOM utilities with a strict allow-list. No HTML strings are accepted.

const SAFE_TAGS = new Set([
  'a', 'button', 'div', 'span', 'p', 'small', 'strong', 'em', 'ul', 'ol', 'li',
  'img', 'video', 'source', 'form', 'label', 'input', 'textarea', 'select', 'option',
  'h1', 'h2', 'h3', 'h4', 'section', 'article', 'nav', 'header', 'footer'
]);
const SAFE_ATTRS = new Set([
  'class', 'id', 'title', 'alt', 'aria-label', 'aria-hidden', 'aria-expanded', 'role',
  'type', 'name', 'value', 'placeholder', 'src', 'href', 'controls', 'preload',
  'data-testid'
]);
const SAFE_URL_ATTRS = new Set(['src', 'href']);

function isSafeUrl(value) {
  try {
    const url = new URL(String(value), window.location.origin);
    return ['http:', 'https:'].includes(url.protocol) && url.origin === window.location.origin;
  } catch (error) {
    return false;
  }
}

export function setText(element, text) {
  if (element) element.textContent = text ?? '';
}

export function setHtml(element, html) {
  // Kept for backward compatibility. It intentionally writes textContent.
  if (element) element.textContent = html ?? '';
}

export function createElement(tag, options = {}) {
  const normalizedTag = String(tag).toLowerCase();
  if (!SAFE_TAGS.has(normalizedTag)) throw new Error('Unsafe tag rejected');
  const { className, id, text, attrs = {}, children = [] } = options;
  if (Object.prototype.hasOwnProperty.call(options, 'html')) throw new Error('HTML string insertion is forbidden');
  const el = document.createElement(normalizedTag);

  if (className) el.className = String(className);
  if (id) el.id = String(id);
  if (text !== undefined) el.textContent = text;

  for (const [rawKey, value] of Object.entries(attrs)) {
    const key = String(rawKey);
    const normalized = key.toLowerCase();
    if (normalized.startsWith('on') || normalized === 'style' || normalized.includes(':')) continue;
    if (!SAFE_ATTRS.has(normalized)) continue;
    if (SAFE_URL_ATTRS.has(normalized) && !isSafeUrl(value)) continue;
    el.setAttribute(normalized, String(value));
  }

  children.forEach(child => {
    if (child instanceof HTMLElement) el.appendChild(child);
    else if (typeof child === 'string') el.appendChild(document.createTextNode(child));
  });
  return el;
}

export function appendChild(parent, child) {
  if (!parent) return;
  if (child instanceof HTMLElement) parent.appendChild(child);
  else if (typeof child === 'string') parent.appendChild(document.createTextNode(child));
}

export function clearElement(element) { if (element) element.replaceChildren(); }
export function toggleClass(element, className) { if (element) element.classList.toggle(className); }
export function addClass(element, className) { if (element) element.classList.add(className); }
export function removeClass(element, className) { if (element) element.classList.remove(className); }
export function hasClass(element, className) { return element && element.classList.contains(className); }
export function getElementById(id) { return document.getElementById(id); }
export function getElementsByClassName(className) { return document.getElementsByClassName(className); }
export function getElementsByTagName(tag) { return document.getElementsByTagName(tag); }
export function querySelector(selector) { return document.querySelector(selector); }
export function querySelectorAll(selector) { return document.querySelectorAll(selector); }
