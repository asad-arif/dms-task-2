const data = window.BRIEFING;
const tip = document.getElementById("tip");

const ZONE = {
  CORE: { color: "#0f6e56", label: "Core", line: "Right crowd, AURORA already at least 18%." },
  ATTACKABLE: { color: "#d97706", label: "Attackable", line: "Right crowd, AURORA still under 18%." },
  NEUTRAL: { color: "#a8a29e", label: "Neutral", line: "Middle of the fit range. Not this wave." },
  DISTANT: { color: "#57534e", label: "Distant", line: "Wrong crowd for AURORA." },
};

function el(name, attrs, text) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  Object.entries(attrs || {}).forEach(([key, value]) => node.setAttribute(key, value));
  if (text != null) node.textContent = text;
  return node;
}

function showTip(event, text) {
  tip.hidden = false;
  tip.textContent = text;
  tip.style.left = Math.min(event.clientX + 14, window.innerWidth - 250) + "px";
  tip.style.top = event.clientY + 14 + "px";
}

function hideTip() {
  tip.hidden = true;
}

function mix(from, to, t) {
  const parse = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const a = parse(from);
  const b = parse(to);
  const c = a.map((value, i) => Math.round(value + (b[i] - value) * t));
  return `rgb(${c.join(",")})`;
}

function bdiFill(value) {
  if (value >= 100) return mix("#d7ebe4", "#0f6e56", Math.min(1, (value - 100) / 80));
  return mix("#f6e4d8", "#9a3412", Math.min(1, (100 - value) / 80));
}

function bdiText(value) {
  const strength = Math.abs(value - 100) / 80;
  return strength > 0.55 ? "#fff" : "#1f1a17";
}

function drawBdi() {
  const rows = data.segments.slice().sort((a, b) => b.bdi.AURORA - a.bdi.AURORA);
  const width = 520;
  const height = 36 * rows.length + 36;
  const left = 168;
  const right = 36;
  const plot = width - left - right;
  const min = 20;
  const max = 180;
  const xOf = (value) => left + ((value - min) / (max - min)) * plot;
  const svg = el("svg", { viewBox: `0 0 ${width} ${height}`, role: "img" });
  svg.append(el("title", {}, "AURORA Brand Dominance Index by visitor segment. 100 means no link."));

  [20, 60, 100, 140, 180].forEach((tick) => {
    const x = xOf(tick);
    svg.append(el("line", { x1: x, x2: x, y1: 8, y2: height - 22, stroke: tick === 100 ? "#1f1a17" : "#e3dcd1", "stroke-width": tick === 100 ? 1.5 : 1 }));
    svg.append(el("text", { x, y: height - 6, "text-anchor": "middle", "font-size": 11, fill: "#6d645c" }, String(tick)));
  });
  svg.append(el("text", { x: xOf(100), y: 12, "text-anchor": "middle", "font-size": 11, fill: "#1f1a17" }, "no link"));

  rows.forEach((row, index) => {
    const y = 22 + index * 36;
    const value = row.bdi.AURORA;
    const x0 = xOf(Math.min(100, value));
    const x1 = xOf(Math.max(100, value));
    const bar = el("rect", {
      x: x0, y: y, width: Math.max(x1 - x0, 1), height: 18, rx: 3,
      fill: value >= 100 ? "#0f6e56" : "#9a3412",
    });
    const label = el("text", { x: left - 8, y: y + 14, "text-anchor": "end", "font-size": 13, fill: "#1f1a17" }, row.name);
    const number = el("text", {
      x: value >= 100 ? x1 + 6 : x0 - 6,
      y: y + 14,
      "text-anchor": value >= 100 ? "start" : "end",
      "font-size": 12,
      fill: "#1f1a17",
    }, String(Math.round(value)));
    const hit = el("rect", { x: 0, y: y - 4, width, height: 32, fill: "transparent" });
    const message = `${row.name}: AURORA score ${Math.round(value)}. ${value >= 100 ? "Moves with AURORA." : "Moves against AURORA."}`;
    hit.addEventListener("mousemove", (event) => showTip(event, message));
    hit.addEventListener("mouseleave", hideTip);
    svg.append(label, bar, number, hit);
  });

  document.getElementById("bdi").append(svg);
}

