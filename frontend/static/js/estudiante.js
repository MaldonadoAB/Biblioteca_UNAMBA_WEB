"use strict";
(() => {

  const estado = document.getElementById("estadoEstudiante");

  if (estado) {

    fetch(estado.action, {
      method: "POST",
      credentials: "same-origin",
      headers: { "X-CSRFToken": estado.elements.csrfmiddlewaretoken.value },
    }).then(async (response) => {

      if (response.ok && !response.redirected && (await response.json()).liberadas > 0) location.reload();
    }).catch(() => {});
  }

  document.querySelectorAll("form[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {

      // Valida el envío y ejecuta la operación correspondiente.
      if (!confirm(form.dataset.confirm)) event.preventDefault();
    });
  });
  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("input", (event) => event.target.setCustomValidity?.(""));
    form.addEventListener("invalid", (event) => {
      // Muestra el requisito que falta completar.
      if (event.target.validity.valueMissing) event.target.setCustomValidity("Completa este campo.");
    }, true);
  });
  document.addEventListener("click", (event) => {
    // Ejecuta la acción del control pulsado.
    document.querySelectorAll(".studentNotifications[open]").forEach((menu) => {
      if (!menu.contains(event.target)) menu.open = false;
    });
  });
  document.addEventListener("keydown", (event) => {
    // Cierra los controles abiertos al pulsar Escape.
    if (event.key === "Escape") document.querySelectorAll(".studentNotifications").forEach((menu) => menu.open = false);
  });
})();

(() => {

  document.querySelectorAll("[data-toggle-password]").forEach((button) => {
    button.addEventListener("click", () => {

      // Ejecuta la acción del control pulsado.
      const input = button.closest(".passwordInputWrap")?.querySelector("input");
      if (!input) return;

      const mostrar = input.type === "password";
      input.type = mostrar ? "text" : "password";
      button.setAttribute("aria-pressed", String(mostrar));
      button.setAttribute(
        "aria-label",
        mostrar ? "Ocultar contrase\u00f1a" : "Mostrar contrase\u00f1a"
      );
    });
  });

  const modal = document.getElementById("perfilFotoModal");
  const form = document.getElementById("perfilFotoForm");
  const captura = document.getElementById("capturaFacial");

  if (!modal || !form || !captura) return;

  const abrir = document.getElementById("abrirPerfilFoto");
  const cerrar = document.getElementById("cerrarPerfilFoto");
  const cancelar = document.getElementById("cancelarPerfilFoto");
  const guardar = document.getElementById("guardarPerfilFoto");

  const mensaje = document.getElementById("mensajePerfilFoto");
  const resultado = document.getElementById("resultadoPerfilFoto");
  const estado = document.getElementById("estadoRegistroFacial");
  const titulo = document.getElementById("perfilFotoTitulo");

  const foto = document.getElementById("id_foto_registro");
  const token = document.getElementById("id_captura_token");

  let enCurso = false;

  abrir.addEventListener("click", () => {
    // Ejecuta la acción del control pulsado.
    limpiarModal();
    resultado.hidden = true;
    modal.showModal();
  });

  // Limpia la cámara, el formulario y los mensajes del diálogo.
  function limpiarModal() {
    captura.camara?.limpiar();

    form.reset();

    mensaje.hidden = true;
    mensaje.textContent = "";

    guardar.disabled = false;
    guardar.textContent = "Guardar fotografía";
  }

  cerrar.addEventListener("click", cerrarModal);
  cancelar.addEventListener("click", cerrarModal);

  // Cierra el diálogo cuando no hay una actualización en curso.
  function cerrarModal() {
    if (enCurso) return;

    modal.close();
  }

  modal.addEventListener("cancel", (evento) => {
    // Gestiona el cierre del diálogo y sus controles.
    if (enCurso) {
      evento.preventDefault();
    }
  });

  modal.addEventListener("close", () => {
    // Gestiona el cierre del diálogo y sus controles.
    limpiarModal();
    abrir.focus();
  });

  form.addEventListener("submit", async (evento) => {
    // Valida el envío y ejecuta la operación correspondiente.
    evento.preventDefault();

    if (enCurso) return;

    if (!foto.value || !token.value) {
      mostrarMensaje(
        "Completa la captura facial antes de continuar.",
        "error"
      );
      return;
    }

    const datos = new FormData(form);

    enCurso = true;

    guardar.disabled = true;
    cerrar.disabled = true;
    cancelar.disabled = true;

    guardar.textContent = "Validando fotografía...";

    mostrarMensaje(
      "Validando tu nueva fotografía facial. Espera un momento..."
    );

    captura.camara?.detener();

    try {

      const respuesta = await fetch(form.action, {
        method: "POST",
        body: datos,
        credentials: "same-origin",
        headers: {
          "X-Requested-With": "XMLHttpRequest"
        }
      });

      const tipoContenido =
        respuesta.headers.get("content-type") || "";

      if (!tipoContenido.includes("application/json")) {
        throw new Error(
          "No se pudo procesar la solicitud. Verifica tu sesión."
        );
      }

      const datosRespuesta = await respuesta.json();

      if (!respuesta.ok || !datosRespuesta.ok) {
        throw new Error(
          datosRespuesta.mensaje ||
          "No se pudo actualizar la fotografía."
        );
      }

      estado.textContent = "Fotografía registrada";
      estado.className = "studentBadge ACTIVO";

      abrir.textContent = "Actualizar fotografía facial";
      titulo.textContent = "Actualizar fotografía facial";

      resultado.textContent = datosRespuesta.mensaje;
      resultado.className = "studentNotice success";
      resultado.hidden = false;

      enCurso = false;

      modal.close();

    } catch (error) {
      mostrarMensaje(error.message, "error");

    } finally {
      enCurso = false;

      guardar.disabled = false;
      cerrar.disabled = false;
      cancelar.disabled = false;

      guardar.textContent = "Guardar fotografía";
    }
  });

  // Muestra el resultado de la actualización de fotografía.
  function mostrarMensaje(texto, tipo = "") {
    mensaje.hidden = false;
    mensaje.className = `studentNotice ${tipo}`.trim();
    mensaje.textContent = texto;
  }

})();
