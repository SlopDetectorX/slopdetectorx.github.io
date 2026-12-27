// One detail popover works on HTML rows and individual SVG marks, including
// trees in the zoom dialog. A whole series takes one stop in the Tab order.
const chartDetails = (() => {
  const box = document.createElement("div");
  box.className = "chart-tip";
  box.hidden = true;
  box.setAttribute("aria-hidden", "true");
  document.body.append(box);
  const escape = s => String(s).replaceAll("&", "&amp;").replaceAll('"', "&quot;").replaceAll("<", "&lt;");
  function detail(title, rows, note = "", index = 0) {
    const description = [title, ...rows.map(pair => pair.join(" ")), note].filter(Boolean).join(". ");
    return 'tabindex="' + (index ? -1 : 0) + '" role="img" aria-label="' + escape(description) +
      '" data-tip="' + escape(JSON.stringify([title, rows, note])) + '"';
  }

  let target;
  let pinned;
  function related(el, on) {
    const group = el.dataset.match;
    if (group) el.closest(".chart, .tree-map, .ev-panel")?.querySelectorAll(`[data-match="${group}"]`).forEach(
      other => other.classList.toggle("matched", on)
    );
    el.classList.toggle("inspecting", on);
  }

  function hide() {
    if (target) related(target, false);
    target = pinned = null;
    box.hidden = true;
  }

  function position(event) {
    if (!target?.isConnected) return hide();
    const mark = target.querySelector(".label-hit") || target;
    const r = mark.getBoundingClientRect();
    if (r.bottom < 0 || r.top > innerHeight) return hide();
    const pointer = event && event.pointerType !== "touch";
    const x = pointer ? event.clientX : (r.left + r.right) / 2;
    const y = pointer ? event.clientY : r.top;
    const pad = 10;
    const {width, height} = box.getBoundingClientRect();
    const right = document.documentElement.clientWidth - width - pad;
    let top = y - height - 16;
    if (top < pad) top = (pointer ? y : r.bottom) + 16;
    box.style.left = Math.max(pad, Math.min(right, x - width / 2)) + "px";
    box.style.top = Math.max(pad, Math.min(innerHeight - height - pad, top)) + "px";
  }

  function show(mark, event) {
    if (target !== mark) {
      hide();
      target = mark;
      const [title, rows, note] = JSON.parse(mark.dataset.tip);
      (mark.closest("dialog") || document.body).append(box);
      box.innerHTML = `<b>${escape(title)}</b>` +
        rows.map(([name, value]) => `<div><span>${escape(name)}</span><strong>${escape(value)}</strong></div>`).join("") +
        (note ? `<small>${escape(note)}</small>` : "");
      box.hidden = false;
      related(mark, true);
    }
    position(event);
  }

  const getMark = el => el?.closest?.("[data-tip]");
  // A stationary mouse can produce pointerover after a scroll or a tap
  // elsewhere on a hybrid device. Only actual motion should replace a pin.
  document.addEventListener("pointerover", event => {
    const mark = getMark(event.target);
    if (mark && !pinned && event.pointerType !== "touch") show(mark, event);
  });
  document.addEventListener("pointermove", event => {
    const mark = getMark(event.target);
    if (mark && mark !== pinned && event.pointerType !== "touch") show(mark, event);
  });
  document.addEventListener("pointerout", event => {
    if (target && !pinned && event.pointerType !== "touch" && getMark(event.target) === target && getMark(event.relatedTarget) !== target) hide();
  });
  document.addEventListener("click", event => {
    const mark = getMark(event.target);
    if (!mark || mark === pinned) return hide();
    show(mark);
    pinned = mark;
  });
  document.addEventListener("focusin", event => {
    const mark = getMark(event.target);
    if (mark && mark.matches(":focus-visible")) show(mark);
    else if (!mark && target) hide();
  });
  document.addEventListener("focusout", event => {
    if (target && getMark(event.target) === target && !pinned) hide();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && target) {
      event.preventDefault();
      return hide();
    }
    const mark = getMark(event.target);
    if (!mark) return;
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      if (pinned === mark) return hide();
      show(mark);
      pinned = mark;
      return;
    }
    const dir = {ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1}[event.key];
    const series = mark.closest("[data-series]");
    if (!dir || !series) return;
    event.preventDefault();
    const all = [...series.querySelectorAll("[data-tip]")];
    const next = all[(all.indexOf(mark) + dir + all.length) % all.length];
    mark.setAttribute("tabindex", "-1");
    next.setAttribute("tabindex", "0");
    next.focus({preventScroll:true});
    const label = next.querySelector(".label-hit") || next;
    const r = label.getBoundingClientRect();
    const pane = label.closest(".pan")?.getBoundingClientRect();
    if (pane || r.top < 0 || r.bottom > innerHeight) {
      label.scrollIntoView({block:"nearest", inline:"nearest", behavior:"instant"});
    }
    show(next);
  });
  window.addEventListener("resize", hide);
  window.addEventListener("scroll", () => {
    if (!target) return;
    if (pinned || target.matches(":focus-visible")) position();
    else hide();
  }, true);
  return {detail, hide};
})();
