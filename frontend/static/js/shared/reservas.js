
"use strict";

// Reserva real: captura, comparacion y confirmacion.
(() => {
  const form = document.getElementById("reservaVerificacion");
  if (!form) return;

  const captura = document.getElementById("capturaFacial");
  const consentimiento = document.getElementById("id_consentimiento_facial");
  const confirmar = document.getElementById("confirmarMiReserva");
  const verificar = document.getElementById("verificarMiIdentidad");
  const certificado = document.getElementById("reservaCertificado");
  const resultado = document.getElementById("facialEstado");
  const repetir = document.getElementById("facialRepetir");

  let peticion = null;
  let intento = 0;
  let vencimiento = null;
  let enCurso = false;

  function hayCaptura() {
    return consentimiento.checked
      && form.elements.foto_registro.value
      && form.elements.captura_token.value;
  }

  function mostrarResultado(mensaje, tipo = "") {
    resultado.hidden = false;

    resultado.className = tipo === "loading"
      ? "facial-status reserva-result loading"
      : `facial-status student-notice ${tipo}`;

    resultado.textContent = mensaje;
  }

  function reiniciar() {
    intento += 1;

    peticion?.abort();
    peticion = null;

    clearTimeout(vencimiento);

    enCurso = false;

    confirmar.disabled = true;
    confirmar.textContent = "Confirmar mi reserva →";

    certificado.value = "";

    verificar.hidden = true;
    verificar.disabled = true;
    verificar.textContent = "Verificar mi identidad";

    repetir.disabled = false;

    resultado.className = "facial-status";
    resultado.removeAttribute("aria-busy");
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
  });

  consentimiento.addEventListener("change", reiniciar);

  repetir.addEventListener("click", reiniciar);

  async function verificarIdentidad() {
    if (enCurso) return;

    reiniciar();

    if (!hayCaptura()) {
      mostrarResultado(
        "Primero acepta el consentimiento y toma tu fotografía."
      );
      return;
    }

    enCurso = true;

    const actual = intento;

    peticion = new AbortController();

    const limite = setTimeout(() => {
      if (actual === intento) peticion?.abort();
    }, 60000);

    mostrarResultado(
      "Validando tu identidad. Espera un momento…",
      "loading"
    );

    resultado.setAttribute("aria-busy", "true");

    verificar.disabled = true;
    verificar.textContent = "Verificando…";

    repetir.disabled = true;

    confirmar.disabled = true;
    confirmar.textContent = "Validando identidad…";

    try {
      const response = await fetch(form.action, {
        method: "POST",
        credentials: "same-origin",
        signal: peticion.signal,

        headers: {
          "X-CSRFToken": form.elements.csrfmiddlewaretoken.value
        },

        body: new URLSearchParams({
          foto: form.elements.foto_registro.value,
          captura_token: form.elements.captura_token.value,
          consentimiento: "true"
        }),
      });

      if (actual !== intento) return;

      if (response.redirected || response.status === 403) {
        throw new Error(
          "Tu sesión venció. Vuelve a iniciar sesión."
        );
      }

      const data = await response.json();

      if (actual !== intento || !consentimiento.checked) return;

      if (response.ok && data.certificado) {

        mostrarResultado(
          "Tu rostro coincide. Ya puedes confirmar tu reserva.",
          "success"
        );

        certificado.value = data.certificado;

        confirmar.disabled = false;
        confirmar.textContent = "Confirmar mi reserva →";

        verificar.hidden = true;

        vencimiento = setTimeout(() => {
          reiniciar();

          verificar.hidden = false;
          verificar.disabled = !hayCaptura();

          mostrarResultado(
            "La verificación venció. Pulsa Verificar mi identidad otra vez."
          );
        }, 115000);

      } else {

        mostrarResultado(
          data.mensaje
          || "No se pudo verificar tu identidad. Inténtalo nuevamente.",
          "error"
        );
      }

    } catch (error) {

      if (actual !== intento) return;

      mostrarResultado(
        error.message.includes("sesión")
          ? error.message
          : error.name === "AbortError"
            ? "La verificación tardó demasiado. Pulsa Reintentar verificación."
            : "No se pudo conectar con la verificación facial. Pulsa Reintentar verificación.",
        "error"
      );

    } finally {

      clearTimeout(limite);

      if (actual === intento) {

        enCurso = false;
        peticion = null;

        repetir.disabled = false;

        resultado.removeAttribute("aria-busy");

        confirmar.textContent = "Confirmar mi reserva →";

        if (!certificado.value) {

          confirmar.disabled = true;

          verificar.hidden = false;
          verificar.disabled = !hayCaptura();
          verificar.textContent = "Reintentar verificación";
        }
      }
    }
  }

  captura.addEventListener(
    "facial:capturada",
    verificarIdentidad
  );

  verificar.addEventListener(
    "click",
    verificarIdentidad
  );

  window.addEventListener("pageshow", () => {
    if (hayCaptura() && !certificado.value) {
      verificarIdentidad();
    }
  });

  document.getElementById("confirmarReservaForm")
    .addEventListener("submit", (event) => {

      if (
        enCurso
        || !certificado.value
        || !consentimiento.checked
      ) {
        event.preventDefault();
        return;
      }

      confirmar.disabled = true;
      confirmar.textContent = "Confirmando tu reserva…";
    });

  window.addEventListener("pagehide", reiniciar);

})();