function drawHeat() {
  const rows = data.segments.slice().sort((a, b) => b.bdi.AURORA - a.bdi.AURORA);
  const brands = data.brands;
  const cellW = 58;
  const cellH = 32;
  const left = 168;
  const top = 48;
  const width = left + brands.length * cellW + 8;
  const height = top + rows.length * cellH + 8;
  const svg = el("svg", { viewBox: `0 0 ${width} ${height}`, role: "img" });
  svg.append(el("title", {}, "Brand Dominance Index for eight visitor segments and six brands."));

  brands.forEach((brand, column) => {
    const x = left + column * cellW + cellW / 2;
    const name = el("text", { x, y: 16, "text-anchor": "middle", "font-size": 11, fill: "#1f1a17" }, brand);
    const owner = el("text", { x, y: 32, "text-anchor": "middle", "font-size": 10, fill: "#6d645c" }, data.brandNote[brand]);
    svg.append(name, owner);
  });

  rows.forEach((row, r) => {
    const y = top + r * cellH;
    svg.append(el("text", { x: left - 8, y: y + 21, "text-anchor": "end", "font-size": 12, fill: "#1f1a17" }, row.name));
    brands.forEach((brand, c) => {
      const value = row.bdi[brand];
      const cell = el("rect", {
        x: left + c * cellW + 2,
        y: y + 2,
        width: cellW - 4,
        height: cellH - 4,
        rx: 4,
        fill: bdiFill(value),
      });
      const number = el("text", {
        x: left + c * cellW + cellW / 2,
        y: y + 21,
        "text-anchor": "middle",
        "font-size": 12,
        fill: bdiText(value),
      }, String(Math.round(value)));
      const hit = el("rect", { x: left + c * cellW, y, width: cellW, height: cellH, fill: "transparent" });
      hit.addEventListener("mousemove", (event) => {
        showTip(event, `${row.name} and ${brand}: ${Math.round(value)}. ${value >= 100 ? "Together." : "Apart."}`);
      });
      hit.addEventListener("mouseleave", hideTip);
      svg.append(cell, number, hit);
    });
  });

  document.getElementById("heat").append(svg);
}

function drawGroups() {
  const groups = data.groups;
  const width = 1040;
  const height = 320;
  const left = 48;
  const bottom = 78;
  const top = 16;
  const plotH = height - top - bottom;
  const max = 40;
  const gap = 24;
  const barW = (width - left - 24 - gap * groups.length) / groups.length;
  const yOf = (value) => top + plotH - (value / max) * plotH;
  const svg = el("svg", { viewBox: `0 0 ${width} ${height}`, role: "img" });
  svg.append(el("title", {}, "Average AURORA unit share by visitor group, compared with the 9.1 percent citywide average."));

  [0, 10, 20, 30, 40].forEach((tick) => {
    const y = yOf(tick);
    svg.append(el("line", { x1: left, x2: width - 12, y1: y, y2: y, stroke: "#e3dcd1" }));
    svg.append(el("text", { x: left - 8, y: y + 4, "text-anchor": "end", "font-size": 12, fill: "#6d645c" }, tick + "%"));
  });
  svg.append(el("text", {
    x: 14, y: top + plotH / 2, "text-anchor": "middle", "font-size": 12, fill: "#6d645c",
    transform: `rotate(-90 14 ${top + plotH / 2})`,
  }, "AURORA share of units"));

  const avgY = yOf(data.cityAurora);
  svg.append(el("line", { x1: left, x2: width - 12, y1: avgY, y2: avgY, stroke: "#1f1a17", "stroke-dasharray": "4 4" }));
  svg.append(el("text", { x: left + 8, y: top + 14, "text-anchor": "start", "font-size": 12, fill: "#1f1a17" }, "Dashed line = city average, 9.1%"));

  groups.forEach((group, index) => {
    const x = left + gap / 2 + index * (barW + gap);
    const y = yOf(group.aurora);
    const bar = el("rect", {
      x, y, width: barW, height: yOf(0) - y, rx: 4,
      fill: group.aurora >= data.cityAurora ? "#0f6e56" : "#9a3412",
    });
    svg.append(bar);
    const shortName = {
      1: "City mix",
      2: "Families and seniors",
      3: "Budget and commuters",
      4: "Students, night-life",
      5: "Premium crowd",
    }[group.id];
    svg.append(el("text", { x: x + barW / 2, y: y - 8, "text-anchor": "middle", "font-size": 14, fill: "#1f1a17" }, group.aurora.toFixed(1) + "%"));
    svg.append(el("text", { x: x + barW / 2, y: height - 48, "text-anchor": "middle", "font-size": 13, fill: "#1f1a17" }, shortName));
    svg.append(el("text", { x: x + barW / 2, y: height - 28, "text-anchor": "middle", "font-size": 12, fill: "#6d645c" }, group.n + " shops"));
    const hit = el("rect", { x, y: top, width: barW, height: plotH, fill: "transparent" });
    hit.addEventListener("mousemove", (event) => {
      showTip(event, `${group.name}. ${group.who}. ${group.n} shops. AURORA averages ${group.aurora}% of units.`);
    });
    hit.addEventListener("mouseleave", hideTip);
    svg.append(hit);
  });

  document.getElementById("groups-chart").append(svg);
}

let activeZone = "ALL";

