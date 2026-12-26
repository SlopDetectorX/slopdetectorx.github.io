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
    graphic.style.width = percent(zoom);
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
  });
  function openGraphic(src, title, alt, width = 0, tree = null) {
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
    if (tree !== null) graphic.insertAdjacentHTML("beforeend",drawTree(tree, true));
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

  const {detail, hide} = chartDetails;
  const treeLabels = plots.trees.names;
  let modelId = 0;
  let treeIndex = 0;
  const family = id("families");

  // Keep the paper's exact label outlines and positions. The transparent SVG
  // targets include both the text and the leaf, even in the enlarged viewer.
  function drawTree(i, magnified = false) {
    const {width, height, leaves, branches} = plots.trees.panels[i];
    const [cx, cy] = branches[0].slice(1).split(" ").map(Number);
    const strokes = magnified ? "" : branches.map(d => {
      const [x,y] = d.slice(1).split(/[ HV]/).map(Number);
      const ms = Math.round(10 * Math.hypot(cx-x,cy-y));
      return `<path pathLength="1" style="--delay:${ms}ms" d="${d}"/>`;
    }).join("");
    const leftFirst = [...leaves].sort((a,b) => (a[5] > 150) - (b[5] > 150) || b[6]-a[6]);
    const marks = leftFirst.map(([index, x, y, u, v, end, baseline], k) => {
      const label = index ? treeLabels[index] : "Human";
      const start = end < 150 ? 0 : end;
      const size = end < 150 ? end : width - end;
      const tip = detail(label, reading(i,index), index ? trees[i] + " · " + (i === 3 ? "Mean normalized ranks" : "Distance to Human") : "Human reference", k);
      return `<g class="leaf ${index && index === modelId ? "picked" : ""}" data-id="${index}" ${tip}>
        <path class="leader" d="M${x} ${y} L${u} ${v} ${end} ${baseline}"/>
        <circle class="halo" cx="${x}" cy="${y}" r="3.6"/>
        <rect class="label-hit" x="${start}" y="${baseline-4.24}" width="${size}" height="8.48" rx="1.6"/>
      </g>`;
    }).join("");
    return `<svg class="tree-layer" viewBox="0 0 ${width} ${height}" role="group" data-series
       aria-label="${trees[i]} tree. Use the arrow keys to move between models.">
       <g transform="translate(0 ${height}) scale(1 -1)"><g class="branches">${strokes}</g>${marks}</g></svg>`;
  }

  function reading(i, index) {
    if (!index) return [];
    const [a,b] = appendix.estimates[i][index-1];
    const suffix = [" ×10⁻⁴"," ×10⁻³"," ×10⁻²",""][i];
    return [[i===3 ? "AMW rank" : "AMW", "≈ " + a.toFixed(3) + suffix],
            [i===3 ? "MMD rank" : "MMD", "≈ " + b.toFixed(3)]];
  }
  function chooseModel(value) {
    modelId = Number(value);
    const picker = family.querySelector(".model-readout");
    family.querySelector("select").value = modelId;
    family.querySelectorAll(".leaf").forEach(leaf => {
      leaf.classList.toggle("picked", modelId !== 0 && Number(leaf.dataset.id) === modelId);
    });
    picker.innerHTML = modelId ? reading(treeIndex,modelId).map(([label,val]) =>
      `<span>${label}<b>${val}</b></span>`).join("") :
      "<span>Hover or tap a model in the tree to see its values.</span>";
  }
  let treeObserver;
  function traceTree() {
    const map = family.querySelector(".tree-map");
    map.classList.remove("tracing");
    void map.offsetWidth;
    map.classList.add("tracing");
  }
  panel(family, "Model family trees", trees, (display, i) => {
    hide();
    treeIndex = i;
    const source = `assets/trees/${trees[i].toLowerCase()}.svg`;
    display.innerHTML = `<div class="tree">
      <div>
        <div class="tree-map"><img src="${source}#live" alt="${trees[i]} neighbor-joining tree of 62 models and Human, colored by family">
          ${drawTree(i)}</div>
        <div class="tree-actions"><button class="replay redraw">Replay tree</button>
          <button class="enlarge" aria-label="Enlarge ${trees[i]} tree">Enlarge ↗</button></div>
      </div>
      <div class="distances">
        <div class="model-picker">
          <label for="model-id">${i===3 ? "Mean normalized rank" : "Distance"} to Human</label>
          <select id="model-id"><option value="0">Find a model…</option>
            ${Object.entries(treeLabels).sort((a,b) => a[1].localeCompare(b[1], "en", {numeric:true})).map(([key,label]) =>
              `<option value="${key}">${label}</option>`).join("")}
          </select>
          <div class="model-readout" aria-live="polite"></div>
        </div>
        <h3>Mean tree distance</h3>
        <div class="legend"><span class="within">Within family</span><span class="higher">Outside family</span></div>
        <div class="mean-list" data-series>${scales.map(([within,outside,units],j) => {
          const limit = [6, 1.2, 1.2, 6][j];
          const info = detail(trees[j] + " · Mean tree distance",
            [["Within family", within.toFixed(2) + " " + units], ["Outside family", outside.toFixed(2) + " " + units]],
            "51 models across 14 families", j);
          return `<div class="mean-row ${i === j ? 'current' : ''}" ${info}>
            <h4>${trees[j]} <small>${units}</small></h4>
            <div class="within">${bar(within/limit)}<b>${within.toFixed(2)}</b></div>
            <div class="higher">${bar(outside/limit)}<b>${outside.toFixed(2)}</b></div>
          </div>`;
        }).join("")}</div>
      </div></div>
      <p class="note">The trees include 62 models and Human. Colors indicate model families. Values marked ≈ are read from the model–human plots in Appendix D. Overall averages normalized ranks across the three levels. Family means give equal weight to 51 models in 14 families.</p>`;
    const map = display.querySelector(".tree-map");
    const image = map.querySelector("img");
    const select = display.querySelector("select");
    select.onchange = () => chooseModel(select.value);
    chooseModel(modelId);
    treeObserver?.disconnect();
    function start() {
      if (!map.isConnected) return;
      treeObserver = new IntersectionObserver(entries => {
        if (entries[0].intersectionRatio >= .26 && map.isConnected) {
          traceTree();
          treeObserver.disconnect();
        }
      }, {threshold: .26});
      treeObserver.observe(map);
    }
    image.decode().then(start, () => {});
    display.querySelector(".redraw").onclick = traceTree;
    const enlarge = () => openGraphic(source, trees[i] + " tree", image.alt, 1150, i);
    display.querySelector(".enlarge").onclick = enlarge;
    map.onclick = e => {
      if (!e.target.closest(".leaf")) enlarge();
    };
  });
  document.addEventListener("click", event => {
    const leaf = event.target.closest(".leaf");
    if (leaf) chooseModel(leaf.dataset.id);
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
    <div class="scores" data-series aria-live="polite"></div>
    <p class="note">Overall similarity equals 1 minus Overall distance. Red marks use the unrounded scores. This view compares 18 models with the reference. Hover or tap a model for its rank among all 72 other models.</p>`;
  const reference = similarity.querySelector("select");
  function compare() {
    const i = reference.selectedIndex;
    const names = i < 6 ? gpt.concat(others, claude) : claude.concat(others, gpt);
    const {scores, outlined} = plots.similarities;
    const rows = scores[i].map((score, index) => {
      const better = outlined.some(([r, c]) => r === i && c === index);
      return {name: names[index], score, rank: appendix.ranks[i][index], type: better ? "higher" : index < 6 ? "within" : "other"};
    }).filter(row => row.score !== null).sort((a,b) => a.rank - b.rank);
    similarity.querySelector(".scores").innerHTML = rows.map(({name,score,rank,type}, k) =>
      `<div class="${type}" style="${delay(k)}" ${detail(name, [
          ["Overall similarity", score.toFixed(2)], ["Rank", rank + " of 72"]
        ],"Compared with " + reference.value,k)}><span>${name}</span>${bar(score)}<b>${score.toFixed(2)}</b></div>`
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
    benchmarks.querySelector(".points").innerHTML = `<svg viewBox="0 0 422 290" role="group" data-series
      aria-label="${tasks[i][0]}, ${n} models, rank correlation ${rho}" class="${rho > 0 ? 'higher' : 'lower'}">
      ${ticks.map(tick => `<path d="M58 ${y(tick)} H398 M${x(tick)} 22 V232" stroke="#e5e6e1"/>
        <text x="${x(tick)}" y="253">${tick}</text><text x="39" y="${y(tick)+5}">${tick}</text>`).join("")}
      <text x="228" y="280">Slop rank</text><text transform="translate(14 127) rotate(-90)">Benchmark rank</text>
      <path class="draw" pathLength="1" style="--delay:.23s" d="M58 ${fit(1)} L398 ${fit(n)}" stroke="var(--accent)" stroke-width="2.4"/>
      ${ranks.map((r,j) => `<circle class="appear" style="${delay(j)}" cx="${x(j+1)}" cy="${y(r)}" r="5.6"
        ${detail(tasks[i][0],[["Slop rank",j+1],["Benchmark rank",r]],tasks[i][1] + " · " + n + " models",j)}/>`).join("")}
    </svg>`;
  });


  const tickGrid = ticks => ticks.map(([position, value]) =>
    `<span class="gridline" style="left:${percent(position)}"><span>${value}</span></span>`
  ).join("");

  // Compare all three levels with aligned rows, or give one level the full width.
  // Keep each panel's own printed axes. Only the domain means have numeric labels.
  function comparison(element, name, labels, before, after, pairs, ticks, means, initial = 0) {
    // Read the paired values on their own axes. Only the model means by
    // domain were printed as numbers. All coordinate estimates carry an ≈.
    const value = (j, p) => {
      const [x0, v0] = ticks[j][0], [x1, v1] = ticks[j].at(-1);
      return v0 + (p - x0) * (v1 - v0) / (x1 - x0);
    };
    function comparisonTip(i, j, a, b) {
      const units = means && j === 2 ? "×10⁻²" : "×10⁻³";
      const start = value(j,a), end = value(j,b);
      const rows = [
        [before, "≈ " + start.toFixed(3)],
        [after, means ? means[j][i].toFixed(3) : "≈ " + end.toFixed(3)]
      ];
      if (!means) {
        const delta = (end / start - 1) * 100;
        rows.push(["Change", "≈ " + (delta > 0 ? "+" : "−") + Math.abs(delta).toFixed(Math.abs(delta)<1 ? 2 : 1) + "%"]);
      }
      const label = labels[i].replace(" <small>"," · ").replace("</small>","");
      return detail(label, rows, levels[j] + " · AMW " + units,i);
    }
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
          <div class="pair-plot ${means ? 'by-domain' : ''}" data-series>
            <div class="scale">${tickGrid(ticks[j])}</div>
            ${pairs[j].map(([a,b],i) => `<div class="pair-row" data-match="row-${i}" ${comparisonTip(i,j,a,b)}>
              <span>${labels[i]}</span>
              <div class="measure ${b > a ? 'higher' : 'lower'}" style="--a:${percent(a)};--b:${percent(b)};${delay(i)}">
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
        <div role="group" data-series aria-label="68 models above the human baseline, mean ${ratios[i]} times">
          ${row.map(([x,y],j) => `<i class="appear"
            ${detail(levels[i] + " · Single model", [["Relative to Human","≈ " + (30**x).toFixed(2) + "×"]], "Mean AMW over 45 domain pairs", j)}
            style="left:${percent(x)};top:${percent(.5+y)};--delay:${j*6}ms"></i>`).join("")}
          <i class="diamond appear" ${detail(levels[i] + " · Model mean", [["Relative to Human",ratios[i] + "×"]], "Average across 68 models", 1)} style="left:${percent(log(ratios[i]))};--delay:.48s"></i>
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
      ${models.map((model, m) => `<div class="count-group" data-series>
        <h4><span ${detail(model,methods.map((method,k) => [
          method, rows[3*m+k].slice(0,2).map(format).join(" → ")
        ]),levels[i] + " patterns · Before → After")}>${model}</span></h4><span>Before → After</span>
        ${methods.map((method,k) => {
          const [before,after,added,removed] = rows[3*m + k];
          return `<div class="count-row" style="${delay(3*m+k)}"
            ${detail(model + " · " + method,[
              ["Before",format(before)],["After",format(after)],["No longer selected",format(removed)],
              ["Newly selected",format(added)]
            ],levels[i] + " patterns", k+1)}>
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
      </div><div class="values" data-series></div></div></div>
      <p class="note">The open marker shows the original model. The filled marker shows the same model with style instructions. Moving left means lower AMW. Moving down means lower MMD.</p>`;
    choose(display.querySelectorAll("button"), instruction, k => {
      instruction = k;
      const coordinates = models.map((_, m) => [0, k + 1].map(r =>
        distances[4*m+r].slice(2*i, 2*i+2)));
      const resultTip = m => detail(models[m] + " · " + methods[k],
        [["AMW ×10⁻³", coordinates[m].map(p => p[0].toFixed(3)).join(" → ")],
         ["MMD", coordinates[m].map(p => p[1].toFixed(4)).join(" → ")]],
        levels[i] + " · Original → " + methods[k],m);
      display.querySelector(".points").innerHTML = `<svg viewBox="0 0 410 302" role="group" data-series
        aria-label="${levels[i]} AMW and MMD before and after ${methods[k]}">
        ${xs.map(v => `<path d="M${x(v)} 13 V251" stroke="#e1e4df"/>
          <text x="${x(v)}" y="270">${v}</text>`).join("")}
        ${ys.map(v => `<path d="M64 ${y(v)} H396" stroke="#e1e4df"/>
          <text x="40" y="${y(v)+5}">${v.toFixed(2)}</text>`).join("")}
        <text x="230" y="297">AMW ×10⁻³</text><text transform="translate(12 134) rotate(-90)">MMD</text>
        ${coordinates.map(([[a,b],[c,d]],m) => `<g class="${m ? 'within' : 'higher'}" stroke="var(--accent)" stroke-width="2.4"
              data-match="phase-${m}" ${resultTip(m)}>
          <path stroke="transparent" stroke-width="16" stroke-linecap="round" d="M${x(a)} ${y(b)} L${x(c)} ${y(d)}"/>
          <path class="draw" pathLength="1" d="M${x(a)} ${y(b)} L${x(c)} ${y(d)}"/>
          <rect width="12" height="12" x="-6" y="-6" fill="white" transform="translate(${x(a)} ${y(b)}) rotate(${m*45})"/>
          <rect class="finish" width="9" height="9" x="-4.5" y="-4.5" fill="var(--accent)" transform="translate(${x(c)} ${y(d)}) rotate(${m*45})"/>
        </g>`).join("")}
      </svg>`;
      display.querySelector(".values").innerHTML = models.map((name,m) => `<table data-match="phase-${m}">
        <caption class="${m ? 'within' : 'higher'}"><span ${resultTip(m)} data-match="phase-${m}">${name}</span></caption>
        <thead><tr><th>Instructions</th><th>AMW ×10⁻³</th><th>MMD</th></tr></thead>
        <tbody>${coordinates[m].map(([amw,mmd],r) => `<tr>
          <th scope="row">${r ? methods[k] : "Original"}</th>
          <td>${amw.toFixed(3)}</td><td>${mmd.toFixed(4)}</td></tr>`).join("")}</tbody>
      </table>`).join("");
    });
  });
})();
