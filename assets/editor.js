"use strict";
const $ = id => document.getElementById(id);
const ns = "http://www.w3.org/2000/svg";
const pointsPerMm = 72 / 25.4;
let layout, sample, drag, marker, dirty = false;
const nodes = new Map();
const fieldChecks = new Map();
const selected = new Set();
const heightLinks = () => layout.height_links[preset()];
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
    node.setAttribute("font-family", f.font);
    node.setAttribute("font-size", f.size / pointsPerMm);
    node.setAttribute("display", f.visible ? "inline" : "none");
    node.classList.toggle("selected", selected.has(name));
  }
  const f = fields()[field()];
  marker.setAttribute("cx", f.x);
  marker.setAttribute("cy", f.y);
  marker.setAttribute("display", f.visible ? "inline" : "none");
  drawResizeHandle(f.visible);
}

function drawResizeHandle(visible) {
  const box = $("resizeBox");
  const handle = $("resizeHandle");
  box.style.display = handle.style.display = visible ? "inline" : "none";
  if (!visible) return;
  const {x, y, width, height} = nodes.get(field()).getBBox();
  const {width_mm: pageWidth, height_mm: pageHeight} = layout.page;
  const handleSize = handle.width.baseVal.value;
  for (const [key, value] of Object.entries({x, y, width, height})) box.setAttribute(key, value);
  handle.setAttribute("x", Math.max(0, Math.min(pageWidth - handleSize, x + width - handleSize / 2)));
  handle.setAttribute("y", Math.max(0, Math.min(pageHeight - handleSize, y - handleSize / 2)));
}

function controls() {
  const f = fields()[field()];
  for (const key of ["x", "y", "size", "align", "font"]) $(key).value = f[key];
  $("visible").checked = f.visible;
  $("fieldVisibility").hidden = field() === "Date";
  $("includeDate").checked = fields().Date.visible;
  $("dateOptions").hidden = !fields().Date.visible;
  $("eventDate").value = layout.event_date || todayISO();
  $("placementOptions").hidden = field() !== "Placement";
  $("numberOnly").checked = fields().Placement.number_only;
  for (const [name, input] of fieldChecks) {
    input.checked = selected.has(name);
    input.disabled = input.checked && selected.size === 1;
  }
  $("linkHeight").disabled = selected.size < 2;
  $("unlinkHeight").disabled = !heightLinks().some(group => group.some(name => selected.has(name)));
  const linked = heightLinks().find(group => group.includes(field()));
  $("linkedFields").textContent = linked ? "Linked height: " + linked.join(", ") : "";
  draw();
}

function point(event) {
  return new DOMPoint(event.clientX, event.clientY)
    .matrixTransform($("sheet").getScreenCTM().inverse());
}

function selectOnly(name) {
  $("field").value = name;
  selected.clear();
  selected.add(name);
  controls();
}

function toggleSelection(name) {
  if (selected.has(name)) {
    if (selected.size === 1) return;
    selected.delete(name);
    if (field() === name) $("field").value = selected.values().next().value;
  } else {
    selected.add(name);
    $("field").value = name;
  }
  controls();
}

function positionsFor(axis) {
  const names = new Set(selected);
  if (axis === "y") {
    for (const group of heightLinks()) {
      if (group.some(name => selected.has(name))) group.forEach(name => names.add(name));
    }
  }
  return [...names].map(name => [name, fields()[name][axis]]);
}

function moveFields(axis, positions, delta) {
  const limit = layout.page[axis === "x" ? "width_mm" : "height_mm"];
  const values = positions.map(([, position]) => position);
  const shift = Math.min(limit - Math.max(...values), Math.max(-Math.min(...values), delta));
  for (const [name, position] of positions) {
    fields()[name][axis] = Math.min(limit, Math.max(0, position + shift));
  }
  return shift !== 0;
}

function startDrag(event, name) {
  if (event.button !== 0 || drag) return;
  event.preventDefault();
  if (event.shiftKey || event.ctrlKey || event.metaKey) {
    toggleSelection(name);
    return;
  }
  if (!selected.has(name)) selectOnly(name);
  else {
    $("field").value = name;
    controls();
  }
  drag = {
    id: event.pointerId, origin: point(event),
    x: positionsFor("x"), y: positionsFor("y"),
  };
  $("sheet").setPointerCapture(event.pointerId);
}