function drawZones() {
  const order = ["CORE", "ATTACKABLE", "NEUTRAL", "DISTANT"];
  const host = document.getElementById("zone-stats");
  host.innerHTML = "";
  order.forEach((zone) => {
    const button = document.createElement("button");
    button.className = "stat";
    button.type = "button";
    button.setAttribute("aria-pressed", activeZone === zone ? "true" : "false");
    button.innerHTML = `<strong>${data.zones[zone]}</strong><em><i class="swatch" style="background:${ZONE[zone].color}"></i>${ZONE[zone].label}</em><small>${ZONE[zone].line}</small>`;
    button.addEventListener("click", () => {
      activeZone = activeZone === zone ? "ALL" : zone;
      drawZones();
      drawMap();
    });
    host.append(button);
  });
}

function drawMap() {
  const width = 1040;
  const height = 520;
  const pad = 28;
  const lons = data.shops.map((shop) => shop.lon);
  const lats = data.shops.map((shop) => shop.lat);
  const lon0 = Math.min(...lons);
  const lon1 = Math.max(...lons);
  const lat0 = Math.min(...lats);
  const lat1 = Math.max(...lats);
  const xOf = (lon) => pad + ((lon - lon0) / (lon1 - lon0)) * (width - pad * 2);
  const yOf = (lat) => pad + ((lat1 - lat) / (lat1 - lat0)) * (height - pad * 2);
  const svg = el("svg", { viewBox: `0 0 ${width} ${height}`, role: "img" });
  svg.append(el("title", {}, "Map of 796 Vienna shops colored by activation zone."));
  svg.append(el("rect", { x: 0, y: 0, width, height, fill: "#f7f4ee" }));
  svg.append(el("text", { x: pad, y: 18, "font-size": 12, fill: "#6d645c" }, "North"));
  svg.append(el("text", { x: width - pad, y: height - 10, "text-anchor": "end", "font-size": 12, fill: "#6d645c" }, "East →"));

  const ordered = ["DISTANT", "NEUTRAL", "CORE", "ATTACKABLE"];
  ordered.forEach((zone) => {
    data.shops.filter((shop) => shop.zone === zone).forEach((shop) => {
      const dim = activeZone !== "ALL" && shop.zone !== activeZone;
      const dot = el("circle", {
        cx: xOf(shop.lon),
        cy: yOf(shop.lat),
        r: shop.zone === "ATTACKABLE" ? 5 : 3.5,
        fill: ZONE[shop.zone].color,
        opacity: dim ? 0.08 : 0.85,
      });
      dot.addEventListener("mousemove", (event) => {
        showTip(event, `${shop.id} · ${ZONE[shop.zone].label} · ${shop.type} · district ${shop.district} · AURORA ${shop.aurora}%`);
      });
      dot.addEventListener("mouseleave", hideTip);
      svg.append(dot);
    });
  });

  const host = document.getElementById("map");
  host.innerHTML = "";
  host.append(svg);
}

function drawTop() {
  const rows = data.top20;
  const width = 1040;
  const rowH = 28;
  const height = 36 + rows.length * rowH;
  const left = 210;
  const right = 70;
  const max = Math.max(...rows.map((row) => row.visitors));
  const xOf = (value) => left + (value / max) * (width - left - right);
  const svg = el("svg", { viewBox: `0 0 ${width} ${height}`, role: "img" });
  svg.append(el("title", {}, "Top 20 attackable shops by monthly visitors, with AURORA sales share."));
  svg.append(el("text", { x: left, y: 16, "font-size": 12, fill: "#6d645c" }, "Visitors per month"));

  rows.forEach((row, index) => {
    const y = 28 + index * rowH;
    const label = `${row.rank}. ${row.id} · ${row.type} · d${row.district}`;
    svg.append(el("text", { x: left - 8, y: y + 12, "text-anchor": "end", "font-size": 12, fill: "#1f1a17" }, label));
    const bar = el("rect", { x: left, y: y, width: xOf(row.visitors) - left, height: 16, rx: 3, fill: "#d97706" });
    svg.append(bar);
    svg.append(el("text", { x: xOf(row.visitors) + 6, y: y + 13, "font-size": 12, fill: "#1f1a17" }, row.aurora.toFixed(1) + "%"));
    const hit = el("rect", { x: 0, y: y - 4, width, height: rowH, fill: "transparent" });
    hit.addEventListener("mousemove", (event) => {
      showTip(event, `${row.id}: ${row.visitors.toLocaleString("en-US")} visitors a month, AURORA is ${row.aurora}% of units. Fit ${row.fit}.`);
    });
    hit.addEventListener("mouseleave", hideTip);
    svg.append(hit);
  });

  document.getElementById("top").append(svg);
}

drawBdi();
drawHeat();
drawGroups();
drawZones();
drawMap();
drawTop();
