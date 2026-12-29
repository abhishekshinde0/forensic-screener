"use strict";
const D = window.DATA, G = D.group, FRESH = `Updated ${new Date(D.built).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" })}`, NAV = { dashboard: "Screening report", compare: "Peer group", test: "Custom data", method: "Methodology" };
const peers = Object.fromEntries(G.measures.map(m => [m.key, m])), state = { page: "dashboard" };
let file = null; // a visitor's own figures: {text, name, result}
const card = (title, right, ...body) => h("section", { class: "card" }, h("div", { class: "top" }, h("h2", {}, title), right), h("div", { class: "body" }, body));
const signed = (v, text) => (v > 0 ? "+" : "") + text;
function kpi(name, value, ...lines) { return h("div", { class: "card kpi" }, h("div", { class: "l" }, name), h("div", { class: "v" }, value), h("dl", {}, lines.flatMap(([a, b, tone]) => [h("dt", {}, a), h("dd", { class: tone }, b)]))); }
const alertBox = (text, bad) => h("div", { class: "alert" + (bad ? " bad" : "") }, text);
const PERCENT = ["accruals", "receivables_gap"], shown = (key, v) => v == null ? "\u2013" : PERCENT.includes(key) ? pct(v) : num(v, key === "piotroski_f" ? 0 : 2);
const flaggedShare = g => g.count ? pct(g.flagged / g.count, 0) : "\u2013", amount = x => x == null ? "Not disclosed" : x.toLocaleString("en", { maximumFractionDigits: 2 });
const RULES = { beneish_m: ["Above \u22121.78", "Likelihood of earnings manipulation, based on eight financial ratios."], altman_z: ["2.60 or below", "Financial distress risk. Values below 1.10 indicate the distress zone."], piotroski_f: ["3 or below", "Financial strength, based on nine binary signals."],
  accruals: ["Above 10%", "Share of profit not received in cash, relative to average assets."], cash_conversion: ["Below 0.80", "Extent to which net profit is converted into operating cash flow."], receivables_gap: ["Above 10%", "Growth in receivables in excess of growth in revenue."] };
function saveState() { history.replaceState(null, "", "#" + new URLSearchParams(state)); }
function readState() { const p = new URLSearchParams(location.hash.slice(1)).get("page") ?? ""; if (Object.hasOwn(NAV, p)) state.page = p; }
const go = change => { Object.assign(state, change); render(); };
const current = () => $("company").value === "file" && file ? file.result : D.sample;

