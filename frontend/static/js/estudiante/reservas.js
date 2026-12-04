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
    const progress = timer.querySelector(".reservation-progress");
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
