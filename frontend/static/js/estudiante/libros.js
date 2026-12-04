"use strict";
(() => {
  const estado = document.getElementById("estadoEstudiante");
  if (estado) {
    fetch(estado.action, {
      method: "POST", credentials: "same-origin",
      headers: { "X-CSRFToken": estado.elements.csrfmiddlewaretoken.value },
    }).then(async (response) => {
      if (response.ok && !response.redirected && (await response.json()).liberadas > 0) location.reload();
    }).catch(() => {});
  }
  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("input", (event) => event.target.setCustomValidity?.(""));
    form.addEventListener("invalid", (event) => {
      if (event.target.validity.valueMissing) event.target.setCustomValidity("Completa este campo.");
    }, true);
  });
  document.addEventListener("click", (event) => {
    document.querySelectorAll(".student-notifications[open]").forEach((menu) => {
      if (!menu.contains(event.target)) menu.open = false;
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") document.querySelectorAll(".student-notifications").forEach((menu) => menu.open = false);
  });
})();