function render() {
  saveState(); document.querySelectorAll("nav a").forEach(a => a.toggleAttribute("aria-current", a.dataset.page === state.page));
  $("controls").hidden = state.page !== "dashboard"; $("title").textContent = NAV[state.page];
  $("sub").textContent = { compare: `Distribution of results for ${G.companies} large listed Indian companies, excluding financial companies.`, test: "Screen a company using figures from its annual reports.", method: "Measures, thresholds and limitations." }[state.page] || "";
  ({ dashboard, compare, test, method })[state.page]();
}
function choices(which) {
  $("company").replaceChildren(h("option", { value: "sample" }, "Sample company (illustrative)"), file ? h("option", { value: "file" }, file.name) : ""); $("company").value = which;
  const r = current(); $("year").replaceChildren(...[...r.years].reverse().map(y => h("option", { value: y }, String(y)))); $("year").value = r.year;
}
function dashboard() {
  const r = current(), m = Object.fromEntries(r.measures.map(x => [x.key, x])), done = r.measures.filter(x => x.value != null), flags = done.filter(x => x.flag);
  $("title").textContent = r.name; $("sub").textContent = `Earnings-quality screening for the financial year ended ${r.year}.${$("company").value === "sample" ? " The company and its figures are illustrative." : ""}`;
  const result = x => x.flag == null ? mark("NONE", "Not computed") : x.flag ? mark("CONCERN", "Flagged") : mark("PASS", "Not flagged"), chart = h("div", { class: "chart" });
  const tile = key => kpi(m[key].label, shown(key, m[key].value), ["Peer median", shown(key, peers[key].median)], ["Threshold", RULES[key][0]]);
  const row = k => r.table.rows.find(x => x[0] === k).slice(1), pair = [row("net_income"), row("cfo")], keep = r.table.years.map((_, i) => i).filter(i => pair.every(p => p[i] != null));
  const S = [{ name: "Net profit", color: "var(--s1)", values: keep.map(i => pair[0][i]) }, { name: "Operating cash flow", color: "var(--s2)", values: keep.map(i => pair[1][i]) }];
  $("page").replaceChildren(
    h("section", { class: "card banner " + (flags.length ? "warn" : done.length ? "good" : "") }, h("b", {}, mark(flags.length ? "CONCERN" : done.length ? "PASS" : "NONE", `${flags.length} of ${done.length} measures flagged`)), h("p", {}, "A flag indicates an area for further enquiry and is not a finding of misstatement.")),
    h("div", { class: "kpis" }, Object.keys(RULES).map(tile)),
    card("Screening results", null, table(["Measure", "Result", "Value", "Peer median", "Peers flagged", "Assessment"], r.measures.map(x => [h("b", {}, x.label), result(x), shown(x.key, x.value), shown(x.key, peers[x.key].median), flaggedShare(peers[x.key]), x.reading]), [2, 3, 4])),
    h("div", { class: "half" }, card("Net profit and operating cash flow", legend(S, true), chart, h("p", { class: "note" }, "Amounts are stated in the currency and units of the source file.")), card("Screening memo", null, h("pre", { class: "memo" }, r.memo))),
    card("Financial statement data", null, table(["Line item", ...r.table.years.map(String)], r.table.rows.map(([k, ...v]) => [r.table.labels[k], ...v.map(amount)]), r.table.years.map((_, i) => i + 1))));
  if (keep.length) barChart(chart, { names: keep.map(i => r.table.years[i]), label: "Net profit and operating cash flow by year", fmt: v => v.toLocaleString("en", { notation: Math.abs(v) >= 1e4 ? "compact" : "standard", maximumFractionDigits: 1 }), series: S });
  else chart.replaceChildren("Net profit or operating cash flow is not disclosed.");
}
function compare() {
  const chart = h("div", { class: "chart" }), short = { beneish_m: "Beneish M", altman_z: "Altman Z\u2033", piotroski_f: "Piotroski F", accruals: "Accruals", cash_conversion: "Cash conv.", receivables_gap: "Receivables" }, S = [{ name: "Companies flagged", color: "var(--s1)", values: G.measures.map(m => m.count ? m.flagged / m.count : 0) }];
  const label = Object.fromEntries(D.sample.measures.map(m => [m.key, m.label])), years = [...new Set(G.years)];
  $("page").replaceChildren(
    h("div", { class: "kpis" }, kpi("Companies screened", String(G.companies), ["Financial years", years.length > 1 ? `${years[0]}\u2013${years.at(-1)}` : String(years[0])]), ...["beneish_m", "accruals", "cash_conversion"].map(k => kpi(label[k], shown(k, peers[k].median), ["Statistic", "Median"], ["Companies flagged", `${peers[k].flagged} of ${peers[k].count}`]))),
    card("Share of companies flagged by measure", null, chart),
    card("Peer group results", null, table(["Measure", "Companies measured", "Median", "Threshold", "Companies flagged", "Share flagged"], G.measures.map(m => [h("b", {}, label[m.key]), String(m.count), shown(m.key, m.median), RULES[m.key][0], String(m.flagged), flaggedShare(m)]), [1, 2, 3, 4, 5]),
      h("p", { class: "note", style: "margin-top:12px" }, "Results are presented in aggregate and individual companies are not identified. The latest available annual financial statements are used.")));
  barChart(chart, { names: G.measures.map(m => short[m.key]), series: S, label: "Share of companies flagged by measure", fmt: (v, f) => pct(v, 0) });
}
let status;
const say = (t, bad) => status?.replaceChildren(t ? alertBox(t, bad) : "");
async function screen(text, name, year) {
  const result = await callPython({ sources: D.sources, packages: ["pandas"], say, module: "forensic_screener.web", fn: "from_upload", args: { text, name: name.replace(/\.csv$/i, ""), year: year || null } });
  file = { text, name, result }; say(""); choices("file"); go({ page: "dashboard" });
}
function test() {
  status = h("div", { role: "status" });
  $("page").replaceChildren(card("Screen custom data", null,
    h("p", {}, "Complete the template with at least two consecutive financial years from the company's annual reports. Values that are not disclosed should be left blank. The measures are not designed for banks, NBFCs or insurers."),
    h("div", { class: "form", style: "margin-top:14px" }, h("button", { type: "button", onclick: blank }, "Download blank template"), h("button", { type: "button", onclick: () => saveText("sample_company.csv", D.sample_csv) }, "Download sample file")),
    filePicker((text, name) => screen(text, name).catch(e => say(e.message, true)), "The file is processed in your browser and is not uploaded to a server. It is discarded when the page is closed."), status),
    card("Required line items", null, table(["Name in file", "Line item"], Object.entries(D.sample.table.labels))));
}
function blank() { const y = new Date().getFullYear(); saveText("accounts_template.csv", [`line_item,${y - 2},${y - 1},${y}`, ...D.sample.table.rows.map(r => r[0] + ",,,")].join("\n")); }
function method() {
  $("page").replaceChildren(
    card("Measures and thresholds", null, table(["Measure", "Purpose", "Flagged when"], D.sample.measures.map(m => [h("b", {}, m.label), RULES[m.key][1], RULES[m.key][0]]))),
    h("div", { class: "half" },
      card("Basis of preparation", null, h("ul", {}, [["Missing data", "A measure is reported as not computed if a required figure is not disclosed. No substitute value is used."], ["Financial companies", "Banks, NBFCs and insurers are excluded because the measures rely on current assets and gross margin."], ["Interpretation", "Rapid growth, acquisitions and changes in accounting standards may each result in a flag."], ["Thresholds", "The M-score, Z\u2033-score and F-score thresholds are based on published research. The remaining thresholds are screening judgements."], ["Calibration", "Published thresholds were derived largely from US companies and have not been recalibrated for India."], ["Data source", "Peer group figures use the Yahoo Finance classification of line items and should be verified against annual reports."]].map(([a, b]) => h("li", {}, h("b", {}, a + ". "), b)))),
      card("References", null, h("ul", {}, ["Beneish, M. D. (1999). The Detection of Earnings Manipulation. Financial Analysts Journal.", "Altman, E. I. Z\u2033-score model for non-manufacturers and emerging markets.", "Piotroski, J. D. (2000). Value Investing. Journal of Accounting Research.", "Sloan, R. G. (1996). Do Stock Prices Fully Reflect Information in Accruals and Cash Flows about Future Earnings? The Accounting Review."].map(x => h("li", {}, x))),
        h("p", {}, h("a", { href: "https://github.com/abhishekshinde0/forensic-screener/blob/main/docs/METHOD.md" }, "View formulas and full methodology")))));
}
$("company").onchange = e => { choices(e.target.value); render(); };
$("year").onchange = async e => {
  const year = Number(e.target.value), mine = $("company").value === "file", text = mine ? file.text : D.sample_csv;
  status = $("notices"); status.style.marginBottom = "14px";
  try { const r = await callPython({ sources: D.sources, packages: ["pandas"], say, module: "forensic_screener.web", fn: "from_upload", args: { text, name: current().name, year } }); if (mine) file.result = r; else D.sample = r; say(""); status.style.marginBottom = 0; render(); }
  catch (err) { say(err.message, true); }
};
choices("sample");
document.querySelectorAll("nav a").forEach(a => a.onclick = e => { e.preventDefault(); go({ page: a.dataset.page }); scrollTo(0, 0); });
const age = Math.floor((Date.now() - new Date(D.built)) / 864e5);
$("fresh").textContent = FRESH; $("fresh").title = `Last updated ${new Date(D.built).toLocaleString("en-GB")}`; $("fresh").classList.toggle("old", age > 5);
if (age > 5) { $("notices").append(alertBox(`The data was last updated ${age} days ago.`)); $("notices").style.marginBottom = "14px"; }
const setTheme = t => { document.documentElement.dataset.theme = t; $("theme").textContent = t === "dark" ? "Light" : "Dark"; try { localStorage.setItem("theme", t); } catch { } };
let saved; try { saved = localStorage.getItem("theme"); } catch { } setTheme(saved || "light"); $("theme").onclick = () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
readState(); render(); addEventListener("hashchange", () => { readState(); render(); });