// Dialogo de prueba existente.
(() => {

  const dialog = document.getElementById("reservaDialog");
  if (!dialog) return;

  const form = document.getElementById("reservaPruebaForm");
  const captura = document.getElementById("capturaFacial");
  const resultado = document.getElementById("reservaResultado");
  const repetir = document.getElementById("facialRepetir");
  const consentimiento = document.getElementById("id_consentimiento_facial");

  let peticion = null;
  let intento = 0;

  function cancelar() {
    intento += 1;
    peticion?.abort();
    peticion = null;
    repetir.disabled = false;
  }

  function limpiar() {
    cancelar();

    captura.camara?.limpiar();

    consentimiento.checked = false;
    consentimiento.dispatchEvent(new Event("change"));

    resultado.hidden = true;
    resultado.textContent = "";
  }

  document.getElementById("abrirReserva")
    .addEventListener("click", () => {
      limpiar();
      dialog.showModal();
    });

  document.getElementById("cerrarReserva")
    .addEventListener("click", () => dialog.close());

  dialog.addEventListener("close", limpiar);

  form.addEventListener("submit", (evento) => {
    evento.preventDefault();
  });

  consentimiento.addEventListener("change", () => {
    cancelar();
    resultado.hidden = true;
  });

  repetir.addEventListener("click", () => {
    cancelar();
    resultado.hidden = true;
  });

  captura.addEventListener("facial:capturada", async (evento) => {

    cancelar();

    const actual = intento;

    peticion = new AbortController();

    const limite = setTimeout(() => {
      if (actual === intento) peticion?.abort();
    }, 45000);

    resultado.hidden = false;
    resultado.className = "reserva-result loading";
    resultado.textContent = "Validando tu identidad. Espera un momento…";

    repetir.disabled = true;

    try {

      const response = await fetch(form.action, {

        method: "POST",
        credentials: "same-origin",

        headers: {
          "X-CSRFToken": form.elements.csrfmiddlewaretoken.value
        },

        signal: peticion.signal,

        body: new URLSearchParams({
          foto: evento.detail.foto,
          captura_token: evento.detail.token,
          consentimiento: "true"
        }),
      });

      if (actual !== intento || !dialog.open) return;

      if (response.redirected || response.status === 403) {
        throw new Error(
          "Tu sesión venció. Vuelve a iniciar sesión."
        );
      }

      const data = await response.json();

      if (actual !== intento || !dialog.open) return;

      resultado.className = `reserva-result ${
        response.ok && data.coincide ? "success" : "error"
      }`;

      resultado.textContent = data.mensaje;

    } catch (error) {

      if (actual !== intento || !dialog.open) return;

      resultado.className = "reserva-result error";

      resultado.textContent = error.name === "AbortError"
        ? "La comparación tardó demasiado. Vuelve a probar."
        : error.message.includes("sesión")
          ? error.message
          : "Sin conexión. Vuelve a probar.";

    } finally {

      clearTimeout(limite);

      if (actual === intento) {
        repetir.disabled = false;
      }
    }
  });

})();
