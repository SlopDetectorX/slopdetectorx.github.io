// Reading interactions, shared by the project page and the case studies.
(() => {
  const arrow = '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M4 12h15m-6-6 6 6-6 6"/></svg>';
  for (const group of document.querySelectorAll(".excerpts")) {
    const quotes = [...group.querySelectorAll("blockquote")];
    const nav = document.createElement("div");
    nav.className = "paging";
    nav.setAttribute("role","group");
    nav.setAttribute("aria-label", group.closest("article").querySelector("h3").textContent + " excerpts");
    nav.innerHTML = `<span></span><button aria-label="Previous excerpt">${arrow}</button>
      <button aria-label="Next excerpt">${arrow}</button>`;
    group.after(nav);
    let current = 0;
    function change(delta) {
      current = (current + delta + quotes.length) % quotes.length;
      quotes.forEach((quote, i) => {
        quote.setAttribute("aria-hidden", current !== i);
      });
      nav.firstElementChild.textContent = `Excerpt ${current + 1} of ${quotes.length}`;
    }
    nav.querySelectorAll("button").forEach((button, i) =>
      button.addEventListener("click", () => change(i === 0 ? -1 : 1)));
    change(0);
    group.classList.add("paged");
    group.setAttribute("aria-live", "polite");
    // Optional touch navigation, without taking over vertical page scrolling.
    let start;
    group.addEventListener("touchstart", e => { start = e.touches[0]; }, {passive: true});
    group.addEventListener("touchend", e => {
      const dx = e.changedTouches[0].clientX - start.clientX;
      const dy = e.changedTouches[0].clientY - start.clientY;
      if (Math.abs(dx) > Math.max(50, Math.abs(dy) * 2)) change(dx < 0 ? 1 : -1);
    });
  }
  for (const meter of document.querySelectorAll(".counts meter")) {
    const track = document.createElement("span");
    track.className = "track";
    track.innerHTML = `<i style="width:${100 * meter.value / meter.max}%"></i>`;
    meter.replaceWith(track);
  }
  const reader = document.querySelector(".reader");
  if (reader) {
    const buttons = reader.querySelectorAll("button");
    const passages = reader.querySelector(".passages");
    passages.setAttribute("aria-live", "polite");
    const judgement = document.createElement("p");
    judgement.className = "judgement";
    reader.append(judgement);
    const reaction = ["The sentence feels natural.", "“Why does this expression appear thousands of times?”"];
    judgement.textContent = reaction[1];
    buttons.forEach((button, i) => button.addEventListener("click", () => {
      buttons.forEach(b => b.setAttribute("aria-pressed", b === button));
      passages.classList.toggle("alone", i === 0);
      judgement.textContent = reaction[i];
      [...passages.children].forEach((quote, n) => quote.hidden = i === 0 && n > 0);
    }));
  }

  const process = document.querySelector(".process");
  if (process) {
    // The five illustrations follow the paper's method diagram. Colors repeat
    // across steps so a model response can be followed through to its vector.
    const stack = (x, color) => `<g transform="translate(${x} 51)" stroke="${color}">
      <rect x="8" y="-8" width="36" height="29" rx="3" fill="white"/>
      <rect x="4" y="-4" width="36" height="29" rx="3" fill="white"/>
      <rect width="36" height="29" rx="3" fill="white"/>
      <path d="M7 8h22 M7 14h22 M7 20h13"/></g>`;
    const vector = (opacities, i) => `<g fill="${i === 3 ? 'var(--teal)' : 'var(--rose)'}">
      ${opacities.map((n, x) => `<rect class="tile" style="--offset:${(i*6+x)*25}ms" x="${37+x*15}" y="${[9,26,43,67][i]}" width="12" height="12" rx="2" opacity="${n/10}"/>`).join("")}
      <text x="21" y="${[19,36,53,77][i]}" font-size="15">${["m₁","m₂","m₃","H"][i]}</text></g>`;
    const drawings = [
      `<rect x="59" y="4" width="32" height="25" rx="4" fill="white" stroke="currentColor"/>
        <text x="75" y="22">qᵢ</text><path class="draw" pathLength="1" d="M75 29v7H37v7M75 36h38v7"/>
        ${stack(13, 'var(--rose)')}${stack(89, 'var(--teal)')}`,
      `<text x="39" y="30" font-size="28">Aa</text>
        <path d="M20 46h40M20 52h29M20 58h36M20 72h32M20 78h41"/>
        <path class="draw" pathLength="1" stroke="var(--gold)" stroke-width="6" d="M80 22h44"/>
        <path class="draw" pathLength="1" stroke="var(--rose)" stroke-width="6" d="M80 46h47M80 55h27"/>
        <path class="draw" pathLength="1" stroke="var(--teal)" stroke-width="6" d="M80 72h47M80 81h33"/>`,
      `${[21,45,69].map((y,i) => `<g transform="translate(11 ${y})"><text x="10" y="5">m${['₁','₂','₃'][i]}</text><g fill="var(--pink)" stroke="var(--rose)"><rect x="26" y="-6" width="12" height="12" rx="2"/><rect x="42" y="-6" width="12" height="12" rx="2"/></g></g>`).join("")}
        <path class="draw" pathLength="1" d="M72 21l30 24M72 69l30-24M72 45h30l-6-6M102 45l-6 6"/>
        <rect x="110" y="27" width="31" height="36" rx="4" fill="#fff" stroke="currentColor"/>
        <text x="125" y="52" font-size="22">V</text>`,
      [[4,2,7,9,4,6],[3,7,8,5,5,7],[7,2,5,6,9,3],[2,2,5,1,3,2]].map(vector).join(""),
      `<text x="75" y="38" font-size="24">Dist<tspan font-size="14" dy="-10">ℓ</tspan><tspan dy="10">(</tspan><tspan fill="var(--rose)">mᵢ</tspan>, <tspan fill="var(--teal)">H</tspan>)</text>
        <path class="draw" pathLength="1" d="M28 64H122m-6-5 6 5-6 5"/>
        <circle fill="var(--rose)" cx="28" cy="64" r="5"/>
        <circle fill="var(--teal)" cx="122" cy="64" r="5"/>`
    ];
    const steps = [...process.children];
    const description = document.createElement("div");
    description.className = "step-copy";
    description.id = "explanation";
    description.setAttribute("aria-live", "polite");
    process.after(description);
    const notes = steps.map(step => step.querySelector("p"));
    const buttons = steps.map((step, i) => {
      const button = document.createElement("button");
      button.setAttribute("aria-controls", description.id);
      button.innerHTML = `<svg aria-hidden="true" viewBox="0 0 150 90">${drawings[i]}</svg>
        ${step.querySelector("h3").textContent}`;
      step.style.setProperty("--delay", i * 280 + "ms");
      step.replaceChildren(button);
      button.addEventListener("click", () => select(i));
      return button;
    });
    function select(index) {
      buttons.forEach((btn, i) => btn.setAttribute("aria-pressed", i === index));
      description.replaceChildren(notes[index]);
      // Redraw the selected illustration without restarting the full sequence.
      const svg = buttons[index].querySelector("svg");
      svg.replaceWith(svg.cloneNode(true));
    }
    select(0);
  }

  // Play each graphic on first sight. New panels have their own entrance when selected.
  const sections = document.querySelectorAll(".example, .reader, .process, .chart, .story");
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add("seen");
          observer.unobserve(entry.target);
        }
      });
    }, {rootMargin: "0px 0px -4% 0px"});
    sections.forEach(section => observer.observe(section));
  } else {
    sections.forEach(section => section.classList.add("seen"));
  }
})();
