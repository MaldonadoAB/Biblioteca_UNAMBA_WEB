"use strict";
(() => {

  const menu = document.getElementById("menuToggle");
  const overlay = document.getElementById("menuOverlay");

  menu?.addEventListener("click", () => {
    // Ejecuta la acción del control pulsado.
    const abierto = document.body.classList.toggle("menuOpen");
    menu.setAttribute("aria-expanded", String(abierto));
    overlay.hidden = !abierto;
  });
  overlay?.addEventListener("click", cerrar);
  document.addEventListener("keydown", (event) => {
    // Cierra los controles abiertos al pulsar Escape.
    if (event.key === "Escape") cerrar();
  });
  document.querySelectorAll("form[data-confirm]").forEach((form) => form.addEventListener("submit", (event) => {
    // Valida el envío y ejecuta la operación correspondiente.
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  }));

  document.querySelectorAll(".barChart").forEach((chart) => {
    const barras = [...chart.querySelectorAll("[data-bar-value]")];
    const maximo = Math.max(1, ...barras.map((bar) => Number(bar.dataset.barValue)));

    barras.forEach((bar) => bar.style.setProperty("--bar-height", `${Number(bar.dataset.barValue) / maximo * 125}px`));
  });

  document.querySelectorAll("form").forEach((form) => {
    form.addEventListener("input", (event) => event.target.setCustomValidity?.(""));
    form.addEventListener("invalid", (event) => {
      // Muestra el requisito que falta completar.
      if (event.target.validity.valueMissing) event.target.setCustomValidity("Completa este campo.");
      else if (event.target.validity.typeMismatch) event.target.setCustomValidity("Revisa este valor.");
    }, true);
  });

  // Cierra el menú y restablece sus controles.
  function cerrar() {
    document.body.classList.remove("menuOpen");
    menu?.setAttribute("aria-expanded", "false");
    if (overlay) overlay.hidden = true;
  }
})();

