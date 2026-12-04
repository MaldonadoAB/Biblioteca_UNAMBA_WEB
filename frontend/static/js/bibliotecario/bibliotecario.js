"use strict";
(() => {
  const menu = document.getElementById("menuToggle");
  const overlay = document.getElementById("menuOverlay");
  function cerrar() { document.body.classList.remove("menu-open"); menu?.setAttribute("aria-expanded", "false"); if (overlay) overlay.hidden = true; }
  menu?.addEventListener("click", () => {
    const abierto = document.body.classList.toggle("menu-open");
    menu.setAttribute("aria-expanded", String(abierto)); overlay.hidden = !abierto;
  });
  overlay?.addEventListener("click", cerrar);
  document.addEventListener("keydown", (event) => { if (event.key === "Escape") cerrar(); });
  document.querySelectorAll("form[data-confirm]").forEach((form) => form.addEventListener("submit", (event) => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  }));
  document.querySelectorAll(".bar-chart").forEach((chart) => {
    const barras = [...chart.querySelectorAll("[data-bar-value]")];
    const maximo = Math.max(1, ...barras.map((bar) => Number(bar.dataset.barValue)));
    barras.forEach((bar) => bar.style.setProperty("--bar-height", `${Number(bar.dataset.barValue) / maximo * 125}px`));
  });
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("input", (event) => event.target.setCustomValidity?.(""));
    form.addEventListener("invalid", (event) => {
      if (event.target.validity.valueMissing) event.target.setCustomValidity("Completa este campo.");
      else if (event.target.validity.typeMismatch) event.target.setCustomValidity("Revisa este valor.");
    }, true);
  });
})();