$("resizeHandle").onpointerdown = event => {
  if (event.button !== 0 || drag) return;
  event.preventDefault();
  const {x, y, width, height} = nodes.get(field()).getBBox();
  const active = fields()[field()];
  const corner = {x: x + width - active.x, y: y - active.y};
  const sizes = [...selected].map(name => [name, fields()[name].size]);
  drag = {id: event.pointerId, origin: point(event), corner, sizes};
  $("sheet").setPointerCapture(event.pointerId);
};

function resizeFields(gesture, point) {
  const {origin, corner, sizes} = gesture;
  const lengthSquared = corner.x ** 2 + corner.y ** 2;
  if (!lengthSquared) return;
  const projected = ((point.x - origin.x) * corner.x + (point.y - origin.y) * corner.y) / lengthSquared;
  const values = sizes.map(([, size]) => size);
  const factor = Math.min(1000 / Math.max(...values), Math.max(0.01 / Math.min(...values), 1 + projected));
  let changed = false;
  for (const [name, initial] of sizes) {
    const size = Math.max(0.01, Math.min(1000, Math.round(initial * factor * 100) / 100));
    changed ||= fields()[name].size !== size;
    fields()[name].size = size;
  }
  $("size").value = fields()[field()].size;
  draw();
  if (changed) markEdited();
}

$("sheet").onpointermove = event => {
  if (!drag || event.pointerId !== drag.id) return;
  const p = point(event);
  if (drag.sizes) {
    resizeFields(drag, p);
    return;
  }
  const round = value => Math.round(value * 100) / 100;
  const movedX = moveFields("x", drag.x, round(p.x - drag.origin.x));
  const movedY = moveFields("y", drag.y, round(p.y - drag.origin.y));
  controls();
  if (movedX || movedY) markEdited();
};
$("sheet").onlostpointercapture = () => { drag = null; };

$("linkHeight").onclick = () => {
  const linked = new Set(selected);
  const otherGroups = heightLinks().filter(group => {
    if (!group.some(name => selected.has(name))) return true;
    group.forEach(name => linked.add(name));
    return false;
  });
  const y = fields()[field()].y;
  for (const name of linked) fields()[name].y = y;
  layout.height_links[preset()] = [...otherGroups, [...linked]];
  controls();
  markEdited();
};

$("unlinkHeight").onclick = () => {
  layout.height_links[preset()] = heightLinks()
    .map(group => group.filter(name => !selected.has(name)))
    .filter(group => group.length > 1);
  controls();
  markEdited();
};

for (const key of ["x", "y", "size"]) {
  $(key).required = true;
  $(key).oninput = () => {
    if ($(key).checkValidity()) {
      const value = $(key).valueAsNumber;
      if (key === "size") {
        for (const name of selected) fields()[name].size = value;
      } else {
        moveFields(key, positionsFor(key), value - fields()[field()][key]);
      }
      draw();
      markEdited();
    }
  };
  $(key).onchange = () => {
    if (!$(key).checkValidity()) {
      $(key).reportValidity();
    }
    $(key).value = fields()[field()][key];
  };
}
for (const key of ["align", "visible", "font"]) {
  $(key).onchange = () => {
    for (const name of selected) {
      if (key === "visible" && name === "Date") continue;
      fields()[name][key] = key === "visible" ? $(key).checked : $(key).value;
    }
    draw();
    markEdited();
  };
}
$("includeDate").onchange = () => {
  const enabled = $("includeDate").checked;
  for (const settings of Object.values(layout.presets)) settings.Date.visible = enabled;
  if (enabled) selectOnly("Date");
  else controls();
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
$("field").onchange = () => selectOnly(field());
$("preset").onchange = () => selectOnly(field());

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
  for (const [key, label] of Object.entries(data.fonts)) {
    $("font").add(new Option(label, key));
    document.fonts.add(new FontFace(key, `url(/fonts/${key}.ttf)`));
  }
  document.fonts.addEventListener("loadingdone", draw);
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
    const label = document.createElement("label");
    label.className = "check";
    const input = document.createElement("input");
    input.type = "checkbox";
    input.onchange = () => toggleSelection(name);
    label.append(input, document.createTextNode(name));
    $("fieldChecks").append(label);
    fieldChecks.set(name, input);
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
  selectOnly(field());
  showPrevious(data.outputs || []);
  status("Layout ready");
  await refreshWorkbook();
}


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

