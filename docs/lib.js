// Small shared helpers: elements, charts, file picking, and running the project's own Python in the browser.
"use strict";
const NS = "http://www.w3.org/2000/svg";
function h(tag, attrs = {}, ...kids) {
  const svg = ["svg", "path", "line", "rect", "circle", "text", "g"].includes(tag);
  const e = svg ? document.createElementNS(NS, tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...kids.flat().filter(x => x != null));
  return e;
}
const $ = id => document.getElementById(id);
const pct = (v, d = 1) => (v * 100).toFixed(d).replace(/^-/, "\u2212") + "%";
const num = (v, d = 2) => v.toFixed(d).replace(/^-/, "\u2212");
const nice = d => new Date(d + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const MARKS = { BETTER: ["good", "\u2713"], WORSE: ["bad", "\u2715"], PASS: ["good", "\u2713"], QUALIFIED: ["warn", "!"], CONCERN: ["warn", "!"], ADVERSE: ["bad", "\u2715"], FAIL: ["bad", "\u2715"] };
function mark(word, shown) { const [c, i] = MARKS[word] || ["", "\u2013"]; return h("span", { class: "mark " + c, "data-i": i }, shown || word); }
function table(heads, rows, numeric = []) {
  return h("div", { class: "scroll" }, h("table", {}, h("thead", {}, h("tr", {}, heads.map((x, i) => h("th", { class: numeric.includes(i) && "n" }, x)))),
    h("tbody", {}, rows.map(r => h("tr", {}, r.map((x, i) => h("td", { class: numeric.includes(i) && "n" }, x)))))));
}
function legend(series, box) { return h("div", { class: "legend" }, series.map(s => h("span", { class: "key" }, h("i", { class: box && "box", style: `background:${s.color}` }), s.name))); }
function ticks(lo, hi, n = 5) {
  const raw = (hi - lo || 1) / n, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 5, 10].map(m => m * p).find(s => s >= raw);
  const out = []; for (let v = Math.ceil(lo / step - 1e-9) * step; v <= hi + step * 1e-9; v += step) out.push(Math.abs(v) < step / 1e6 ? 0 : v); return out;
}
function tip(box, x, w, title, rows) {
  box.querySelector(".tip")?.remove();
  const t = h("div", { class: "tip", role: "status" }, h("span", { class: "quiet" }, title), rows.map(r => h("div", {}, h("i", { style: `width:14px;height:2px;background:${r.color}` }), h("b", {}, r.value), r.name)));
  box.append(t); t.style.top = "0px"; t.style.left = Math.max(0, Math.min(x + 14 + t.offsetWidth > w ? x - t.offsetWidth - 14 : x + 14, w - t.offsetWidth)) + "px";
}
const drawn = new Map();
new ResizeObserver(() => { for (const [el, f] of drawn) if (el.isConnected && el.clientWidth !== el._w) f(); }).observe(document.documentElement);
function draw(el, f) { const safe = () => { if (el.clientWidth >= 120) f(); }; drawn.set(el, safe); safe(); }

