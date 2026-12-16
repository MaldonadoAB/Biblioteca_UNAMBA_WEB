// Navegación, avisos y formularios del estudiante.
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
    document.querySelectorAll(".studentNotifications[open]").forEach((menu) => {
      if (!menu.contains(event.target)) menu.open = false;
    });
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") document.querySelectorAll(".studentNotifications").forEach((menu) => menu.open = false);
  });
})();

// Contraseña y fotografía del perfil.
(() => {
  document.querySelectorAll("[data-toggle-password]").forEach((button) => {
    button.addEventListener("click", () => {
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

  function mostrarMensaje(texto, tipo = "") {
    mensaje.hidden = false;
    mensaje.className = `studentNotice ${tipo}`.trim();
    mensaje.textContent = texto;
  }

  function limpiarModal() {
    captura.camara?.limpiar();

    form.reset();

mensaje.hidden = true;
    mensaje.textContent = "";

    guardar.disabled = false;
    guardar.textContent = "Guardar fotografía";
  }

  function cerrarModal() {
    if (enCurso) return;

    modal.close();
  }

  abrir.addEventListener("click", () => {
    limpiarModal();
    resultado.hidden = true;
    modal.showModal();
  });

  cerrar.addEventListener("click", cerrarModal);
  cancelar.addEventListener("click", cerrarModal);

  modal.addEventListener("cancel", (evento) => {
    if (enCurso) {
      evento.preventDefault();
    }
  });

  modal.addEventListener("close", () => {
    limpiarModal();
    abrir.focus();
  });

  form.addEventListener("submit", async (evento) => {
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

})();
