// Render the plots from the paper export. All controls work on a local file URL.
(() => {
  const levels = ["Lexical", "Sentence", "Paragraph"];
  const id = name => document.getElementById(name);
  const percent = n => (n * 100).toFixed(4) + "%";
  const bar = n => `<span class="track"><i style="width:${percent(n)}"></i></span>`;
  const delay = i => `--delay:${i * 32}ms`;

  function choose(buttons, initial, change) {
    function select(index) {
      buttons.forEach((button, i) => button.setAttribute("aria-pressed", i === index));
      change(index);
    }
    buttons.forEach((button, i) => button.addEventListener("click", () => select(i)));
    select(initial);
  }

  function panel(element, title, labels, render, initial = 0) {
    element.innerHTML = `<div class="toolbar"><h3>${title}</h3>
      <div class="switch" role="group" aria-label="${title}">
        ${labels.map(label => `<button>${label}</button>`).join("")}</div></div>
      <div class="display" aria-live="polite"></div>`;
    const display = element.querySelector(".display");
    choose(element.querySelectorAll("button"), initial, i => render(display, i));
  }

  // Mean distances in the printed units. The two bars always use the same scale.
  const scales = [[2.42, 4.88, "×10⁻⁴"], [.57, 1.10, "×10⁻³"],
                  [.37, 1.07, "×10⁻²"], [1.12, 5.30, "×10⁻¹"]];
  const trees = [...levels, "Overall"];
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  // The vector overviews preserve simultaneous comparisons and the original labels.
  const viewer = document.createElement("dialog");
  viewer.setAttribute("aria-labelledby", "viewer-title");
  viewer.innerHTML = `<div class="tools"><b id="viewer-title"></b>
    <button aria-label="Zoom out">−</button><button aria-label="Zoom in">+</button>
    <button aria-label="Close" autofocus>×</button></div>
    <div class="pan" tabindex="0" aria-label="Scrollable graphic"><img alt=""></div>`;
  document.body.append(viewer);
  const [minus, plus, close] = viewer.querySelectorAll("button");
  const enlarged = viewer.querySelector("img");
  const pan = viewer.querySelector(".pan");
  let zoom, fit;
  function resize(scale) {
    const cx = (pan.scrollLeft + pan.clientWidth / 2) / pan.scrollWidth;
    const cy = (pan.scrollTop + pan.clientHeight / 2) / pan.scrollHeight;
    zoom = Math.min(6, Math.max(fit, scale));
    enlarged.style.width = percent(zoom);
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
  function openGraphic(src, title, alt, width = 0) {
    if (!viewer.showModal) {
      window.location.href = src;
      return;
    }
    id("viewer-title").textContent = title;
    enlarged.alt = alt;
    enlarged.style.visibility = "hidden";
    viewer.classList.toggle("small", src.includes("/method/"));
    viewer.showModal();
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
  for (const link of document.querySelectorAll(".overview, .process a")) {
    link.onclick = e => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      const step = link.closest("li");
      const title = step ? step.querySelector("h3").textContent : link.textContent;
      openGraphic(link.href, title, step ? link.querySelector("img").alt : link.dataset.description);
    };
  }

  let treeObserver;
  let currentTree;
  function showStaticTree() {
    treeObserver?.disconnect();
    id("families").querySelector("img").src = currentTree;
  }
  window.addEventListener("beforeprint", showStaticTree);
  reducedMotion.addEventListener("change", event => {
    if (event.matches) showStaticTree();
  });
  panel(id("families"), "Model family trees", trees, (display, i) => {
    const source = `assets/trees/${trees[i].toLowerCase()}.svg`;
    display.innerHTML = `<div class="tree">
      <button class="enlarge" aria-label="Enlarge ${trees[i]} tree">
        <img alt="${trees[i]} neighbor-joining tree of 62 models and Human, colored by family">
        <span>Enlarge ↗</span>
      </button>
      <div class="distances">
        <h3>Mean tree distance</h3>
        <div class="legend"><span class="within">Within family</span><span class="higher">Outside family</span></div>
        <div class="mean-list">${scales.map(([within,outside,units],j) => {
          const limit = [6, 1.2, 1.2, 6][j];
          return `<div class="mean-row ${i === j ? 'current' : ''}">
            <h4>${trees[j]} <small>${units}</small></h4>
            <div class="within">${bar(within/limit)}<b>${within.toFixed(2)}</b></div>
            <div class="higher">${bar(outside/limit)}<b>${outside.toFixed(2)}</b></div>
          </div>`;
        }).join("")}</div>
      </div></div>
      <p class="note">The tree includes 62 models and Human. Color identifies the model family. Each mean gives equal weight to 51 models in 14 families. Overall averages pairwise distance percentile ranks across the three levels.</p>`;
    const image = display.querySelector("img");
    currentTree = source;
    treeObserver?.disconnect();
    if (!reducedMotion.matches && "IntersectionObserver" in window) {
      treeObserver = new IntersectionObserver(entries => {
        if (entries[0].isIntersecting) {
          image.src = source + "#trace";
          treeObserver.disconnect();
        }
      }, {rootMargin: "0px 0px 48px 0px"});
      treeObserver.observe(image);
    } else {
      image.src = source;
    }
    display.querySelector("button").onclick = () => openGraphic(source, trees[i] + " tree", image.alt, 1150);
  });

  // Retain the original outlines, even when two displayed scores round to a tie.
  const gpt = ["GPT-6 Astra","GPT-5.6 Sol","GPT-5.5","GPT-5.4","GPT-5.3 Codex","GPT-5.2"];
  const claude = ["Claude Opus 5.5","Claude Opus 5","Claude Opus 4.8","Claude Opus 4.7","Claude Opus 4.6","Claude Opus 4.5"];
  const others = ["Kimi K3","GLM 5.3","MiniMax M3","MiniMax M2.5","DeepSeek V4 Pro","Gemini 3.8 Flash","Qwen 3.8 Flash"];
  const similarity = id("similarity");
  similarity.innerHTML = `<div class="toolbar"><h3>Overall similarity in Creative Writing</h3>
    <label>Compare with <select>${gpt.concat(claude).map(name => `<option>${name}</option>`).join("")}</select></label>
    </div><div class="legend"><span class="within">Same family</span><span class="other">Other families</span>
    <span class="higher">Closer than any family member shown</span></div>
    <div class="scores" aria-live="polite"></div>
    <p class="note">Overall similarity equals 1 minus Overall distance. Red marks use the unrounded scores. This view compares 18 models with the reference. The rankings above include all 72 other models.</p>`;
  const reference = similarity.querySelector("select");
  function compare() {
    const i = reference.selectedIndex;
    const names = i < 6 ? gpt.concat(others, claude) : claude.concat(others, gpt);
    const {scores, outlined} = plots.similarities;
    const rows = scores[i].map((score, index) => {
      const better = outlined.some(([r, c]) => r === i && c === index);
      return {name: names[index], score, type: better ? "higher" : index < 6 ? "within" : "other"};
    }).filter(row => row.score !== null).sort((a,b) => b.score - a.score);
    similarity.querySelector(".scores").innerHTML = rows.map(({name,score,type}, k) =>
      `<div class="${type}" style="${delay(k)}"><span>${name}</span>${bar(score)}<b>${score.toFixed(2)}</b></div>`
    ).join("");
  }
  reference.selectedIndex = 7;
  reference.onchange = compare;
  compare();

  const tasks = [["Creative Writing", "EQ-Bench"], ["Longform Writing", "EQ-Bench"],
    ["PersonalityBench", "Artificial Analysis"], ["MMMU-Pro", "Artificial Analysis"], ["Vision", "LMArena"]];
  const benchmarks = id("benchmarks");
  benchmarks.innerHTML = `<h3>Slop rank and benchmark rank</h3>
    <div class="scatter"><div role="group" aria-label="Benchmark">
      ${tasks.map(([name, source], i) => `<button>${name}<small>${source}</small>
        <b class="${plots.benchmarks[i].rho > 0 ? 'higher' : 'lower'}">ρ = ${plots.benchmarks[i].rho.toFixed(3).replace("-", "−")}</b></button>`).join("")}
    </div><div class="points" aria-live="polite"></div></div>
    <p class="note">Each benchmark includes the models with available scores from a pool of 20. Higher Slop ranks indicate greater distance from humans. Higher benchmark ranks indicate weaker performance. ρ is Spearman’s rank correlation.</p>`;
  choose(benchmarks.querySelectorAll("button"), 0, i => {
    const {ranks, rho} = plots.benchmarks[i];
    const n = ranks.length;
    const x = v => 58 + 340 * (v - 1) / (n - 1);
    const y = v => 232 - 210 * (v - 1) / (n - 1);
    // Both axes are permutations of 1…n, so the fitted line has slope rho.
    const center = (n + 1) / 2;
    const fit = v => y(center + (v - center) * rho);
    const ticks = n === 16 ? [1,5,10,n] : [1,5,n];
    benchmarks.querySelector(".points").innerHTML = `<svg viewBox="0 0 422 290" role="img"
      aria-label="${tasks[i][0]}, ${n} models, rank correlation ${rho}" class="${rho > 0 ? 'higher' : 'lower'}">
      ${ticks.map(tick => `<path d="M58 ${y(tick)} H398 M${x(tick)} 22 V232" stroke="#e5e6e1"/>
        <text x="${x(tick)}" y="253">${tick}</text><text x="39" y="${y(tick)+5}">${tick}</text>`).join("")}
      <text x="228" y="280">Slop rank</text><text transform="translate(14 127) rotate(-90)">Benchmark rank</text>
      <path class="draw" pathLength="1" style="--delay:.23s" d="M58 ${fit(1)} L398 ${fit(n)}" stroke="var(--accent)" stroke-width="2.4"/>
      ${ranks.map((r,j) => `<circle class="appear" style="${delay(j)}" cx="${x(j+1)}" cy="${y(r)}" r="5.6">
        <title>Slop rank ${j+1}, benchmark rank ${r}</title></circle>`).join("")}
    </svg>`;
  });


  const tickGrid = ticks => ticks.map(([position, value]) =>
    `<span class="gridline" style="left:${percent(position)}"><span>${value}</span></span>`
  ).join("");

  // Compare all three levels with aligned rows, or give one level the full width.
  // Keep each panel's own printed axes. Only the domain means have numeric labels.
  function comparison(element, name, labels, before, after, pairs, ticks, means, initial = 0) {
    const multiple = [...levels, "All levels"];
    const defaultLevel = window.matchMedia("(min-width: 961px)").matches ? 3 : initial;
    panel(element, name, multiple, (display, selected) => {
      const indices = selected === 3 ? [0, 1, 2] : [selected];
      display.innerHTML = `<div class="legend">
        <span class="open-dot">${before}</span><span class="filled-dot">${after}</span>
        ${means ? "" : '<span class="higher">Increase</span><span class="lower">Decrease</span>'}
        </div><div class="panels ${selected === 3 ? 'combined' : ''} ${means ? 'domain-panels' : ''}">
        ${indices.map(j => `<div class="pair-column">
          <div class="axis-title">${selected === 3 ? levels[j] + " · " : ""}AMW (×10⁻${means && j === 2 ? '²' : '³'})</div>
          <div class="pair-plot ${means ? 'by-domain' : ''}">
            <div class="scale">${tickGrid(ticks[j])}</div>
            ${pairs[j].map(([a,b],i) => `<div class="pair-row">
              <span>${labels[i]}</span>
              <div role="img" aria-label="${levels[j]}, ${labels[i].replace(/<[^>]+>/g, "")}, ${after} ${b > a ? 'above' : 'below'} ${before}"
                class="measure ${b > a ? 'higher' : 'lower'}" style="--a:${percent(a)};--b:${percent(b)};${delay(i)}">
                <span class="segment"></span><i></i><i class="endpoint"></i>
              </div>${means ? `<b>${means[j][i].toFixed(3)}</b>` : ""}
            </div>`).join("")}
          </div>
        </div>`).join("")}
      </div>`;
    }, defaultLevel);
  }

  const domains = id("domains");
  const domainNames = ["Student Essay","Peer Review","Legal","Medical","Personal Life","Career","Creative Writing","Finance","Technology","General"];
  const ratios = [9.8, 13.9, 9.5];
  const log = v => Math.log(v) / Math.log(30);
  domains.innerHTML = `<h3>Cross-domain distance relative to humans</h3>
    <div class="legend swarm-key">
      <span class="human-line">Human (1×)</span><span class="model-dot">Single model</span><span class="model-mean">Model mean</span>
    </div><div class="swarm">
      <div class="scale">${tickGrid([1,3,10,30].map(v => [log(v),v+"×"]))}</div>
      ${plots.domains.swarm.map((row,i) => `<div class="swarm-row ${levels[i].toLowerCase()}">
        <span>${levels[i]}<b>${ratios[i]}×</b></span>
        <div role="img" aria-label="68 models above the human baseline, mean ${ratios[i]} times">
          ${row.map(([x,y],j) => `<i class="appear" style="left:${percent(x)};top:${percent(.5+y)};--delay:${j*6}ms"></i>`).join("")}
          <i class="diamond appear" style="left:${percent(log(ratios[i]))};--delay:.48s"></i>
        </div></div>`).join("")}
    </div>
    <p class="note">Each dot shows one model’s mean AMW across the 45 domain pairs divided by the human mean. Diamonds mark the averages across models. The scale is logarithmic.</p>
    <details open><summary>Compare each domain with the other nine</summary><div class="per-domain"></div></details>`;
  const domainTicks = [
    [[0,0],[1/3,0.5],[2/3,1],[1,1.5]], [[0,0],[.4,2],[.8,4]], [[0,0],[.5,1],[1,2]]
  ];
  comparison(domains.querySelector(".per-domain"), "Mean distance by domain", domainNames,
    "Human", "Model mean", plots.domains.pairs, domainTicks, plots.domains.means);

  const groups = [
    {
      name: "Thinking in Creative Writing", before: "Non-thinking", after: "Thinking",
      models: ["Qwen 3.5 2B","Qwen 3.5 4B","Qwen 3.5 9B","Qwen 3.5 27B","Gemma 4 12B","Gemma 4 26B A4B","Gemma 4 31B"],
      initial: 1
    },
    {
      name: "Agent harnesses across ten domains", before: "Direct API", after: "Harness",
      models: ["Claude Sonnet 5.5 <small>Claude Code</small>","GPT-6.1 Sol <small>Codex CLI</small>","GLM-5.3 <small>ZCode</small>"],
      initial: 0
    },
    {
      name: "Post-training across ten domains", before: "Base", after: "Post-training",
      models: ["OLMo 3 7B Instruct","OLMo 3 7B Think","OLMo 3 32B Think","Qwen 2.5 7B Instruct",
        "Qwen 2.5 Coder 7B Instruct","Qwen 2.5 VL 7B Instruct","Qwen 2.5 32B Instruct",
        "Qwen 2.5 Coder 32B Instruct","Qwen 2.5 VL 32B Instruct"],
      initial: 2
    }
  ];
  document.querySelectorAll(".pairs .chart").forEach((chart, i) => {
    const {name, before, after, models, initial} = groups[i];
    const pairs = levels.map((_, j) => plots.evolution.pairs[i].map(row => row[j]));
    comparison(chart, name, models, before, after, pairs, plots.evolution.ticks[i], null, initial);
  });

  // Appendix tables 24 and 21. Rows within each level are GPT then Claude.
  // Counts give [before, after, newly selected, no longer selected].
  const counts = [
    [[3326,4996,2576,906],[3326,5238,2895,983],[3326,8504,6958,1780],
     [3497,3582,748,663],[3497,3528,1343,1312],[3497,3820,1859,1536]],
    [[183,186,160,157],[183,264,227,146],[183,255,244,172],
     [66,58,37,45],[66,39,28,55],[66,16,8,58]],
    [[32,15,8,25],[32,3,3,32],[32,2,2,32],[67,57,23,33],[67,15,15,67],[67,0,0,67]]
  ];
  // Original and three style instructions for each model, in [AMW, MMD] pairs.
  const distances = [
    [5.157,.4472,13.527,.5461,21.251,.5601],[5.321,.4545,11.655,.4963,12.787,.4864],
    [6.682,.5276,15.226,.5856,6.799,.3291],[6.347,.5122,10.021,.4553,4.730,.2769],
    [4.583,.4202,5.792,.3099,32.682,.6101],[4.608,.4205,5.206,.2819,14.846,.3188],
    [3.866,.3704,3.578,.1972,2.431,.0804],[3.960,.3765,3.241,.1779,1.856,.0538]
  ];
  const format = n => n.toLocaleString("en-US");
  const models = ["GPT-5.6 Sol", "Claude Opus 5"];
  const methods = ["ODP", "Humanizer", "StopSlop"];
  panel(id("counts"), "Changes in Slop patterns", levels, (display, i) => {
    const rows = counts[i];
    const max = Math.max(...rows.flatMap(row => row.slice(2)));
    display.innerHTML = `<div class="legend">
      <span class="lower">No longer selected</span><span class="higher">Newly selected</span></div>
      ${models.map((model, m) => `<div class="count-group">
        <h4>${model}</h4><span>Before → After</span>
        ${methods.map((method,k) => {
          const [before,after,added,removed] = rows[3*m + k];
          return `<div class="count-row" style="${delay(3*m+k)}">
            <span>${method}</span>
            <span class="lower">−${format(removed)}</span>
            <div class="diverge">
              <i class="delta lower" style="width:${percent(removed / (2*max))}"></i>
              <i class="delta higher" style="width:${percent(added / (2*max))}"></i>
            </div>
            <span class="higher">+${format(added)}</span>
            <span>${format(before)} → ${format(after)}</span>
          </div>`;
        }).join("")}
      </div>`).join("")}
      <p class="note">ODP is the OpenAI Deslopping Prompt. The other two sets of instructions adapt Humanizer and StopSlop.</p>`;
  });

  // Keep the axes fixed as the reader changes instructions for a given level.
  const axes = [
    [[3, 4, 5, 6, 7], [.35, .40, .45, .50, .55]],
    [[0, 5, 10, 15], [.15, .30, .45, .60]],
    [[0, 10, 20, 30], [0, .15, .30, .45, .60]]
  ];
  let instruction = 2;
  panel(id("distances"), "Distance to human writing", levels, (display, i) => {
    const [xs, ys] = axes[i];
    const x = v => 68 + 289 * (v - xs[0]) / (xs.at(-1) - xs[0]);
    const y = v => 244 - 202 * (v - ys[0]) / (ys.at(-1) - ys[0]);
    display.innerHTML = `<div class="phase">
      <div class="points"></div>
      <div><div class="switch" role="group" aria-label="Style instructions">
        ${methods.map(name => `<button>${name}</button>`).join("")}
      </div><div class="values"></div></div></div>
      <p class="note">The open marker shows the original model. The filled marker shows the same model with style instructions. Moving left means lower AMW. Moving down means lower MMD.</p>`;
    choose(display.querySelectorAll("button"), instruction, k => {
      instruction = k;
      const coordinates = models.map((_, m) => [0, k + 1].map(r =>
        distances[4*m+r].slice(2*i, 2*i+2)));
      display.querySelector(".points").innerHTML = `<svg viewBox="0 0 410 302" role="img"
        aria-label="${levels[i]} AMW and MMD before and after ${methods[k]}">
        ${xs.map(v => `<path d="M${x(v)} 13 V251" stroke="#e1e4df"/>
          <text x="${x(v)}" y="270">${v}</text>`).join("")}
        ${ys.map(v => `<path d="M64 ${y(v)} H396" stroke="#e1e4df"/>
          <text x="40" y="${y(v)+5}">${v.toFixed(2)}</text>`).join("")}
        <text x="230" y="297">AMW ×10⁻³</text><text transform="translate(12 134) rotate(-90)">MMD</text>
        ${coordinates.map(([[a,b],[c,d]],m) => `<g class="${m ? 'within' : 'higher'}" stroke="var(--accent)" stroke-width="2.4">
          <path class="draw" pathLength="1" d="M${x(a)} ${y(b)} L${x(c)} ${y(d)}"/>
          <rect width="12" height="12" x="-6" y="-6" fill="white" transform="translate(${x(a)} ${y(b)}) rotate(${m*45})"/>
          <rect class="finish" width="9" height="9" x="-4.5" y="-4.5" fill="var(--accent)" transform="translate(${x(c)} ${y(d)}) rotate(${m*45})"/>
        </g>`).join("")}
      </svg>`;
      display.querySelector(".values").innerHTML = models.map((name,m) => `<table>
        <caption class="${m ? 'within' : 'higher'}">${name}</caption>
        <thead><tr><th>Instructions</th><th>AMW ×10⁻³</th><th>MMD</th></tr></thead>
        <tbody>${coordinates[m].map(([amw,mmd],r) => `<tr>
          <th scope="row">${r ? methods[k] : "Original"}</th>
          <td>${amw.toFixed(3)}</td><td>${mmd.toFixed(4)}</td></tr>`).join("")}</tbody>
      </table>`).join("");
    });
  });
})();
