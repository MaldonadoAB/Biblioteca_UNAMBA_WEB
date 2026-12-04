"use strict";
(() => {
  const form = document.getElementById("recojoForm");
  if (!form) return;
  const seccion = document.getElementById("capturaFacial");
  const boton = document.getElementById("confirmarRecojo");
  const mensaje = document.getElementById("resultadoRecojo");
  const consentimiento = document.getElementById("id_consentimiento_facial");
  let terminado = false;
  let enCurso = false;
  seccion.addEventListener("facial:capturada", () => { if (!terminado) boton.disabled = false; });
  document.getElementById("facialRepetir").addEventListener("click", () => { boton.disabled = true; mensaje.hidden = true; });
  consentimiento.addEventListener("change", () => { boton.disabled = true; });
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (terminado || enCurso || !consentimiento.checked || !form.elements.foto_registro.value) return;
    enCurso = true; boton.disabled = true; mensaje.hidden = false; mensaje.className = "notice";
    mensaje.textContent = "Verificando el rostro y registrando el préstamo…";
    const datos = new FormData(form);
    datos.set("foto", form.elements.foto_registro.value);
    datos.set("consentimiento", "true");
    try {
      const response = await fetch(form.action, { method: "POST", credentials: "same-origin", body: datos,
        headers: { "X-CSRFToken": form.elements.csrfmiddlewaretoken.value } });
      if (response.redirected || response.status === 403) throw new Error("Tu sesión venció. Vuelve a entrar al panel.");
      const data = await response.json();
      mensaje.textContent = data.mensaje;
      mensaje.className = response.ok ? "form-notice success" : "notice error";
      terminado = response.ok;
      if (terminado) {
        seccion.camara?.detener();
        document.getElementById("facialRepetir").hidden = true;
        consentimiento.disabled = true;
      }
    } catch (error) {
      mensaje.className = "notice error";
      mensaje.textContent = error.message.includes("sesión") ? error.message : "No se recibió confirmación. Revisa el listado de préstamos antes de repetir.";
    } finally { enCurso = false; }
  });
})();
