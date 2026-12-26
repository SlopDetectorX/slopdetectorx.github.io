// Keep every passage and the five method descriptions in the HTML.
(() => {
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const reader = document.querySelector(".reader");
  if (reader) {
    reader.querySelector(".switch").hidden = false;
    const buttons = reader.querySelectorAll("button");
    const passages = reader.querySelector(".passages");
    const reactions = reader.querySelectorAll(".judgement");
    passages.setAttribute("aria-live", "polite");
    buttons.forEach((button, i) => button.addEventListener("click", () => {
      buttons.forEach(b => b.setAttribute("aria-pressed", b === button));
      passages.classList.toggle("alone", i === 0);
      reactions.forEach((reaction, n) => reaction.hidden = i !== n);
      [...passages.children].forEach((quote, n) => quote.hidden = i === 0 && n > 0);
    }));
  }

  const replay = document.querySelector(".replay");
  if (replay) {
    replay.hidden = reducedMotion.matches;
    replay.addEventListener("click", () => {
      const cards = document.querySelectorAll(".example");
      cards.forEach(card => card.classList.remove("seen"));
      // Let the browser apply the reset before playing the highlights again.
      void replay.offsetWidth;
      cards.forEach(card => card.classList.add("seen"));
    });
  }

  const methods = document.querySelectorAll(".process img");
  function methodFrame(img, play) {
    const url = new URL(img.src);
    url.hash = play ? "play" : "";
    if (img.src !== url.href) img.src = url.href;
  }
  reducedMotion.addEventListener("change", () => {
    if (replay) replay.hidden = reducedMotion.matches;
    if (reducedMotion.matches) methods.forEach(img => methodFrame(img, false));
  });
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const el = entry.target;
        el.classList.add("seen");
        if (el.matches(".process img") && !reducedMotion.matches) methodFrame(el, true);
        observer.unobserve(el);
      }
    }, {rootMargin: "0px 0px -4% 0px"});
    document.querySelectorAll(".example, .reader, .process img, .chart, .story").forEach(el => observer.observe(el));
  }
})();
