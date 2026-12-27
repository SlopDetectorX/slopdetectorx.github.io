// Shared zoom controls for original paper artwork and interactive analysis.
const openGraphic = (() => {
  const id = name => document.getElementById(name);
  // The vector overviews preserve simultaneous comparisons and the original labels.
  const viewer = document.createElement("dialog");
  viewer.setAttribute("aria-labelledby", "viewer-title");
  viewer.innerHTML = `<div class="tools"><b id="viewer-title"></b>
    <button aria-label="Zoom out">−</button><button aria-label="Zoom in">+</button>
    <button aria-label="Close" autofocus>×</button></div>
    <div class="pan" tabindex="0" aria-label="Scrollable graphic"><div class="graphic"><img alt=""></div></div>`;
  document.body.append(viewer);
  const [minus, plus, close] = viewer.querySelectorAll("button");
  const graphic = viewer.querySelector(".graphic");
  const enlarged = viewer.querySelector("img");
  const pan = viewer.querySelector(".pan");
  let zoom, fit;
  function resize(scale) {
    const cx = (pan.scrollLeft + pan.clientWidth / 2) / pan.scrollWidth;
    const cy = (pan.scrollTop + pan.clientHeight / 2) / pan.scrollHeight;
    zoom = Math.min(6, Math.max(fit, scale));
    graphic.style.width = zoom * 100 + "%";
    minus.disabled = zoom === fit;
    plus.disabled = zoom === 6;
    pan.scrollLeft = cx * pan.scrollWidth - pan.clientWidth / 2;
    pan.scrollTop = cy * pan.scrollHeight - pan.clientHeight / 2;
  }
  minus.onclick = () => resize(zoom - .5);
  plus.onclick = () => resize(zoom + .5);
  close.onclick = () => viewer.close();
  viewer.onclick = e => { if (e.target === viewer) viewer.close(); };

  function fitGraphic(width = 0) {
    fit = Math.min(1, (pan.clientHeight - 2) / pan.clientWidth * enlarged.naturalWidth / enlarged.naturalHeight);
    resize(width / pan.clientWidth);
    pan.scrollTop = 0;
    pan.scrollLeft = 0;
  }
  window.addEventListener("resize", () => {
    if (viewer.open && enlarged.naturalWidth) fitGraphic();
  });
  viewer.addEventListener("close", () => {
    chartDetails.hide();
    graphic.querySelector("svg")?.remove();
    graphic.classList.remove("paper-art");
    delete graphic.dataset.plot;
  });
  function openGraphic(src, title, alt, width = 0, overlay = null) {
    chartDetails.hide();
    if (!viewer.showModal) {
      window.location.href = src;
      return;
    }
    id("viewer-title").textContent = title;
    enlarged.alt = alt;
    enlarged.style.visibility = "hidden";
    viewer.classList.toggle("small", src.includes("/method/"));
    viewer.showModal();
    if (overlay) overlay(graphic);
    enlarged.onload = () => {
      fitGraphic(width);
      enlarged.style.visibility = "";
    };
    enlarged.onerror = () => {
      enlarged.style.visibility = "";
      id("viewer-title").textContent = "Graphic unavailable";
    };
    enlarged.src = src;
  }
  for (const link of document.querySelectorAll(".overview, .process a, .canvas")) {
    link.onclick = e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      const step = link.closest("li");
      const title = step ? step.querySelector("h3").textContent : link.dataset.title || link.textContent;
      openGraphic(link.href, title, step ? link.querySelector("img").alt : link.dataset.description);
    };
  }

  return openGraphic;
})();
