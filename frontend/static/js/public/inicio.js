"use strict";

document.addEventListener("click", (e) => {
    const enlace = e.target.closest('a[href*="#"]');

    if (!enlace) return;

    const url = new URL(enlace.href, window.location.href);

    if (
        url.origin !== location.origin ||
        url.pathname !== location.pathname ||
        !url.hash
    ) return;

    const destino = document.querySelector(
        decodeURIComponent(url.hash)
    );

    if (!destino) return;

    e.preventDefault();

    destino.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
});