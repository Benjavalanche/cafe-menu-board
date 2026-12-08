/* Allergen and vegan icons, drawn as simple line art so they look the same on every computer. */
window.ALLERGENS = [
  { id: 'gluten', label: 'Gluten', svg: '<path d="M12 21V7"/><ellipse cx="9.6" cy="9.5" rx="1.9" ry="3" transform="rotate(-32 9.6 9.5)"/><ellipse cx="14.4" cy="9.5" rx="1.9" ry="3" transform="rotate(32 14.4 9.5)"/><ellipse cx="9.6" cy="14.5" rx="1.9" ry="3" transform="rotate(-32 9.6 14.5)"/><ellipse cx="14.4" cy="14.5" rx="1.9" ry="3" transform="rotate(32 14.4 14.5)"/><ellipse cx="12" cy="4.8" rx="1.5" ry="2.4"/>' },
  { id: 'milk', label: 'Milk', svg: '<path d="M9 3h6v3l2 3v11a1 1 0 0 1-1 1H8a1 1 0 0 1-1-1V9l2-3z"/><path d="M7 12.5h10"/>' },
  { id: 'egg', label: 'Eggs', svg: '<path d="M12 3c3.6 0 6 5 6 10a6 6 0 0 1-12 0c0-5 2.4-10 6-10z"/>' },
  { id: 'treenut', label: 'Tree nuts', svg: '<path d="M5 10.5h14"/><path d="M6 10.5C6 7.4 8.8 5 12 5s6 2.4 6 5.5"/><path d="M7 10.5v1.5a5 5 0 0 0 10 0v-1.5"/><path d="M12 5V3"/>' },
  { id: 'peanut', label: 'Peanuts', svg: '<path d="M12 3.5c2.3 0 3.8 1.7 3.8 3.8 0 1.2-.6 2-1 2.7-.3.6-.3 1.4 0 2 .5.8 1.2 1.7 1.2 3.1a4 4 0 0 1-8 0c0-1.4.7-2.3 1.2-3.1.3-.6.3-1.4 0-2-.4-.7-1-1.5-1-2.7 0-2.1 1.5-3.8 3.8-3.8z"/><path d="M11 7h.01M13 15.5h.01"/>' },
  { id: 'soy', label: 'Soy', svg: '<rect x="3" y="8" width="18" height="8" rx="4"/><circle cx="8" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="16" cy="12" r="1.5"/>' },
  { id: 'sesame', label: 'Sesame', svg: '<path d="M8 5c2 2.2 2.7 4.8 2.7 6.8a2.7 2.7 0 0 1-5.4 0C5.3 9.8 6 7.2 8 5z"/><path d="M16 9.5c2 2.2 2.7 4.8 2.7 6.8a2.7 2.7 0 0 1-5.4 0c0-2 .7-4.6 2.7-6.8z"/>' },
  { id: 'fish', label: 'Fish', svg: '<path d="M3 12c3-4.2 8-5.2 12-3l4.5-3v12L15 15c-4 2.2-9 1.2-12-3z"/><path d="M8 11.2h.01"/>' },
  { id: 'vegan', label: 'Vegan', svg: '<path d="M5 19C5 11 10 6 19 5c-1 9-6 14-14 14z"/><path d="M5 19l8-8"/>' }
];
window.allergenIcon = function (id, size) {
  var a = window.ALLERGENS.filter(function (x) { return x.id === id; })[0];
  if (!a) return null;
  var ns = 'http://www.w3.org/2000/svg';
  var svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.8');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('aria-hidden', 'true');
  if (size) { svg.setAttribute('width', size); svg.setAttribute('height', size); }
  svg.innerHTML = a.svg;  // fixed artwork from this file, never user text
  svg.setAttribute('class', 'al-icon al-' + id);
  return svg;
};
