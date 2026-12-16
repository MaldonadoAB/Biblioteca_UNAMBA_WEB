/* reservas.js */
"use strict";

(() => {
  const timers = document.querySelectorAll("[data-reservation-timer]");

  const formatRemaining = (milliseconds) => {
    const minutesTotal = Math.ceil(milliseconds / 60000);
    const days = Math.floor(minutesTotal / 1440);
    const hours = Math.floor((minutesTotal % 1440) / 60);
    const minutes = minutesTotal % 60;

    if (days > 0) return `${days} d ${hours} h ${minutes} min restantes`;
    if (hours > 0) return `${hours} h ${minutes} min restantes`;
    if (minutes > 0) return `${minutes} min restantes`;
    return "Menos de 1 min restante";
  };

  timers.forEach((timer) => {
    const startsAt = Date.parse(timer.dataset.start || "");
    const deadline = Date.parse(timer.dataset.deadline || "");
    const text = timer.querySelector("[data-countdown-text]");
    const progress = timer.querySelector(".reservationProgress");
    const fill = timer.querySelector("[data-progress-fill]");

    if (!Number.isFinite(startsAt) || !Number.isFinite(deadline) || !text || !progress || !fill) {
      if (text) text.textContent = "No se pudo calcular el plazo.";
      return;
    }

    const totalDuration = Math.max(1, deadline - startsAt);

    const update = () => {
      const now = Date.now();
      const remaining = deadline - now;
      const elapsed = Math.min(1, Math.max(0, (now - startsAt) / totalDuration));
      const percentage = Math.round(elapsed * 100);

      fill.style.width = `${percentage}%`;
      progress.setAttribute("aria-valuenow", String(percentage));

      if (remaining <= 0) {
        text.textContent = "El plazo de recojo terminó.";
        return false;
      }

      text.textContent = formatRemaining(remaining);
      return true;
    };

    if (!update()) return;
    const interval = window.setInterval(() => {
      if (!update()) window.clearInterval(interval);
    }, 1000);
  });
})();

/* reservas.js */
"use strict";

// Reserva real: captura, comparacion y confirmacion.
(() => {
  const form = document.getElementById("reservaVerificacion");
  if (!form) return;

  const captura = document.getElementById("capturaFacial");
  const confirmar = document.getElementById("confirmarMiReserva");
  const verificar = document.getElementById("verificarMiIdentidad");
  const certificado = document.getElementById("reservaCertificado");
  const resultado = document.getElementById("facialEstado");
  const repetir = document.getElementById("facialRepetir");
  const fechaRecojo = form.elements.fecha_recojo;
  const fechaConfirmada = document.getElementById("fechaRecojoConfirmada");

  let peticion = null;
  let intento = 0;
  let vencimiento = null;
  let enCurso = false;

  function hayCaptura() {
    return form.elements.foto_registro.value
      && form.elements.captura_token.value;
  }

  function mostrarResultado(mensaje, tipo = "") {
    resultado.hidden = false;

    resultado.className = tipo === "loading"
      ? "facialStatus reservaResult loading"
      : `facialStatus studentNotice ${tipo}`;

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
    fechaConfirmada.value = "";

    verificar.hidden = true;
    verificar.disabled = true;
    verificar.textContent = "Verificar mi identidad";

    repetir.disabled = false;

    resultado.className = "facialStatus";
    resultado.removeAttribute("aria-busy");
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
  });

  captura.addEventListener("facial:invalidada", reiniciar);

  repetir.addEventListener("click", reiniciar);

  fechaRecojo.addEventListener("input", () => {
    reiniciar();
    verificar.hidden = !hayCaptura();
    verificar.disabled = !hayCaptura();
    mostrarResultado("Fecha de recojo actualizada. Verifica tu identidad antes de confirmar.");
  });

  async function verificarIdentidad() {
    if (enCurso) return;

    reiniciar();

    if (!form.reportValidity()) {
      verificar.hidden = !hayCaptura();
      verificar.disabled = !hayCaptura();
      return;
    }

    if (!hayCaptura()) {
      mostrarResultado(
        "Primero toma tu fotografía."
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
          fecha_recojo: fechaRecojo.value,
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

      if (actual !== intento) return;

      if (response.ok && data.certificado) {

        mostrarResultado(
          "Tu rostro coincide. Ya puedes confirmar tu reserva.",
          "success"
        );

        certificado.value = data.certificado;
        fechaConfirmada.value = fechaRecojo.value;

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
        || fechaConfirmada.value !== fechaRecojo.value
        || !form.reportValidity()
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


    resultado.hidden = true;
    resultado.textContent = "";
  }

  document.getElementById("abrirReserva")
    ?.addEventListener("click", () => {
      limpiar();
      dialog.showModal();
    });

  document.getElementById("cerrarReserva")
    .addEventListener("click", () => dialog.close());

  dialog.addEventListener("close", limpiar);

  form.addEventListener("submit", (evento) => {
    evento.preventDefault();
  });

  captura.addEventListener("facial:invalidada", () => {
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
    resultado.className = "reservaResult loading";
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

      resultado.className = `reservaResult ${
        response.ok && data.coincide ? "success" : "error"
      }`;

      resultado.textContent = data.mensaje;

    } catch (error) {

      if (actual !== intento || !dialog.open) return;

      resultado.className = "reservaResult error";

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
