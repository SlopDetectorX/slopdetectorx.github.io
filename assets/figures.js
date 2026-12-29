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

  const replay = document.querySelector("#examples .replay");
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

  const process = document.querySelector(".process");
  if (process) {
    const layout = process.parentElement;
    const player = layout.querySelector(".player");
    const canvas = player.querySelector(".canvas");
    const thumbBar = player.querySelector(".filmstrip");
    const run = player.querySelector(".run");
    const progress = player.querySelector("progress");
    const replayAll = player.querySelector(".restart");
    const wide = matchMedia("(min-width: 861px)");
    const steps = Array.from(process.children, (item, i) => {
      const heading = item.querySelector("h3");
      const label = heading.textContent;
      const link = item.querySelector("a");
      const image = link.querySelector("img");
      const trigger = document.createElement("button");
      trigger.textContent = label;
      heading.replaceChildren(trigger);
      const replay = document.createElement("button");
      replay.className = "replay mini";
      replay.textContent = "Replay";
      replay.setAttribute("aria-label", "Replay " + label);
      item.append(replay);
      const thumb = document.createElement("button");
      thumb.setAttribute("aria-label", "Show " + label);
      thumbBar.append(thumb);
      thumb.onclick = trigger.onclick = () => show(i, false);
      replay.onclick = () => draw(link, i, true);
      return {item, trigger, label, link, image, thumb, replay};
    });
    let current = 0;
    let running = false;
    let single = false;
    let inView = false;
    let elapsed = 0;
    let last;
    let frame;
    const duration = 4300;
    function draw(target, i, animate) {
      target.querySelector("svg")?.remove();
      target.insertAdjacentHTML("beforeend", scenes[i]);
      target.querySelector("svg").classList.toggle("building", animate);
    }
    function toggleMotion() {
      cancelAnimationFrame(frame);
      const active = inView && !document.hidden && running && wide.matches && !reducedMotion.matches;
      player.classList.toggle("paused", !active && !single);
      run.setAttribute("aria-label", running ? "Pause animation" : "Play animation");
      run.querySelector("span").textContent = running ? "Pause" : "Play";
      run.classList.toggle("playing", running);
      if (active) {
        last = performance.now();
        frame = requestAnimationFrame(tick);
      }
    }
    function tick(now) {
      elapsed += now - last;
      last = now;
      progress.value = current + elapsed / duration;
      if (elapsed < duration) frame = requestAnimationFrame(tick);
      else if (current < steps.length - 1) show(current + 1, true);
      else {
        running = false;
        toggleMotion();
      }
    }
    function show(i, play) {
      current = i;
      elapsed = 0;
      // A chosen step builds once and stays in place for reading.
      single = !play && !reducedMotion.matches;
      running = play && !reducedMotion.matches;
      progress.value = i;
      const {label, image, link} = steps[i];
      player.querySelector("h3").textContent = label;
      player.querySelector(".step-index").textContent = "Step " + (i + 1) + " of " + steps.length;
      canvas.href = link.href;
      canvas.setAttribute("aria-label","Enlarge diagram. " + image.alt);
      canvas.dataset.description = image.alt;
      canvas.dataset.title = label;
      draw(canvas, i, !reducedMotion.matches);
      steps.forEach(({item, trigger, thumb}, j) => {
        trigger.setAttribute("aria-pressed", j === i);
        thumb.setAttribute("aria-pressed", j === i);
        item.classList.toggle("active", j === i);
      });
      toggleMotion();
    }
    replayAll.onclick = () => show(0, true);
    run.onclick = () => {
      if (!running && elapsed >= duration) return show(0, true);
      single = false;
      running = !running;
      toggleMotion();
    };
    const mobile = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting || entry.intersectionRatio < .45) continue;
        const i = steps.findIndex(s => s.link === entry.target);
        if (!wide.matches && !reducedMotion.matches) draw(entry.target, i, true);
        mobile.unobserve(entry.target);
      }
    }, {threshold: .45});
    const observer = new IntersectionObserver(entries => {
      inView = entries[0].intersectionRatio >= .45;
      toggleMotion();
    }, {threshold: .45});
    // Links on the overview open the matching stage and hold it for reading.
    function linkedStep() {
      return steps.findIndex(({item}) => location.hash === "#" + item.id);
    }
    window.addEventListener("hashchange", () => {
      const i = linkedStep();
      if (wide.matches && i >= 0) show(i, false);
    });
    function arrange() {
      mobile.disconnect();
      observer.disconnect();
      inView = false;
      cancelAnimationFrame(frame);
      player.hidden = !wide.matches;
      steps.forEach(({image, link, thumb, trigger, replay}, i) => {
        trigger.disabled = !wide.matches;
        link.hidden = wide.matches;
        replay.hidden = wide.matches || reducedMotion.matches;
        link.querySelector("svg")?.remove();
        (wide.matches ? thumb : link).append(image);
        if (!wide.matches && !reducedMotion.matches) mobile.observe(link);
      });
      if (wide.matches) {
        run.hidden = replayAll.hidden = reducedMotion.matches;
        const i = linkedStep();
        show(Math.max(i, 0), i < 0);
        observer.observe(player);
      } else canvas.replaceChildren();
    }
    document.addEventListener("visibilitychange", toggleMotion);
    wide.addEventListener("change", arrange);
    reducedMotion.addEventListener("change", arrange);
    arrange();
    layout.classList.add("ready");
  }
  reducedMotion.addEventListener("change", () => {
    if (replay) replay.hidden = reducedMotion.matches;
  });
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (!entry.isIntersecting) continue;
        const el = entry.target;
        el.classList.add("seen");
        observer.unobserve(el);
      }
    }, {rootMargin: "0px 0px -4% 0px"});
    document.querySelectorAll(".example, .reader, .chart, .story .structure, .comparison blockquote").forEach(el => observer.observe(el));
  }
})();
