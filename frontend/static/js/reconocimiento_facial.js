(() => {

  const seccionFacial = document.getElementById("capturaFacial");
  const registroForm = seccionFacial?.closest("form");
  if (seccionFacial && registroForm) {
    const video = document.getElementById("facialVideo");
    const camara = document.getElementById("facialCamara");
    const guia = document.getElementById("facialGuia");
    const cuenta = document.getElementById("facialCuenta");
    const estadoTexto = document.getElementById("facialEstado");
    const activar = document.getElementById("facialActivar");
    const detener = document.getElementById("facialDetener");
    const repetir = document.getElementById("facialRepetir");
    const consentimiento = document.getElementById("id_consentimiento_facial");
    // Comprueba la aceptación inicial o el consentimiento de la cuenta.
    const consentimientoAceptado = () => consentimiento
      ? consentimiento.checked : seccionFacial.dataset.consentimientoPrevio === "true";
    const foto = document.getElementById("id_foto_registro");
    const token = document.getElementById("id_captura_token");
    const preview = document.getElementById("facialPreview");
    const imagen = document.getElementById("facialFotoPreview");
    const rostros = document.getElementById("facialRostros");
    const progreso = document.getElementById("facialProgreso");
    const espera = document.getElementById("facialEspera");
    const canvas = document.createElement("canvas");
    canvas.width = 640;
    canvas.height = 480;
    const contexto = canvas.getContext("2d");
    let stream = null;
    let ciclo = 0;
    let temporizador = null;
    let vencimiento = null;
    let solicitud = null;
    let estadoFirmado = "";

    activar.addEventListener("click", abrirCamara);
    repetir.addEventListener("click", abrirCamara);
    detener.addEventListener("click", () => {
      // Ejecuta la acción del control pulsado.
      cerrarCamara();
      estadoTexto.textContent = "Cámara detenida.";
    });
    consentimiento?.addEventListener("change", () => {
      // Restablece la captura cuando cambia la aceptación.
      cerrarCamara();
      borrarFoto();
      estadoTexto.textContent = consentimientoAceptado()
        ? "Activa la cámara para comenzar." : "Acepta y activa la cámara.";
    });
    registroForm.addEventListener("submit", (evento) => {
      // Valida el envío y ejecuta la operación correspondiente.
      if (!consentimientoAceptado() || !foto.value || !token.value) {
        evento.preventDefault();
        estadoTexto.textContent = "Primero toma tu fotografía.";
        seccionFacial.scrollIntoView({ behavior: "smooth", block: "center" });
        activar.focus({ preventScroll: true });
      } else {
        cerrarCamara();
      }
    });
    document.addEventListener("visibilitychange", () => {
      // Pausa la cámara cuando la página deja de estar visible.
      if (document.hidden && stream) {
        cerrarCamara();
        estadoTexto.textContent = "Cámara en pausa. Actívala para continuar.";
      }
    });
    window.addEventListener("pagehide", cerrarCamara);

    activar.disabled = !consentimientoAceptado();

    if (consentimientoAceptado() && foto.value.startsWith("data:image/jpeg;base64,") && token.value) {
      mostrarFoto();
      estadoTexto.textContent = "Foto guardada. Revisa los campos marcados.";
    } else {
      borrarFoto();
    }
    seccionFacial.camara = {
      detener: cerrarCamara,
      limpiar() { cerrarCamara(); borrarFoto(); },
    };

    // Comprueba los permisos, abre la cámara e inicia el análisis.
    async function abrirCamara() {
      cerrarCamara();
      borrarFoto();

      if (!consentimientoAceptado()) {
        estadoTexto.textContent = "Acepta el consentimiento para continuar.";
        return;
      }
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia) {
        estadoTexto.textContent = "Usa HTTPS o localhost para abrir la cámara.";
        return;
      }

      const marca = ciclo;
      activar.disabled = true;
      detener.hidden = false;
      estadoTexto.textContent = "Permite el acceso a tu cámara.";
      try {
        const capturaStream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: "user", width: { ideal: 640 }, height: { ideal: 480 } },
          audio: false,
        });
        if (marca !== ciclo || !consentimientoAceptado()) {
          capturaStream.getTracks().forEach((track) => track.stop());
          return;
        }

        stream = capturaStream;
        video.srcObject = stream;
        camara.hidden = false;
        espera.hidden = true;
        await video.play();
        if (marca !== ciclo) return;
        stream.getVideoTracks().forEach((track) => track.addEventListener("ended", () => {
          // Actualiza el estado cuando se desconecta la cámara.
          if (marca !== ciclo) return;
          cerrarCamara();
          estadoTexto.textContent = "Cámara desconectada. Vuelve a activarla.";
        }));
        estadoTexto.textContent = "Centra tu rostro en el recuadro.";
        analizar(marca);
      } catch (error) {
        if (marca !== ciclo) return;
        cerrarCamara();
        const mensajes = {
          NotAllowedError: "Activa el permiso de cámara en tu navegador.",
          NotFoundError: "No encontramos una cámara conectada.",
          NotReadableError: "Cámara ocupada. Cierra otras aplicaciones.",
        };
        estadoTexto.textContent = mensajes[error.name] || "No se pudo abrir la cámara. Inténtalo de nuevo.";
      }
    }

    // Valida cada fotograma y conserva la captura firmada por el servidor.
    async function analizar(marca) {

      if (marca !== ciclo || !stream || !consentimientoAceptado()) return;
      let limite = null;
      try {
        if (!video.videoWidth || video.readyState < 2) return;

        const captura = fotograma();
        solicitud = new AbortController();
        limite = setTimeout(() => solicitud?.abort(), 1800);

        const respuesta = await fetch(seccionFacial.dataset.validacionUrl, {
          method: "POST",
          credentials: "same-origin",
          headers: { "X-CSRFToken": registroForm.elements.csrfmiddlewaretoken.value },
          body: new URLSearchParams({ foto: captura, estado: estadoFirmado, consentimiento: "true" }),
          signal: solicitud.signal,
        });
        if (marca !== ciclo) return;
        if (!respuesta.ok) {
          throw new Error(respuesta.status === 403
            ? "La sesión de la página venció. Recarga el formulario y vuelve a intentarlo."
            : "No se pudo validar la cámara. Revisa la conexión e inténtalo de nuevo.");
        }

        const resultado = await respuesta.json();
        if (marca !== ciclo || !consentimientoAceptado()) return;

        estadoTexto.textContent = resultado.mensaje;
        dibujarRostros(resultado.rostros, resultado.valida);
        if (!resultado.valida) {
          reiniciarCuenta();
          return;
        }
        estadoFirmado = resultado.estado;
        guia.classList.add("ready");
        cuenta.hidden = false;
        cuenta.textContent = resultado.restantes;
        progreso.style.width = `${(resultado.progreso || 0) * 100}%`;
        if (resultado.lista && resultado.captura_token) {

          foto.value = captura;
          token.value = resultado.captura_token;
          cerrarCamara();
          mostrarFoto();
          estadoTexto.textContent = resultado.mensaje;
          seccionFacial.dispatchEvent(new CustomEvent("facial:capturada", {
            detail: { foto: foto.value, token: token.value },
          }));
        }
      } catch (error) {
        if (marca !== ciclo) return;
        reiniciarCuenta();
        dibujarRostros();
        estadoTexto.textContent = error.name === "AbortError"
          ? "Conexión lenta. Intentando otra vez."
          : error.message;
      } finally {
        clearTimeout(limite);
        if (marca === ciclo && stream) {
          solicitud = null;
          temporizador = setTimeout(() => analizar(marca), 60);
        }
      }
    }

    // Recorta el video al formato 4:3 y lo convierte en JPEG.
    function fotograma() {

      const ancho = video.videoWidth;
      const alto = video.videoHeight;
      let origenAncho = ancho;
      let origenAlto = alto;
      if (ancho / alto > 4 / 3) origenAncho = alto * 4 / 3;
      else origenAlto = ancho * 3 / 4;
      contexto.drawImage(video, (ancho - origenAncho) / 2, (alto - origenAlto) / 2,
        origenAncho, origenAlto, 0, 0, 640, 480);
      return canvas.toDataURL("image/jpeg", 0.88);
    }

    // Muestra la captura y programa su vencimiento.
    function mostrarFoto() {
      imagen.src = foto.value;
      preview.hidden = false;
      repetir.hidden = false;
      activar.hidden = true;
      espera.hidden = true;
      progreso.style.width = "100%";

      clearTimeout(vencimiento);
      vencimiento = setTimeout(() => {
        borrarFoto();
        estadoTexto.textContent = "La foto venció. Toma otra.";
      }, 9 * 60 * 1000);
    }

    // Detiene el video, los temporizadores y las solicitudes pendientes.
    function cerrarCamara() {
      ciclo += 1;
      clearTimeout(temporizador);
      if (solicitud) solicitud.abort();
      solicitud = null;
      if (stream) stream.getTracks().forEach((track) => track.stop());
      stream = null;
      video.srcObject = null;
      camara.hidden = true;
      detener.hidden = true;
      activar.disabled = !consentimientoAceptado();
      reiniciarCuenta();
      dibujarRostros();
      espera.hidden = Boolean(foto.value);
    }

    // Borra la captura y comunica que la verificación quedó invalidada.
    function borrarFoto() {
      clearTimeout(vencimiento);
      foto.value = "";
      token.value = "";
      imagen.removeAttribute("src");
      preview.hidden = true;
      repetir.hidden = true;
      activar.hidden = false;
      seccionFacial.dispatchEvent(new CustomEvent("facial:invalidada"));
      espera.hidden = !camara.hidden;
    }

    // Restablece la estabilidad y el progreso de la captura.
    function reiniciarCuenta() {
      estadoFirmado = "";
      cuenta.hidden = true;
      cuenta.textContent = "";
      guia.classList.remove("ready");
      progreso.style.width = "0%";
    }

    // Dibuja los rostros detectados sobre el video en espejo.
    function dibujarRostros(cajas = [], valida = false) {
      while (rostros.children.length > cajas.length) rostros.lastChild.remove();
      cajas.forEach((caja, index) => {
        let cuadro = rostros.children[index];
        if (!cuadro) {
          cuadro = document.createElement("span");
          cuadro.className = "facialFace";
          rostros.appendChild(cuadro);
        }

        cuadro.style.left = `${(1 - caja.x - caja.ancho) * 100}%`;
        cuadro.style.top = `${caja.y * 100}%`;
        cuadro.style.width = `${caja.ancho * 100}%`;
        cuadro.style.height = `${caja.alto * 100}%`;
        cuadro.classList.toggle("ready", valida);
      });
    }
  }

})();
