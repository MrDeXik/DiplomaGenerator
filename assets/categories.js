"use strict";
(() => {
  const list = $("categoryList");
  const message = $("categoryStatus");
  const links = $("categoryFiles");
  let generation = 0;
  let busy = false;

  async function refresh() {
    const version = ++generation;
    try {
      const response = await fetch("/categories");
      if (!response.ok) throw new Error("Could not read the printed categories.");
      const categories = await response.json();
      if (version !== generation) return;
      list.replaceChildren();
      if (!categories.length) list.textContent = "No printed categories.";
      for (const category of categories) {
        const row = document.createElement("p");
        row.className = "actions";
        const title = document.createElement("strong");
        title.textContent = category.join(" · ");
        row.append(title);
        for (const [action, label] of [["recreate", "Recreate PDFs"], ["remove", "Remove from tracking"]]) {
          const button = document.createElement("button");
          button.textContent = label;
          button.onclick = () => apply(action, category);
          row.append(button);
        }
        list.append(row);
      }
    } catch (error) { message.textContent = error.message; }
  }

  async function apply(action, category) {
    if (busy) return;
    const label = category.join(" · ");
    if (action === "remove" && !window.confirm("Remove " + label + " from printed categories?")) return;
    busy = true;
    links.replaceChildren();
    message.textContent = action === "remove" ? "Removing category…" : "Generating category PDFs…";
    try {
      const payload = {category};
      if (action === "recreate") {
        if (!layout) throw new Error("Wait for the layout to load.");
        const file = $("workbook").files[0];
        Object.assign(payload, {layout, mode: $("mode").value, workbook: file ? await workbookData(file) : null});
      }
      const result = await post("/category/" + action, JSON.stringify(payload));
      if (action === "remove") {
        message.textContent = label + " removed from tracking.";
        await refreshWorkbook();
      } else {
        const {files} = await result.json();
        for (const item of files) {
          const row = document.createElement("p");
          const open = document.createElement("a");
          open.href = item.url;
          open.target = "_blank";
          open.rel = "noopener";
          open.textContent = "Open / print";
          const download = document.createElement("a");
          download.href = item.url;
          download.download = item.name;
          download.textContent = "Download";
          row.append(item.name + " (" + item.count + ") · ", open, " · ", download);
          links.append(row);
        }
        message.textContent = label + " recreated and saved in PDF history.";
      }
      await refresh();
    } catch (error) { message.textContent = error.message; }
    finally { busy = false; }
  }

  $("reloadCategories").onclick = refresh;
  document.querySelector('a[href="#categories"]').addEventListener("click", refresh);
  new MutationObserver(refresh).observe($("batchStatus"), {childList:true});
  refresh();
})();