// options: dates, series [{name,color,values}], fmt, log, area
function lineChart(el, o) {
  draw(el, () => {
    const w = el._w = el.clientWidth || 600, H = o.height || 270, L = 52, R = 12, T = 8, B = 26;
    const all = o.series.flatMap(s => s.values), t = o.log ? Math.log : x => x;
    let lo = Math.min(...all), hi = Math.max(...all); if (hi === lo) hi = lo + 1; if (o.zeroTop) hi = 0;
    const X = i => L + i / Math.max(1, o.dates.length - 1) * (w - L - R), Y = v => T + (t(hi) - t(v)) / (t(hi) - t(lo)) * (H - T - B);
    let marks = ticks(lo, hi, 4);
    if (o.log && hi / lo > 3) { marks = []; for (let p = 10 ** Math.floor(Math.log10(lo)); p <= hi; p *= 10) for (const m of hi / lo > 60 ? [1, 3] : [1, 2, 5]) if (m * p >= lo && m * p <= hi) marks.push(m * p); }
    const svg = h("svg", { height: H, viewBox: `0 0 ${w} ${H}`, role: "img", "aria-label": o.label, tabindex: 0 });
    const place = d => { let a = 0, b = o.dates.length - 1; while (a < b) { const m = a + b >> 1; o.dates[m] < d ? a = m + 1 : b = m; } return X(a); };
    for (const [from, to] of o.bands || []) svg.append(h("rect", { x: place(from), y: T, width: Math.max(0, place(to) - place(from)), height: H - T - B, fill: "var(--band)" }));
    for (const m of marks) svg.append(h("line", { x1: L, x2: w - R, y1: Y(m), y2: Y(m), stroke: "var(--grid)" }), h("text", { x: L - 8, y: Y(m) + 4, "text-anchor": "end" }, o.fmt(m)));
    let prev = -99; const span = new Date(o.dates.at(-1)) - new Date(o.dates[0]);
    o.dates.forEach((d, i) => { if (i && d.slice(0, 4) !== o.dates[i - 1].slice(0, 4) && X(i) - prev > 52 && X(i) < w - 30) { prev = X(i); svg.append(h("text", { x: X(i), y: H - 6, "text-anchor": "middle" }, d.slice(0, 4))); } });
    if (prev < 0 || span < 4e10) svg.append(h("text", { x: L, y: H - 6 }, nice(o.dates[0])));
    svg.append(h("line", { x1: L, x2: w - R, y1: H - B, y2: H - B, stroke: "var(--axis)" }));
    for (const s of [...o.series].reverse()) {
      const line = s.values.map((v, i) => (i ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1)).join("");
      if (o.area) svg.append(h("path", { d: `${line}L${X(s.values.length - 1)} ${Y(0)}L${X(0)} ${Y(0)}Z`, fill: s.color, opacity: .1 }));
      svg.append(h("path", { d: line, fill: "none", stroke: s.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    }
    if (o.mark) { // a labelled vertical line at a date
      const i = o.dates.findIndex(d => d >= o.mark.date);
      if (i > 0) svg.append(h("line", { x1: X(i), x2: X(i), y1: T, y2: H - B, stroke: "var(--ink2)", "stroke-width": 1.5, "stroke-dasharray": "6 4" }),
        h("text", { x: X(i) + (X(i) > w * .7 ? -6 : 6), y: T + 11, "text-anchor": X(i) > w * .7 ? "end" : "start" }, o.mark.text));
    }
    const hair = h("line", { y1: T, y2: H - B, stroke: "var(--axis)", visibility: "hidden" }); svg.append(hair);
    let at = o.dates.length - 1;
    const show = i => { at = Math.max(0, Math.min(o.dates.length - 1, i)); hair.setAttribute("x1", X(at)); hair.setAttribute("x2", X(at)); hair.setAttribute("visibility", "visible");
      tip(el, X(at), w, nice(o.dates[at]), o.series.map(s => ({ name: s.name, color: s.color, value: o.fmt(s.values[at], true) }))); };
    const hide = () => { hair.setAttribute("visibility", "hidden"); el.querySelector(".tip")?.remove(); };
    svg.addEventListener("pointermove", e => show(Math.round((e.clientX - svg.getBoundingClientRect().left - L) / (w - L - R) * (o.dates.length - 1))));
    svg.addEventListener("pointerleave", hide); svg.addEventListener("blur", hide); svg.addEventListener("focus", () => show(at));
    svg.addEventListener("keydown", e => { const s = { ArrowLeft: -1, ArrowRight: 1 }[e.key]; if (s) { e.preventDefault(); show(at + s * Math.ceil(o.dates.length / 100)); } });
    el.replaceChildren(svg);
  });
}
// options: names, series [{name,color,values}], fmt
function barChart(el, o) {
  draw(el, () => {
    const w = el._w = el.clientWidth || 600, H = o.height || 230, L = 50, R = 6, T = 8, B = 26, all = o.series.flatMap(s => s.values);
    const lo = Math.min(0, ...all), hi = Math.max(0, ...all) || .01, Y = v => T + (hi - v) / (hi - lo) * (H - T - B), band = (w - L - R) / o.names.length;
    const bw = Math.min(24, Math.max(2, (band * .72 - 2) / o.series.length)), svg = h("svg", { height: H, viewBox: `0 0 ${w} ${H}`, role: "img", "aria-label": o.label });
    for (const m of ticks(lo, hi, 4)) svg.append(h("line", { x1: L, x2: w - R, y1: Y(m), y2: Y(m), stroke: m ? "var(--grid)" : "var(--axis)" }), h("text", { x: L - 8, y: Y(m) + 4, "text-anchor": "end" }, o.fmt(m)));
    const every = Math.ceil(40 / band);
    o.names.forEach((n, i) => {
      const x0 = L + i * band, mid = x0 + band / 2, start = mid - (bw * o.series.length + 2 * (o.series.length - 1)) / 2;
      const show = () => tip(el, mid, w, String(n), o.series.map(s => ({ name: s.name, color: s.color, value: o.fmt(s.values[i], true) }))), hide = () => el.querySelector(".tip")?.remove();
      const g = h("g", { tabindex: 0, onpointerenter: show, onpointerleave: hide, onfocus: show, onblur: hide }, h("rect", { x: x0, y: T, width: band, height: H - T - B, fill: "transparent" }));
      o.series.forEach((s, k) => { const v = s.values[i], x = start + k * (bw + 2), y0 = Y(0), y1 = Y(v), r = Math.min(4, bw / 2, Math.abs(y1 - y0)), d = v >= 0 ? 1 : -1;
        if (Math.abs(y1 - y0) > .3) g.append(h("path", { fill: s.color, d: `M${x} ${y0}V${y1 + d * r}Q${x} ${y1} ${x + r} ${y1}H${x + bw - r}Q${x + bw} ${y1} ${x + bw} ${y1 + d * r}V${y0}Z` })); });
      if (i % every === 0) g.append(h("text", { x: mid, y: H - 6, "text-anchor": "middle" }, String(n)));
      svg.append(g);
    });
    el.replaceChildren(svg);
  });
}
// A drop area and button. The file is read here, in the page, and sent nowhere.
function filePicker(onText, note) {
  const input = h("input", { type: "file", accept: ".csv,text/csv", hidden: true, onchange: () => { take(input.files[0]); input.value = ""; } }), name = h("span", { class: "quiet" }, "or drag and drop a CSV file");
  const take = async f => { if (!f) return; if (f.size > 20e6) { name.textContent = "The file exceeds the 20 MB limit."; return; } name.textContent = f.name; onText(await f.text(), f.name); };
  const box = h("div", { class: "drop" }, h("div", { class: "row", style: "align-items:center" }, h("button", { type: "button", class: "main", onclick: () => input.click() }, "Select file"), name, input), note && h("p", { class: "note", style: "margin:10px 0 0" }, note));
  box.addEventListener("dragover", e => { e.preventDefault(); box.classList.add("over"); }); box.addEventListener("dragleave", () => box.classList.remove("over"));
  box.addEventListener("drop", e => { e.preventDefault(); box.classList.remove("over"); take(e.dataTransfer.files[0]); });
  return box;
}
function saveText(name, text) { const a = h("a", { href: URL.createObjectURL(new Blob([text], { type: "text/csv" })), download: name }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); }

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.29.3/full/";
let engine;
// The project's Python files travel inside data.js, so uploads run the same code as the repository.
function startPython(sources, packages, say) {
  return engine ??= (async () => {
    say("Loading the calculation engine...");
    await new Promise((ok, no) => document.head.append(h("script", { src: PYODIDE + "pyodide.js", onload: ok, onerror: () => no(new Error("The calculation engine could not be loaded. Check the connection and try again.")) })));
    const py = await loadPyodide({ indexURL: PYODIDE });
    await py.loadPackage(packages);
    for (const [path, text] of Object.entries(sources)) { py.FS.mkdirTree("/app/" + path.split("/").slice(0, -1).join("/")); py.FS.writeFile("/app/" + path, text); }
    py.runPython("import sys, json, warnings; sys.path.insert(0, '/app'); warnings.filterwarnings('ignore')");
    return py;
  })().catch(e => { engine = null; throw e; });
}
async function callPython(o) { // {sources, packages, say, module, fn, args}
  const py = await startPython(o.sources, o.packages, o.say);
  o.say("Processing the file..."); await new Promise(r => setTimeout(r, 30));
  py.globals.set("ARGS", JSON.stringify(o.args));
  try { return JSON.parse(py.runPython(`import ${o.module} as M\njson.dumps(M.${o.fn}(**json.loads(ARGS)), allow_nan=False)`)); }
  catch (e) { throw new Error(String(e.message).trim().split("\n").at(-1).replace(/^\w+(Error|Exception): /, "")); }
}
function loadScript(src) { return new Promise((ok, no) => document.head.append(h("script", { src, onload: ok, onerror: () => no(new Error("The results could not be loaded. Check the connection and try again.")) }))); }
