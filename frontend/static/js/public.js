"use strict";

document.addEventListener("click", (evento) => {

    // Ejecuta la acción del control pulsado.
    const enlace = evento.target.closest('a[href*="#"]');

    if (!enlace) return;

    const urlEnlace = new URL(enlace.href, window.location.href);

    if (
        urlEnlace.origin !== location.origin ||
        urlEnlace.pathname !== location.pathname ||
        !urlEnlace.hash
    ) return;

    const elementoDestino = document.querySelector(
        decodeURIComponent(urlEnlace.hash)
    );

    if (!elementoDestino) return;

    evento.preventDefault();

    elementoDestino.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
});
