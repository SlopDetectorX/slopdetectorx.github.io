// The initial HTML always shows the complete artwork, even without JavaScript.
(() => {
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const animations = document.querySelectorAll("#examples, .diagram");
  let play = 0;
  function animate(section) {
    if (reduce.matches) return;
    const picture = section.querySelector("picture");
    if (!picture) {
      const cards = section.querySelectorAll(".example");
      cards.forEach(card => card.classList.remove("seen"));
      void section.offsetWidth;
      cards.forEach(card => card.classList.add("seen"));
      return;
    }
    if (section.id === "method") {
      // Keep the five caption rules in time with the SVG frames in tools/panels.py.
      section.classList.remove("playing-steps");
      section.querySelectorAll(".process li").forEach((el, i) => {
        el.style.setProperty("--start", 475 * i + "ms");
      });
      void section.offsetWidth;
      section.classList.add("playing-steps");
    }
    // A fresh image URL restarts the original SVG timeline on replay.
    const suffix = "?play=" + ++play;
    for (const node of picture.children) {
      const key = node.tagName === "SOURCE" ? "srcset" : "src";
      node[key] = node[key].split(/[?#]/)[0] + suffix;
    }
  }
  // Wait for the drawing itself. A section heading can appear long before
  // the diagram enters the viewport, particularly on a phone.
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      const el = entry.target;
      const visible = Math.min(entry.boundingClientRect.height, innerHeight) * .6;
      if (!entry.isIntersecting || entry.intersectionRect.height < visible - 1) continue;
      if (el.matches(".example")) el.classList.add("seen");
      else animate(el.closest(".diagram"));
      observer.unobserve(el);
    }
  }, {threshold: [0, .2, .3, .4, .5, .6, .7, .8]});
  for (const section of animations) {
    const button = section.querySelector(".replay");
    button.hidden = reduce.matches;
    button.onclick = () => animate(section);
    section.querySelectorAll("picture, .example").forEach(el => observer.observe(el));
  }
  reduce.addEventListener("change", () => {
    for (const section of animations) section.querySelector(".replay").hidden = reduce.matches;
  });

  for (const art of document.querySelectorAll(".paper-art")) {
    const link = art.parentElement.querySelector(".zoom");
    const {plot} = art.dataset;
    const show = location => {
      const width = plot.startsWith("evolution-") ? 700 : plot === "families" ? 1640 : 1180;
      openGraphic(link.href, link.dataset.title, art.querySelector("img").alt,
        Math.max(width, art.clientWidth), target => {
          target.classList.add("paper-art");
          target.dataset.plot = plot;
          window.paperTips?.(target);
        }, location);
    };
    link.onclick = event => {
      if (event.metaKey || event.ctrlKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      show();
    };
    art.onclick = event => {
      if (event.target.closest("[data-tip], button, .ev-panel")) return;
      if (art.querySelector(".paper-slices")) {
        // A split panel occupies a different position from the paper version.
        // Start with the complete original to keep the context visible.
        show("fit");
      } else {
        const bounds = art.getBoundingClientRect();
        show([(event.clientX - bounds.left) / bounds.width, (event.clientY - bounds.top) / bounds.height]);
      }
    };
    window.paperTips?.(art);
    if (!plot.startsWith("evolution-")) window.reflowPaper?.(art);
  }

  const citation = document.getElementById("cite");
  function revealCitation() {
    if (location.hash === "#cite") citation.open = true;
  }
  window.addEventListener("hashchange", revealCitation);
  revealCitation();
})();