(() => {

  const form = document.getElementById("recojoForm");
  const captura = document.getElementById("capturaFacial");
  if (!form || !captura) return;

  const confirmar = document.getElementById("confirmarRecojo");
  const activar = document.getElementById("facialActivar");
  const repetir = document.getElementById("facialRepetir");
  const detener = document.getElementById("facialDetener");
  const estadoCaptura = document.getElementById("facialEstado");
  const resultado = document.getElementById("resultadoRecojo");
  const certificado = document.getElementById("recojoCertificado");
  const consultar = document.getElementById("consultarPrestamos");
  const campos = [form.elements.fecha_vencimiento, form.elements.observacion];

  let fase = "pendiente";
  let intento = 0;
  let peticion = null;
  let vencimiento = null;

  activar.addEventListener("click", iniciarCaptura);
  repetir.addEventListener("click", iniciarCaptura);

  // Valida el formulario antes de iniciar la captura facial.
  function iniciarCaptura(evento) {
    if (!form.reportValidity()) {
      evento.stopImmediatePropagation();
      return;
    }
    invalidar("Capturando el rostro del estudiante…");
    estadoCaptura.hidden = false;
  }

  captura.addEventListener("facial:invalidada", () => invalidar());
  campos.forEach((campo) => {
    campo.addEventListener("input", () => {
      // Actualiza las validaciones al editar los datos.
      invalidar("Los datos cambiaron. Repite la verificación facial.");
    });
  });

  // Invalida la prueba anterior y bloquea la entrega.
  function invalidar(mensaje = "Pendiente de verificación facial") {
    if (fase === "entregado" || fase === "confirmando") return;
    intento += 1;
    peticion?.abort();
    peticion = null;
    clearTimeout(vencimiento);
    certificado.value = "";
    confirmar.disabled = true;
    fase = "pendiente";
    repetir.disabled = false;
    bloquearDatos(false);
    mostrar(mensaje);
  }

  captura.addEventListener("facial:capturada", async () => {

    // Procesa la captura facial y solicita la verificación.
    if (fase === "entregado" || fase === "confirmando") return;
    invalidar();
    if (!form.reportValidity()) return;

    const actual = intento;
    const datos = new FormData(form);
    datos.set("foto", form.elements.foto_registro.value);
    datos.delete("foto_registro");
    fase = "verificando";
    peticion = new AbortController();
    const limite = setTimeout(() => peticion?.abort(), 60000);
    bloquearDatos(true);
    repetir.disabled = true;
    estadoCaptura.hidden = true;
    mostrar("Comparando el rostro con la fotografía registrada…");

    try {

      const respuesta = await fetch(form.dataset.verificacionUrl, {
        method: "POST",
        credentials: "same-origin",
        signal: peticion.signal,
        body: datos,
        headers: { "X-CSRFToken": form.elements.csrfmiddlewaretoken.value },
      });
      if (actual !== intento) return;
      if (respuesta.redirected || respuesta.status === 403) {
        throw new Error("Tu sesión venció. Vuelve a iniciar sesión.");
      }

      const datosRespuesta = await respuesta.json();
      if (actual !== intento) return;
      if (!respuesta.ok || datosRespuesta.verificado !== true || !datosRespuesta.certificado) {
        throw new Error(datosRespuesta.mensaje || "No se pudo verificar la identidad.");
      }

      certificado.value = datosRespuesta.certificado;
      fase = "verificado";
      confirmar.disabled = false;
      mostrar(datosRespuesta.mensaje, "success");
      const segundos = Math.min(120, Number(datosRespuesta.vigencia) || 120);
      vencimiento = setTimeout(() => {
        invalidar("La verificación venció. Iníciala de nuevo.");
      }, Math.max(1, segundos - 2) * 1000);
    } catch (error) {
      if (actual !== intento) return;
      certificado.value = "";
      confirmar.disabled = true;
      fase = "pendiente";
      mostrar(error.name === "AbortError"
        ? "La verificación tardó demasiado. Vuelve a intentarlo."
        : error.message, "error");
    } finally {
      clearTimeout(limite);
      if (actual === intento) {
        peticion = null;
        repetir.disabled = false;
        bloquearDatos(false);
      }
    }
  });

  form.addEventListener("submit", async (evento) => {
    // Valida el envío y ejecuta la operación correspondiente.
    evento.preventDefault();

    if (fase !== "verificado" || !certificado.value) {
      if (fase !== "entregado" && fase !== "confirmando") {
        mostrar("Verifica la identidad antes de confirmar la entrega.", "error");
      }
      return;
    }
    if (!form.reportValidity()) return;

    const datos = new FormData(form);
    datos.delete("foto_registro");
    datos.delete("captura_token");
    fase = "confirmando";
    confirmar.disabled = true;
    activar.disabled = true;
    repetir.disabled = true;
    detener.disabled = true;
    bloquearDatos(true);
    clearTimeout(vencimiento);
    mostrar("Confirmando la entrega del libro…");

    try {

      const respuesta = await fetch(form.action, {
        method: "POST",
        credentials: "same-origin",
        body: datos,
        headers: { "X-CSRFToken": form.elements.csrfmiddlewaretoken.value },
      });
      if (respuesta.redirected || respuesta.status === 403) {
        throw new Error("Tu sesión venció. Vuelve a iniciar sesión.");
      }

      const datosRespuesta = await respuesta.json();
      if (!respuesta.ok || !datosRespuesta.prestamo) {
        throw new Error(datosRespuesta.mensaje || "No se confirmó la entrega.");
      }

      fase = "entregado";
      certificado.value = "";
      captura.camara?.detener();
      repetir.hidden = true;
      detener.hidden = true;
      consultar.hidden = false;
      mostrar(datosRespuesta.mensaje, "success");
    } catch (error) {
      fase = "pendiente";
      certificado.value = "";
      mostrar(error.message.includes("sesión") || error.message.includes("Verifica")
        ? error.message
        : "No se recibió confirmación. Consulta los préstamos antes de repetir.", "error");
    } finally {
      confirmar.disabled = true;
      if (fase !== "entregado") {
        activar.disabled = false;
        repetir.disabled = false;
        detener.disabled = false;
        bloquearDatos(false);
      }
    }
  });

  window.addEventListener("pagehide", () => {
    // Cancela las operaciones locales al abandonar la página.
    peticion?.abort();
    clearTimeout(vencimiento);
    certificado.value = "";
    confirmar.disabled = true;
    if (fase !== "entregado" && fase !== "confirmando") fase = "pendiente";
  });

  // Muestra el estado de la entrega.
  function mostrar(mensaje, tipo = "") {
    resultado.textContent = mensaje;
    resultado.dataset.estado = tipo;
  }

  // Controla la edición de los datos durante la verificación.
  function bloquearDatos(bloquear) {
    campos.forEach((campo) => { campo.readOnly = bloquear; });
  }
})();
function mostrarPassword(boton) {
    const input = boton.parentElement.querySelector("input");
    const mostrar = input.type === "password";

    input.type = mostrar ? "text" : "password";

    boton.setAttribute("aria-pressed", mostrar);

    boton.setAttribute(
        "aria-label",
        mostrar ? "Ocultar contraseña" : "Mostrar contraseña"
    );

    boton.style.opacity = mostrar ? "0.5" : "1";
}