"use strict";
const menu = document.querySelector(".mobile-nav");
if (menu) {
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && menu.open) {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
  document.addEventListener("click", event => {
    if (!menu.contains(event.target) || event.target.closest("a")) menu.open = false;
  });
}

const filter = document.querySelector(".guide-filter");
if (filter) {
  const input = filter.querySelector("input");
  const cards = Array.from(document.querySelectorAll(".guides .tile"));
  function refineGuides() {
    const words = input.value.toLowerCase().trim().split(/\s+/);
    let count = 0;
    for (const card of cards) {
      const text = card.textContent.toLowerCase();
      card.hidden = !words.every(word => text.includes(word));
      if (!card.hidden) count++;
    }
    filter.querySelector("output").textContent = count ? count + (count === 1 ? " guide" : " guides") : "No guides match. Try fewer words.";
  }
  filter.hidden = false;
  input.addEventListener("input", refineGuides);
  refineGuides();
}
