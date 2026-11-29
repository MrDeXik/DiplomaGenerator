"use strict";
const $ = id => document.getElementById(id);
const ns = "http://www.w3.org/2000/svg";
const pointsPerMm = 72 / 25.4;
let layout, sample, drag, marker, dirty = false;
const nodes = new Map();
const preset = () => $("preset").value;
const field = () => $("field").value;
const fields = () => layout.presets[preset()];
const status = message => { $("status").textContent = message; };

function markEdited() {
  dirty = true;
  status("Unsaved changes");
}

function todayISO() {
  const now = new Date();
  return [now.getFullYear(), String(now.getMonth() + 1).padStart(2, "0"),
    String(now.getDate()).padStart(2, "0")].join("-");
}

function draw() {
  const anchors = {left: "start", center: "middle", right: "end"};
  for (const [name, node] of nodes) {
    const f = fields()[name];
    if (name === "Placement") {
      node.textContent = f.number_only ? sample[name].split(".")[0].trim() + "." : sample[name];
    }
    if (name === "Date") {
      const [year, month, day] = (layout.event_date || todayISO()).split("-");
      node.textContent = Number(day) + ". " + Number(month) + ". " + year;
    }
    node.setAttribute("x", f.x);
    node.setAttribute("y", f.y);
    node.setAttribute("text-anchor", anchors[f.align]);
    node.setAttribute("font-size", f.size / pointsPerMm);
    node.setAttribute("display", f.visible ? "inline" : "none");
  }
  const f = fields()[field()];
  marker.setAttribute("cx", f.x);
  marker.setAttribute("cy", f.y);
  marker.setAttribute("display", f.visible ? "inline" : "none");
}

function controls() {
  const f = fields()[field()];
  for (const key of ["x", "y", "size", "align"]) $(key).value = f[key];
  $("visible").checked = f.visible;
  $("fieldVisibility").hidden = field() === "Date";
  $("includeDate").checked = fields().Date.visible;
  $("dateOptions").hidden = !fields().Date.visible;
  $("eventDate").value = layout.event_date || todayISO();
  $("placementOptions").hidden = field() !== "Placement";
  $("numberOnly").checked = fields().Placement.number_only;
  draw();
}

function point(event) {
  return new DOMPoint(event.clientX, event.clientY)
    .matrixTransform($("sheet").getScreenCTM().inverse());
}

function startDrag(event, name) {
  if (event.button !== 0 || drag) return;
  $("field").value = name;
  controls();
  const p = point(event);
  const f = fields()[name];
  drag = {id: event.pointerId, dx: f.x - p.x, dy: f.y - p.y};
  $("sheet").setPointerCapture(event.pointerId);
  event.preventDefault();
}

$("sheet").onpointermove = event => {
  if (!drag || event.pointerId !== drag.id) return;
  const p = point(event);
  const clamp = (n, max) => Math.min(max, Math.max(0, Math.round(n * 100) / 100));
  const f = fields()[field()];
  f.x = clamp(p.x + drag.dx, layout.page.width_mm);
  f.y = clamp(p.y + drag.dy, layout.page.height_mm);
  controls();
  markEdited();
};
$("sheet").onlostpointercapture = () => { drag = null; };

for (const key of ["x", "y", "size"]) {
  $(key).required = true;
  $(key).oninput = () => {
    if ($(key).checkValidity()) {
      fields()[field()][key] = $(key).valueAsNumber;
      draw();
      markEdited();
    }
  };
  $(key).onchange = () => {
    if (!$(key).checkValidity()) {
      $(key).reportValidity();
      $(key).value = fields()[field()][key];
    }
  };
}
for (const key of ["align", "visible"]) {
  $(key).onchange = () => {
    fields()[field()][key] = key === "visible" ? $(key).checked : $(key).value;
    draw();
    markEdited();
  };
}
$("includeDate").onchange = () => {
  const enabled = $("includeDate").checked;
  for (const settings of Object.values(layout.presets)) settings.Date.visible = enabled;
  if (enabled) $("field").value = "Date";
  controls();
  markEdited();
};
$("eventDate").onchange = () => {
  if (!$("eventDate").validity.valid) {
    $("eventDate").reportValidity();
    controls();
    return;
  }
  layout.event_date = $("eventDate").value || null;
  controls();
  markEdited();
};
$("today").onclick = () => {
  layout.event_date = null;
  controls();
  markEdited();
};
$("numberOnly").onchange = () => {
  fields().Placement.number_only = $("numberOnly").checked;
  draw();
  markEdited();
};
$("field").onchange = controls;
$("preset").onchange = controls;

async function submit(action) {
  if (!layout) return;
  const button = $(action);
  button.disabled = true;
  const payload = JSON.stringify({layout, preset: preset()});
  try {
    const res = await fetch("/" + action, {method: "POST",
      headers: {"Content-Type": "application/json", "X-Diploma-Editor": "1"}, body: payload});
    if (!res.ok) throw new Error(await res.text() || "Request failed");
    if (action === "save") {
      dirty = JSON.stringify(JSON.parse(payload).layout) !== JSON.stringify(layout);
      status(dirty ? "Unsaved changes" : "Both presets saved");
    } else {
      const link = document.createElement("a");
      link.href = URL.createObjectURL(await res.blob());
      link.download = "test-diploma.pdf";
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 60000);
      status(dirty ? "Test PDF ready · Unsaved changes" : "Test PDF ready");
    }
  } catch (err) { status(err.message); }
  finally { button.disabled = false; }
}
$("save").onclick = () => submit("save");
$("test").onclick = () => submit("test");
window.addEventListener("beforeunload", event => {
  if (dirty) { event.preventDefault(); event.returnValue = ""; }
});

