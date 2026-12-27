// Rearrange the exported panels in their original viewBox units. The drawing
// and the interactive marks move together, without another copy of the data.
(() => {
  const desktop = matchMedia("(min-width: 1200px)");
  const svg = (name, attrs) => {
    const node = document.createElementNS("http://www.w3.org/2000/svg", name);
    for (const [key,value] of Object.entries(attrs)) node.setAttribute(key, value);
    return node;
  };

  function artwork(art, hits) {
    const {width, height} = hits.viewBox.baseVal;
    const href = art.querySelector("img").src;
    const panel = (x,y,w,h, label) => svg("svg", {
      class: "paper-panel paper-hits", viewBox: [x,y,w,h].join(" "),
      role: "group", "aria-label": label
    });
    // Clip a portion of the original drawing, optionally moving it to a new
    // position. This also lets a split panel retain its shared axis labels.
    function crop(target, x,y,w,h, left=x, top=y) {
      const part = svg("svg", {x:left,y:top,width:w,height:h,viewBox:[x,y,w,h].join(" "),
        overflow:"hidden", "aria-hidden":"true"});
      part.append(svg("image", {href,width,height}));
      target.append(part);
      return part;
    }
    function place(target, groups, dx=0, dy=0) {
      const layer = svg("g", {transform: `translate(${dx} ${dy})`});
      layer.append(...groups);
      target.append(layer);
    }
    return {panel, crop, place, groups:[...hits.children]};
  }

  function families(sheet, {panel,crop,place,groups}) {
    const names = ["Lexical","Sentence","Paragraph","Overall"];
    const observers = [];
    groups.forEach((group,i) => {
      const x = i%2 * 480, y = i < 2 ? 0 : 336.12;
      const tree = document.createElement("div");
      const header = document.createElement("div");
      header.className = "tree-heading";
      const title = svg("svg", {viewBox:[x+170,y+5,140,21].join(" "), "aria-hidden":"true"});
      crop(title, x+170,y+5,140,21);
      const pane = document.createElement("div");
      pane.className = "tree-viewport";
      const drawing = panel(x,y+27,480,298, names[i] + " tree");
      crop(drawing, x,y+27,480,298);
      place(drawing, [group]);
      pane.append(drawing);

      // Keep the panel name and controls in view when reading either side
      // of the tree. Touch screens and trackpads can pan the drawing directly.
      function arrow(direction) {
        const button = document.createElement("button");
        const side = direction < 0 ? "left" : "right";
        button.type = "button";
        button.setAttribute("aria-label", "Scroll " + names[i] + " tree " + side);
        button.textContent = direction < 0 ? "←" : "→";
        button.onclick = e => {
          e.stopPropagation();
          chartDetails.hide();
          pane.scrollBy({left:direction * pane.clientWidth * .8, behavior:"auto"});
        };
        return button;
      }
      const prev = arrow(-1), next = arrow(1);
      function edges() {
        const end = pane.scrollWidth - pane.clientWidth;
        prev.hidden = next.hidden = end <= 1;
        prev.disabled = pane.scrollLeft <= 1;
        next.disabled = pane.scrollLeft >= end - 1;
      }
      header.append(prev,title,next);
      tree.append(header,pane);
      sheet.append(tree);
      pane.addEventListener("scroll", edges, {passive:true});
      pane.addEventListener("focusin", e => {
        const label = e.target.querySelector(".label-hit");
        if (!label) return;
        const box = pane.getBoundingClientRect(), mark = label.getBoundingClientRect();
        if (mark.left < box.left || mark.right > box.right)
          pane.scrollLeft += mark.left - box.left - (box.width-mark.width)/2;
      });
      const observer = new ResizeObserver(edges);
      observer.observe(pane);
      observers.push(observer);
    });
    for (const x of [0,480]) {
      const bars = panel(x,693,480,172, "Within and outside family distances");
      bars.classList.add("tree-means");
      crop(bars, x,693,480,172);
      sheet.append(bars);
    }
    return () => observers.forEach(observer => observer.disconnect());
  }

  function similarity(sheet, {panel,crop,place,groups}) {
    const key = panel(0,0,270,12,"Overall similarity from 0 to 1");
    crop(key, 0,0,90,12);
    crop(key, 300,0,168,12,102);
    key.classList.add("similarity-key");
    sheet.append(key);
    // Each outside-family matrix has seven other models followed by six
    // members of the opposite family. Repeat the row names for both blocks.
    for (const [i,name] of ["GPT","Claude"].entries()) {
      const family = document.createElement("div");
      const rows = groups.slice(i*6, i*6+6).map(g => [...g.children]);
      const y = 122*i;
      for (const [block,x,w] of [[0,62,122.4],[1,200.8,142.8],[2,343.6,122.4]]) {
        const start = block === 2 ? 26 : 14;
        const chart = panel(0,start,207,137-start, (block ? "Outside " : "Within ") + name);
        if (block !== 2) crop(chart, x,y+14,w,12,62,14);
        crop(chart, 0,y+26,60,74,0,26);
        crop(chart, x,y+26,w,74,62,26);
        // The column labels are rotated 36 degrees. Split along the same
        // angle so neighboring labels stay intact at the group boundary.
        if (block === 0) {
          crop(chart, 0,y+100,185,37,0,100);
        } else {
          const id = "matrix-labels-" + i + "-" + block;
          const clip = svg("clipPath", {id});
          const points = block === 1 ? "47,100 207,100 156,137 47,137" : "64,100 185,100 185,137 13,137";
          clip.append(svg("polygon",{points}));
          const labels = svg("g", {"clip-path":"url(#" + id + ")"});
          chart.append(clip, labels);
          crop(labels, x-51,y+100,w+54,37,11,100);
        }
        const data = rows.map(row => {
          const series = svg("g", {"data-series":""});
          const cells = row.filter(cell => cell.x.baseVal.value >= x-.01 && cell.x.baseVal.value < x+w-.01);
          cells[0].setAttribute("tabindex", "0");
          series.append(...cells);
          return series;
        });
        place(chart,data,62-x,-y);
        family.append(chart);
      }
      sheet.append(family);
    }
  }

  function benchmarks(sheet, {panel,crop,place,groups}) {
    groups.forEach((group,i) => {
      const offset = 144.144*i;
      const p = panel(5,0,161,149.04, paperData.tasks[i].join(" · "));
      crop(p, 5,0,15,149.04);
      const start = i === 3 ? 27 : 22;
      crop(p, start+offset,0,166-start,149.04,start);
      place(p,[group],-offset);
      sheet.append(p);
    });
  }

  function domains(sheet, {panel,crop,place,groups}) {
    ["Lexical","Sentence","Paragraph"].forEach((name,i) => {
      const offset = 89.856*i;
      const p = panel(3,3,148,163, name + " by domain");
      crop(p, i ? 62+offset : 7,3,62,16,7);
      crop(p, 3,20,56,126);
      crop(p, 59+offset,20,i === 2 ? 92 : 89.5,146,59);
      place(p,[groups[i]],-offset);
      sheet.append(p);
    });
    const swarm = panel(328,3,148,163,"Relative to Human");
    crop(swarm, 332,3,136,163);
    place(swarm,groups.slice(3));
    sheet.append(swarm);
  }

  function deslopping(sheet, {panel,crop,place,groups}) {
    ["Lexical","Sentence","Paragraph"].forEach((name,i) => {
      const offset = i*174.37115;
      const p = panel(0,2,223,258, name + " distances and pattern counts");
      crop(p, 0,2,56,138);
      crop(p, 56+offset,2,167,138,56);
      crop(p, 0,140,78,120);
      crop(p, 78+offset,140,145,120,78);
      place(p, groups.slice(i*2,i*2+2), -offset);
      sheet.append(p);
    });
  }

  const layouts = {families, similarity, benchmarks, domains, deslopping};
  window.reflowPaper = art => {
    const layout = layouts[art.dataset.plot];
    if (!layout || !art.closest("main") || !art.querySelector(".paper-hits")) return;
    let dispose;
    function update() {
      const current = art.querySelector(".paper-slices");
      if (desktop.matches) {
        if (current) {
          dispose?.();
          current.remove();
          window.paperTips(art);
        }
      } else if (!current) {
        const hits = art.querySelector(":scope > .paper-hits");
        const sheet = document.createElement("div");
        sheet.className = "paper-slices";
        dispose = layout(sheet,artwork(art,hits));
        hits.replaceWith(sheet);
      }
    }
    desktop.addEventListener("change",update);
    update();
  };
})();
