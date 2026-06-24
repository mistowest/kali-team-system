// DOM utilities
// Safe DOM manipulation helpers to replace innerHTML usage

/**
 * Safely set text content of an element
 * @param {HTMLElement} element - DOM element
 * @param {string} text - Text content
 */
export function setText(element, text) {
  if (element) {
    element.textContent = text ?? '';
  }
}

/**
 * Safely set HTML content (use only with trusted HTML)
 * @param {HTMLElement} element - DOM element
 * @param {string} html - HTML string
 */
export function setHtml(element, html) {
  if (element) {
    element.innerHTML = html;
  }
}

/**
 * Create an element with optional attributes and content
 * @param {string} tag - HTML tag name
 * @param {Object} options - { className, id, text, html, attrs, children }
 * @returns {HTMLElement} Created element
 */
export function createElement(tag, options = {}) {
  const {
    className,
    id,
    text,
    html,
    attrs = {},
    children = []
  } = options;

  const el = document.createElement(tag);

  if (className) el.className = className;
  if (id) el.id = id;
  if (text !== undefined) el.textContent = text;
  if (html !== undefined) el.innerHTML = html;

  for (const [key, value] of Object.entries(attrs)) {
    // Skip event handlers for security
    if (key.startsWith('on')) continue;
    el.setAttribute(key, value);
  }

  children.forEach(child => {
    if (child instanceof HTMLElement) {
      el.appendChild(child);
    } else if (typeof child === 'string') {
      el.appendChild(document.createTextNode(child));
    }
  });

  return el;
}

/**
 * Append child to parent element
 * @param {HTMLElement} parent - Parent element
 * @param {HTMLElement|string} child - Child element or text
 */
export function appendChild(parent, child) {
  if (!parent) return;

  if (child instanceof HTMLElement) {
    parent.appendChild(child);
  } else if (typeof child === 'string') {
    parent.appendChild(document.createTextNode(child));
  }
}

/**
 * Remove all children from element
 * @param {HTMLElement} element - DOM element
 */
export function clearElement(element) {
  if (element) {
    element.innerHTML = '';
  }
}

/**
 * Toggle class on element
 * @param {HTMLElement} element - DOM element
 * @param {string} className - Class name to toggle
 */
export function toggleClass(element, className) {
  if (element) {
    element.classList.toggle(className);
  }
}

/**
 * Add class to element
 * @param {HTMLElement} element - DOM element
 * @param {string} className - Class name to add
 */
export function addClass(element, className) {
  if (element) {
    element.classList.add(className);
  }
}

/**
 * Remove class from element
 * @param {HTMLElement} element - DOM element
 * @param {string} className - Class name to remove
 */
export function removeClass(element, className) {
  if (element) {
    element.classList.remove(className);
  }
}

/**
 * Check if element has class
 * @param {HTMLElement} element - DOM element
 * @param {string} className - Class name to check
 * @returns {boolean} True if element has class
 */
export function hasClass(element, className) {
  return element && element.classList.contains(className);
}

/**
 * Get element by ID
 * @param {string} id - Element ID
 * @returns {HTMLElement|null} Found element or null
 */
export function getElementById(id) {
  return document.getElementById(id);
}

/**
 * Get elements by class name
 * @param {string} className - Class name
 * @returns {HTMLCollection} Collection of elements
 */
export function getElementsByClassName(className) {
  return document.getElementsByClassName(className);
}

/**
 * Get elements by tag name
 * @param {string} tag - Tag name
 * @returns {HTMLCollection} Collection of elements
 */
export function getElementsByTagName(tag) {
  return document.getElementsByTagName(tag);
}

/**
 * Query selector (returns first match)
 * @param {string} selector - CSS selector
 * @returns {HTMLElement|null} Found element or null
 */
export function querySelector(selector) {
  return document.querySelector(selector);
}

/**
 * Query selector all (returns all matches)
 * @param {string} selector - CSS selector
 * @returns {NodeList} List of elements
 */
export function querySelectorAll(selector) {
  return document.querySelectorAll(selector);
}