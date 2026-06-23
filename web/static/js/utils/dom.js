// DOM utilities for safe element creation
// web/static/js/utils/dom.js

import { createSafeElement } from '../utils/sanitize.js';

/**
 * Cria um elemento de imagem de forma segura
 * @param {Object} options - Opções para a imagem
 * @param {string} options.src - URL da imagem
 * @param {string} options.alt - Texto alternativo
 * @param {string} options.className - Classe CSS
 * @returns {HTMLImageElement} Elemento de imagem
 */
export function createSafeImg({ src, alt, className } = {}) {
  const img = document.createElement('img');
  if (src) img.src = src;
  if (alt) img.alt = alt;
  if (className) img.className = className;
  img.loading = 'lazy'; // Lazy loading for performance
  return img;
}

/**
 * Cria um elemento de link de forma segura
 * @param {Object} options - Opções para o link
 * @param {string} options.href - URL de destino
 * @param {string} options.text - Texto do link
 * @param {string} options.className - Classe CSS
 * @param {boolean} options.externo - Se é link externo (abre em nova aba)
 * @returns {HTMLAnchorElement} Elemento de link
 */
export function createSafeLink({ href, text, className, externo = false } = {}) {
  const link = document.createElement('a');
  if (href) link.href = href;
  if (text) link.textContent = text;
  if (className) link.className = className;
  if (externo) {
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
  }
  return link;
}

/**
 * Cria um elemento de título de forma segura
 * @param {Object} options - Opções para o título
 * @param {string} options.text - Texto do título
 * @param {number} options.level - Nível do título (1-6)
 * @param {string} options.className - Classe CSS
 * @returns {HTMLHeadingElement} Elemento de título
 */
export function createSafeHeading({ text, level = 2, className } = {}) {
  const heading = document.createElement(`h${level}`);
  if (text) heading.textContent = text;
  if (className) heading.className = className;
  return heading;
}

/**
 * Cria um elemento de parágrafo de forma segura
 * @param {Object} options - Opções para o parágrafo
 * @param {string} options.text - Texto do parágrafo
 * @param {string} options.className - Classe CSS
 * @returns {HTMLParagraphElement} Elemento de parágrafo
 */
export function createSafeParagraph({ text, className } = {}) {
  const p = document.createElement('p');
  if (text) p.textContent = text;
  if (className) p.className = className;
  return p;
}

/**
 * Cria um contêiner div de forma segura
 * @param {Object} options - Opções para o div
 * @param {string} options.className - Classe CSS
 * @param {HTMLElement[]} options.children - Elementos filho
 * @returns {HTMLDivElement} Elemento div
 */
export function createSafeDiv({ className, children = [] } = {}) {
  const div = document.createElement('div');
  if (className) div.className = className;
  children.forEach(child => div.appendChild(child));
  return div;
}

export {
  createSafeImg,
  createSafeLink,
  createSafeHeading,
  createSafeParagraph,
  createSafeDiv,
  createSafeElement // from sanitize.js
};