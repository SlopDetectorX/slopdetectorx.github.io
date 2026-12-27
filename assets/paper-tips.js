// Transparent hit areas in the original SVG viewBoxes. The same overlay
// scales with the image on the page and in the zoom dialog.
(() => {
  const {detail} = chartDetails;
  const levels = ["Lexical", "Sentence", "Paragraph", "Overall"];
  const approx = n => "≈ " + n.toFixed(3);
  const rect = (x, y, w, h, tip) =>
    `<rect x="${x}" y="${y}" width="${w}" height="${h}" ${tip}/>`;
  const dot = (x, y, r, tip) => `<circle cx="${x}" cy="${y}" r="${r}" ${tip}/>`;
  const series = marks => `<g data-series>${marks.join("")}</g>`;

  function families() {
    // Each tree has a bottom-left origin and a local, upward y axis.
    const origins = [[7.32686,324.11],[508.38337,324.11],[4.0403,660.23],[488.35389,660.24]];
    return plots.trees.panels.map(({width, leaves}, i) => {
      const [left, bottom] = origins[i];
      const ordered = [...leaves].sort((a,b) => (a[5] > 150) - (b[5] > 150) || b[6] - a[6]);
      const marks = ordered.map(([id,x,y,u,v,end,baseline], k) => {
        const rows = [];
        let note = "Human reference";
        if (id) {
          const [a,b] = appendix.estimates[i][id-1];
          const unit = [" ×10⁻⁴"," ×10⁻³"," ×10⁻²",""][i];
          rows.push([i === 3 ? "AMW rank" : "AMW", approx(a) + unit],
                    [i === 3 ? "MMD rank" : "MMD", approx(b)]);
          note = levels[i] + " · " + (i === 3 ? "Mean normalized ranks" : "Distance to Human");
        }
        const tip = detail(id ? plots.trees.names[id] : "Human", rows, note, k);
        const label = rect(end < 150 ? 0 : end, baseline-4.24, end < 150 ? end : width-end, 8.48, 'class="label-hit"');
        return `<g data-id="${id}" ${tip}>${label}${dot(x,y,2.7,"")}
          <path d="M${x} ${y} L${u} ${v} ${end} ${baseline}"/></g>`;
      });
      return `<g transform="translate(${left} ${bottom}) scale(1 -1)">${series(marks)}</g>`;
    }).join("");
  }

  function similarity() {
    const {gpt, claude, others} = paperData;
    return plots.similarities.scores.map((row, i) => {
      const ref = gpt.concat(claude)[i];
      const names = i < 6 ? gpt.concat(others,claude) : claude.concat(others,gpt);
      let k = 0;
      return series(row.map((score,j) => {
        if (score === null) return "";
        const x = j < 6 ? 62 + 20.4*j : 200.8 + 20.4*(j-6);
        const y = (i < 6 ? 29 : 151) + 11.7*(i%6);
        return rect(x, y, 20.4, 11.7, detail(names[j], [
          ["Overall similarity", score.toFixed(2)], ["Rank", appendix.ranks[i][j] + " of 72"]
        ], "Compared with " + ref, k++));
      }));
    }).join("");
  }

  function benchmarks() {
    // Endpoints are the centers of the first and last ranks in each panel.
    const axes = [
      [43.716,159.468,38.666,114.443],
      [187.860,303.612,38.666,114.443],
      [332.215,447.545,38.804,114.305],
      [477.640,590.408,39.643,113.466],
      [621.079,735.257,39.181,113.927]
    ];
    return plots.benchmarks.map(({ranks}, i) => {
      const [name, source] = paperData.tasks[i];
      const [left, right, top, bottom] = axes[i];
      const n = ranks.length;
      return series(ranks.map((r,k) => dot(
        left + (right-left)*k/(n-1), bottom - (bottom-top)*(r-1)/(n-1), 4.3,
        detail(name, [["Slop rank", k+1], ["Benchmark rank", r]], source + " · " + n + " models", k)
      )));
    }).join("");
  }

  function domains() {
    const {domainNames: names, ratios} = paperData;
    const pairs = plots.domains.pairs.map((row,i) => series(row.map(([a],j) =>
      rect(60.7 + 89.856*i, 24.15 + 11.9286*j, j < 8 ? 80 : 50, 11, detail(names[j], [
        ["Human", approx(a * [1.5,5,2][i])], ["Model mean", plots.domains.means[i][j].toFixed(3)]
      ], levels[i] + " · AMW " + (i === 2 ? "×10⁻²" : "×10⁻³"), j))
    )));
    const swarm = plots.domains.swarm.map((row,i) => {
      const center = 55.74 + i*34.08;
      const xPos = x => 342.108 + 115.128*x;
      const marks = row.map(([x,y],j) => dot(xPos(x), center + 34.08*y, 1.4,
        detail(levels[i] + " · Single model", [["Relative to Human","≈ " + (30**x).toFixed(2) + "×"]],
          "Mean AMW over 45 domain pairs", j)
      ));
      const ratio = ratios[i];
      marks.push(dot(xPos(Math.log(ratio)/Math.log(30)), center, 2.5,
        detail(levels[i] + " · Model mean", [["Relative to Human", ratio + "×"]], "Average across 68 models", 1)
      ));
      return series(marks);
    });
    return pairs.concat(swarm).join("");
  }

  // Both the responsive layout and the original paper panel in the viewer
  // use the same endpoints. Interpolate values on that column’s own axis.
  function evolutionPoint(i, j, k) {
    const {models, before, after} = paperData.groups[i];
    const ticks = plots.evolution.ticks[i][j];
    const [x0,v0] = ticks[0], [x1,v1] = ticks.at(-1);
    const value = p => v0 + (p-x0)*(v1-v0)/(x1-x0);
    const [start,end] = plots.evolution.pairs[i][k][j];
    const a = value(start), b = value(end);
    const delta = (b/a-1)*100;
    const change = (delta > 0 ? "+" : "") + delta.toFixed(Math.abs(delta) < 1 ? 2 : 1) + "%";
    const label = models[k].replace(" <small>"," · ").replace("</small>","");
    const tip = detail(label, [[before, approx(a)], [after, approx(b)], ["Change", "≈ " + change]],
      levels[j] + " · AMW ×10⁻³", k);
    return {start, end, change, tip, label, a, b};
  }

  function evolution(i) {
    const first = [38.01714,37.76,37.68][i], step = [12.034286,11.52,11.36][i];
    return plots.evolution.ticks[i].map((_, j) =>
      series(plots.evolution.pairs[i].map((row, k) =>
        rect(108.88 + 60.48*j, first + step*k - 5.5, 52.24, 11, evolutionPoint(i,j,k).tip)
      ))
    ).join("");
  }

  function renderEvolution(art, i) {
    const {models, before, after} = paperData.groups[i];
    const titles = ["Thinking", "Agent harnesses", "Post-training"];
    const domain = i === 0 ? "Creative Writing" : "10 domains";
    const percent = v => (100 * v).toFixed(4) + "%";
    const rows = models.map((_,k) => plots.evolution.ticks[i].map((_,j) => evolutionPoint(i,j,k)));
    const labels = models.map((name,k) => {
      const readings = rows[k].map(({a,b},j) => [levels[j], approx(a) + " → " + b.toFixed(3)]);
      const tip = detail(rows[k][0].label, readings, before + " → " + after + " · AMW ×10⁻³", k);
      return `<div class="ev-model" ${tip} data-match="row-${k}"><span>${name}</span></div>`;
    }).join("");
    const columns = plots.evolution.ticks[i].map((ticks,j) => {
      const marks = models.map((_,k) => {
        const {start, end, change, tip} = rows[k][j];
        const a = percent(start), b = percent(end);
        return `<div class="ev-cell${end < start ? " drop" : ""}" ${tip} data-match="row-${k}">
          <div class="ev-line" style="--from:${a};--to:${b}"><i></i></div>
          ${i === 1 ? `<span class="ev-change">≈ ${change}</span>` : ""}
        </div>`;
      }).join("");
      const scale = ticks.map(([x,v]) =>
        `<span style="left:${percent(x)}">${v}</span>`).join("");
      return `<div class="ev-column" data-series>
        <b>${levels[j]}</b>
        <div class="ev-values"><div class="ev-guides">${scale}</div>${marks}</div>
      </div>`;
    }).join("");
    const panel = document.createElement("div");
    panel.className = "ev-panel";
    panel.style.setProperty("--n", models.length);
    panel.innerHTML = `<div class="ev-title"><h3>${titles[i]}</h3><span>${domain}</span></div>
      <div class="ev-key"><span>${before}</span><span>${after}</span><b>AMW × 10⁻³</b></div>
      <div class="ev-plot">
        <div class="ev-column" data-series><b>Model</b><div class="ev-values">${labels}</div></div>${columns}
      </div>`;
    art.querySelector("img").hidden = true;
    art.append(panel);
  }

  function deslopping() {
    const {counts, distances, format, models, methods} = paperData;
    // Marker centers in the source plot's bottom-left coordinate system.
    // Each model has an open marker followed by the three style instructions.
    const centers = [
      [[141.42,194.39],[146.81,197.18],[191.46,225.16],[180.48,219.26],
       [122.57,184.03],[123.40,184.15],[99.03,164.97],[102.14,167.29]],
      [[352.14,225.26],[336.87,216.54],[366.00,232.17],[323.54,209.37],
       [289.04,183.90],[284.26,178.99],[270.98,164.16],[268.23,160.79]],
      [[506.19,223.39],[476.37,213.91],[455.28,193.70],[447.99,187.00],
       [546.46,229.80],[483.63,192.38],[439.89,161.74],[437.87,158.34]]
    ];
    return centers.map((row,i) => {
      const points = row.map(([x,y],k) => {
        // The original and ODP points nearly coincide for Claude. Include
        // the original measurement on every instruction's tooltip.
        const model = Math.floor(k/4);
        const method = methods[k%4 - 1];
        const title = models[model] + " · " + (method || "Original");
        const value = (index, digits) => {
          const base = distances[model*4][index].toFixed(digits);
          return method ? base + " → " + distances[k][index].toFixed(digits) : base;
        };
        return dot(x, 263.448-y, 3.25, detail(title, [
          ["AMW ×10⁻³", value(2*i,3)], ["MMD", value(2*i+1,4)]
        ], levels[i] + (method ? " · Original → " + method : ""), k));
      });
      const bars = counts[i].map(([before,after,added,removed],k) =>
        rect(80.47+174.37*i, 146.29+14.136*k, i === 0 && k >= 4 ? 88 : 139.5, 12,
          detail(models[Math.floor(k/3)] + " · " + methods[k%3], [
            ["Before",format(before)], ["After",format(after)],
            ["No longer selected",format(removed)], ["Newly selected",format(added)]
          ], levels[i] + " patterns", k))
      );
      return series(points) + series(bars);
    }).join("");
  }

  const charts = {
    families: [960.70779,884.9975,families],
    similarity: [468,263,similarity],
    benchmarks: [748.8,149.04,benchmarks],
    domains: [468,169.2,domains],
    "evolution-a": [284.4,142,() => evolution(0)],
    "evolution-b": [284.4,92,() => evolution(1)],
    "evolution-c": [284.4,160,() => evolution(2)],
    deslopping: [571.2323,263.448,deslopping]
  };
  window.paperTips = element => {
    const chart = charts[element.dataset.plot];
    if (!chart || element.querySelector(".paper-hits")) return;
    if (element.closest(".evolution")) {
      renderEvolution(element, ["evolution-a","evolution-b","evolution-c"].indexOf(element.dataset.plot));
      return;
    }
    const [width,height,render] = chart;
    element.insertAdjacentHTML("beforeend",
      `<svg class="paper-hits" viewBox="0 0 ${width} ${height}" preserveAspectRatio="none"
         role="group" aria-label="Use the arrow keys to explore values.">${render()}</svg>`);
  };
})();