let workbookVersion = 0;
let exporting = false;

function categoryInputs() {
  return [...$("categoryChecks").querySelectorAll("input")];
}

function updateGenerateButton() {
  $("generate").disabled = exporting || !categoryInputs().some(input => input.checked);
}

async function refreshWorkbook() {
  if (!layout) return;
  const version = ++workbookVersion;
  $("categoryChecks").replaceChildren();
  $("categoryPicker").hidden = true;
  updateGenerateButton();
  $("workbookStatus").textContent = "Reading workbook…";
  try {
    const file = $("workbook").files[0];
    const workbook = file ? await workbookData(file) : null;
    const response = await post("/workbook/preview", JSON.stringify({workbook, mode: $("mode").value}));
    const {categories, rows} = await response.json();
    if (version !== workbookVersion) return;
    for (const {age, weight, count, printed} of categories) {
      const label = document.createElement("label");
      label.className = "check";
      const input = document.createElement("input");
      input.type = "checkbox";
      input.value = JSON.stringify([age, weight]);
      input.defaultChecked = !printed;
      label.append(input, document.createTextNode(
        `${age} · ${weight} (${count}) · ${printed ? "Printed" : "Pending"}`));
      $("categoryChecks").append(label);
    }
    $("categoryPicker").hidden = !categories.length;
    $("workbookStatus").textContent = rows ? `${rows} medalists in the workbook.` : "No medalists found.";
    updateGenerateButton();
  } catch (error) {
    if (version === workbookVersion) $("workbookStatus").textContent = error.message;
  }
}

$("workbook").onchange = $("mode").onchange = $("refreshWorkbook").onclick = refreshWorkbook;
$("categoryChecks").onchange = updateGenerateButton;
for (const [id, checked] of [
  ["selectNew", input => input.defaultChecked],
  ["selectAll", () => true],
  ["selectNone", () => false],
]) {
  $(id).onclick = () => {
    for (const input of categoryInputs()) input.checked = checked(input);
    updateGenerateButton();
  };
}

$("generate").onclick = async () => {
  const categories = categoryInputs().filter(input => input.checked).map(input => JSON.parse(input.value));
  if (exporting || !categories.length) return;
  exporting = true;
  updateGenerateButton();
  const controls = ["workbook", "mode", "categoryPicker", "refreshWorkbook", "resetHistory"];
  for (const id of controls) $(id).disabled = true;
  $("downloads").replaceChildren();
  $("batchStatus").textContent = "Reading results and generating diplomas…";
  try {
    const file = $("workbook").files[0];
    const payload = {mode: $("mode").value, layout, categories, workbook: file ? await workbookData(file) : null};
    const res = await post("/batch", JSON.stringify(payload));
    const {files, rows} = await res.json();
    const count = files.reduce((total, item) => total + item.count, 0);
    $("batchStatus").textContent = rows === 0 ? "No medalists found in this workbook." :
      `${rows} medalists in the workbook. ${count} diplomas generated.`;
    for (const item of files) {
      $("downloads").append(pdfLinks(item.name, item.name + " (" + item.count + ")"));
    }
    if (files.length) {
      const state = await (await fetch("/state")).json();
      showPrevious(state.outputs);
    }
    await refreshWorkbook();
  } catch (err) { $("batchStatus").textContent = err.message; }
  finally {
    exporting = false;
    for (const id of controls) $(id).disabled = false;
    updateGenerateButton();
  }
};

$("resetHistory").onclick = async () => {
  if (!window.confirm("Clear all tracked categories? The next export can generate those diplomas again.")) return;
  try {
    const res = await post("/reset-history", "{}");
    $("batchStatus").textContent = await res.text();
    await refreshWorkbook();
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

openLayout().catch(err => status(err.message));