async function openLayout() {
  const res = await fetch("/state");
  if (!res.ok) throw new Error("Could not read the layout.");
  const data = await res.json();
  layout = data.layout;
  sample = data.sample;
  const {width_mm: w, height_mm: h} = layout.page;
  $("sheet").setAttribute("viewBox", `0 0 ${w} ${h}`);
  $("sheet").style.maxWidth = `${74 * w / h}vh`;
  $("x").max = w;
  $("y").max = h;
  $("paper").textContent = `${Number(w.toFixed(2))} × ${Number(h.toFixed(2))} mm`;
  if (data.guide) {
    $("guide").setAttribute("href", "/guide.png");
    $("guide").setAttribute("width", w);
    $("guide").setAttribute("height", h);
  }
  $("guideNote").textContent = data.guide ? "Guide: diploma_template.pdf · Page 1" :
    "Blank guide. To use a template, place diploma_template.pdf beside main.py and restart.";
  for (const [name, value] of Object.entries(sample)) {
    $("field").add(new Option(name, name));
    const node = document.createElementNS(ns, "text");
    node.textContent = value;
    node.onpointerdown = e => startDrag(e, name);
    $("texts").append(node);
    nodes.set(name, node);
  }
  marker = document.createElementNS(ns, "circle");
  for (const [attr, value] of Object.entries({r: 0.85, fill: "#087765", "pointer-events": "none"}))
    marker.setAttribute(attr, value);
  $("sheet").append(marker);
  controls();
  showPrevious(data.outputs || []);
  $("generate").disabled = false;
  status("Layout ready");
}
openLayout().catch(err => status(err.message));

async function post(path, body) {
  const res = await fetch(path, {method: "POST", headers: {"X-Diploma-Editor": "1"}, body});
  if (!res.ok) throw new Error(await res.text() || "Request failed");
  return res;
}

$("templateFile").onchange = async () => {
  const file = $("templateFile").files[0];
  if (!file) return;
  const question = "Use this PDF as the project template?" +
    (dirty ? " Unsaved layout edits will be discarded." : "");
  if (window.confirm(question)) {
    $("templateFile").disabled = true;
    try {
      await post("/template", file);
      dirty = false;
      window.location.reload();
    } catch (err) { status(err.message); }
  }
  $("templateFile").value = "";
  $("templateFile").disabled = false;
};

function workbookData(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = () => reject(new Error("Could not read the selected workbook."));
    reader.readAsDataURL(file);
  });
}

$("generate").onclick = async () => {
  $("generate").disabled = true;
  $("resetHistory").disabled = true;
  $("downloads").replaceChildren();
  $("batchStatus").textContent = "Reading results and generating diplomas…";
  try {
    const file = $("workbook").files[0];
    const payload = {mode: $("mode").value, layout, workbook: file ? await workbookData(file) : null};
    const res = await post("/batch", JSON.stringify(payload));
    const {files, rows} = await res.json();
    const count = files.reduce((total, item) => total + item.count, 0);
    $("batchStatus").textContent = rows === 0 ? "No medalists found in this workbook." :
      `${rows} medalists in the workbook. ${count} new diplomas generated.`;
    for (const item of files) {
      $("downloads").append(pdfLinks(item.name, item.name + " (" + item.count + ")"));
    }
    if (files.length) {
      const state = await (await fetch("/state")).json();
      showPrevious(state.outputs);
    }
  } catch (err) { $("batchStatus").textContent = err.message; }
  finally { $("generate").disabled = false; $("resetHistory").disabled = false; }
};

$("resetHistory").onclick = async () => {
  if (!window.confirm("Clear all tracked categories? The next export can generate those diplomas again.")) return;
  try {
    const res = await post("/reset-history", "{}");
    $("batchStatus").textContent = await res.text();
  } catch (err) { $("batchStatus").textContent = err.message; }
};

function pdfLinks(name, label) {
  const line = document.createElement("p");
  line.append(label);
  const open = document.createElement("a");
  open.href = "/output/" + name;
  open.target = "_blank";
  open.rel = "noopener";
  open.textContent = "Open / print";
  const download = document.createElement("a");
  download.href = open.href;
  download.download = name;
  download.textContent = "Download PDF";
  line.append(open, download);
  return line;
}

function showPrevious(names) {
  $("previous").replaceChildren(...names.map(name => pdfLinks(name, name)));
  if (!names.length) $("previous").textContent = "No PDFs generated yet.";
}

$("quit").onclick = async () => {
  if (dirty && !window.confirm("Quit Diploma Generator and discard unsaved layout edits?")) return;
  try {
    const result = await post("/quit", "{}");
    dirty = false;
    const message = document.createElement("h1");
    message.textContent = await result.text();
    document.body.replaceChildren(message);
  } catch (err) { status(err.message); }
};
