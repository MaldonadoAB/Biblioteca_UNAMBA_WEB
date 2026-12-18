"use strict";

(() => {

  document.querySelectorAll("#registroForm, #loginForm").forEach((form) => {
    const esRegistro = form.id === "registroForm";

    form.addEventListener("input", (evento) => {
      // Actualiza las validaciones al editar los datos.
      evento.target.setCustomValidity?.("");
      if (!esRegistro) return;

      const campos = form.elements;
      campos.password_confirmacion.setCustomValidity(
        campos.password_confirmacion.value && campos.password.value !== campos.password_confirmacion.value
          ? "Las contraseñas deben coincidir." : ""
      );
      campos.correo.setCustomValidity(
        campos.correo.value && campos.correo.value.trim().toLowerCase() !== `${campos.codigo_estudiante.value}@unamba.edu.pe`
          ? "Usa tu código seguido de @unamba.edu.pe." : ""
      );
    });

    form.addEventListener("invalid", (evento) => {
      // Muestra el requisito que falta completar.
      const campo = evento.target;
      if (campo.validity.valueMissing) {
        campo.setCustomValidity(campo.type === "checkbox" ? "Acepta el consentimiento." : "Completa este campo.");
      } else if (campo.validity.typeMismatch) {
        campo.setCustomValidity("Ingresa un correo válido.");
      } else if (campo.validity.patternMismatch) {
        campo.setCustomValidity("Ingresa exactamente 6 dígitos.");
      }
    }, true);

    const toggle = form.querySelector("#togglePassword");
    if (!toggle) return;
    const password = form.querySelector("#password");
    const icono = form.querySelector("#eyeIcon");

    toggle.addEventListener("click", () => {

      // Ejecuta la acción del control pulsado.
      const mostrar = password.type === "password";
      password.type = mostrar ? "text" : "password";
      toggle.setAttribute("aria-pressed", String(mostrar));
      toggle.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
      icono.innerHTML = mostrar
        ? '<path d="M3 3L21 21M10.6 10.7A2 2 0 0 0 13.3 13.4M9.9 5.7A10.7 10.7 0 0 1 12 5.5C18.5 5.5 22 12 22 12A15.7 15.7 0 0 1 18.5 16.1M6.2 6.3C3.5 8.1 2 12 2 12S5.5 18.5 12 18.5C13.5 18.5 14.8 18.2 16 17.6" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
        : '<path d="M2 12S5.5 5.5 12 5.5S22 12 22 12S18.5 18.5 12 18.5S2 12 2 12Z" stroke="currentColor" stroke-width="1.8"/><circle cx="12" cy="12" r="3" stroke="currentColor" stroke-width="1.8"/>';
    });
  });
})();

(() => {

    const loginPage = document.querySelector(".loginPage");
    const homeUrl = loginPage?.dataset.homeUrl;

    if (!homeUrl) return;

    history.pushState({ loginGuard: true }, "", location.href);

    window.addEventListener("popstate", () => {
        // Regresa al inicio desde el historial del login.
        window.location.replace(homeUrl);
    });
})();
