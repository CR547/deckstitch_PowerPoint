"use strict";
const $ = (id) => document.getElementById(id);
const all = (selector) => Array.from(document.querySelectorAll(selector));
const icons = {
  down: "m6 9 6 6 6-6",
  left: "m15 6-6 6 6 6",
  right: "m9 6 6 6-6 6",
  download: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  upload: "M12 16V3m-5 5 5-5 5 5M4 14v6h16v-6",
  play: "M6 4 20 12 6 20Z",
  add: "M12 5v14M5 12h14",
  close: "m6 6 12 12M6 18 18 6",
  grid: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
  undo: "M4 10h10a5 5 0 0 1 0 10h-4M9 5l-5 5 5 5",
  redo: "M20 10H10a5 5 0 0 0 0 10h4M15 5l5 5-5 5",
  copy: "M9 8h11v13H9zM15 8V3H4v13h5",
  trash: "M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7",
  expand: "M4 10V4h6m4 0h6v6M4 14v6h6m4 0h6v-6",
  notes: "M4 4h16v12l-5 5H4zM8 9h8M8 13h5m2 8v-5h5",
  check: "m5 12 5 5 9-10",
};
function icon(name) {
  return (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
    icons[name] +
    '"/></svg>'
  );
}
all("[data-icon]").forEach((el) => (el.innerHTML = icon(el.dataset.icon)));
const kinds = { cover: "封面", list: "列表", text: "正文", quote: "引语", bars: "条形图" };
const roles = { paper: "纸张", ink: "文字", accent: "强调", sea: "辅助" };
const form = "deckstitch/1";
const fresh = (source) => ({ source, notes: "", comment: "", checked: false });
const clone = (value) => structuredClone(value);
const imagePattern = /^[ \t]*!\[([^\]]*)\]\((.+)\)[ \t]*$/m;
function projectCopy(value) {
  return {
    ...value,
    theme: { ...value.theme },
    pages: value.pages.map((page) => ({ ...page })),
    assets: { ...value.assets },
  };
}
function usedPhotos(project) {
  const keys = project.pages.map((page) => page.source.match(imagePattern)?.[2]?.trim()).filter(Boolean);
  return Object.fromEntries(
    keys.filter((key) => Object.hasOwn(project.assets || {}, key)).map((key) => [key, project.assets[key]]),
  );
}
function serialize(project, indent) {
  return JSON.stringify({ ...project, assets: usedPhotos(project) }, null, indent);
}
async function attachPhoto(file) {
  if (!file) return;
  const page = here();
  try {
    if (file.size > 16 * 1024 ** 2) throw new Error("请使用 16 MiB 以内的配图");
    if (/^\s*[-\u003e] /m.test(page.source)) throw new Error("请在封面或纯文字页添加配图");
    const response = await request("photo", file);
    const { uri } = await response.json();
    if (here() !== page) return toast("已切换页面，请在目标页重新选择图片");
    const current = page.source.match(imagePattern);
    const alt = current?.[1] || "配图";
    const name =
      "figure-" + crypto.randomUUID().slice(0, 8) + (uri.startsWith("data:image/png") ? ".png" : ".jpg");
    const marker = "![" + alt + "](" + name + ")";
    const source = current
      ? page.source.replace(imagePattern, () => marker)
      : page.source.trimEnd() + "\n" + marker;
    const next = projectCopy(doc);
    next.pages[pos].source = source;
    next.assets[name] = uri;
    if (serialize(next).length > 29 * 1024 ** 2) throw new Error("配图总量过大，请缩小后再试");
    checkpoint();
    page.source = source;
    page.checked = false;
    doc.assets = usedPhotos(next);
    $("source").value = source;
    schedule();
  } catch (err) {
    toast(err.message);
  } finally {
    $("photoInput").value = "";
  }
}
const number = (i) => String(i + 1).padStart(2, "0");
const here = () => doc.pages[pos];
const undo = [],
  redo = [];
let doc,
  initial,
  pos = 0,
  views = [],
  overview = false,
  defaultTheme,
  savePoint;
let notice,
  lastField = "",
  lastTime = 0,
  revision = 0,
  renderTimer,
  activeRender;
let activeFile,
  extraFaces = [],
  dragging = null,
  sampleId = 0;
function toast(text) {
  clearTimeout(notice);
  $("message").textContent = text;
  $("message").hidden = false;
  notice = setTimeout(() => {
    $("message").hidden = true;
  }, 3700);
}
async function request(url, body, signal) {
  const raw = body instanceof File;
  const response = await fetch("/api/" + url, {
    method: "POST",
    signal,
    headers: {
      "X-Deckstitch": "studio",
      "Content-Type": raw ? "application/octet-stream" : "application/json",
    },
    body: raw ? body : JSON.stringify(body),
  });
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    throw new Error(result.error || "本地服务暂时不可用");
  }
  return response;
}
function markdown(project = doc) {
  return (
    project.pages
      .map((page) => {
        const notes = page.notes
          .split(/\r?\n/)
          .filter((line) => line.trim())
          .map((line) => "??? " + line);
        return [page.source.trim(), ...notes].join("\n");
      })
      .join("\n\n---\n\n") + "\n"
  );
}
function payload(project = doc) {
  for (const [index, page] of project.pages.entries()) {
    if (/^\s*---\s*$/m.test(page.source))
      throw new Error("第 " + (index + 1) + " 页内不能再分页，请用「＋」添加页面");
    if (/^\s*\?\?\? /m.test(page.source))
      throw new Error("请将第 " + (index + 1) + " 页的备注写入下方演讲备注区");
  }
  return { source: markdown(project), theme: project.theme, assets: usedPhotos(project) };
}
function status() {
  $("undo").disabled = !undo.length;
  $("redo").disabled = !redo.length;
  const snapshot = serialize(doc);
  $("saved").textContent = snapshot === savePoint ? "已保存项目" : "未保存到文件";
  try {
    sessionStorage.setItem(form, snapshot);
    if (snapshot !== savePoint) $("saved").textContent = "已暂存于此标签页";
  } catch {
    try {
      sessionStorage.removeItem(form);
    } catch {}
    $("saved").textContent = snapshot === savePoint ? "已保存项目" : "请保存项目到文件";
  }
}
function checkpoint(field = "") {
  if (!field || field !== lastField || Date.now() - lastTime > 800) {
    undo.push({ doc: projectCopy(doc), pos });
    if (undo.length > 40) undo.shift();
  }
  lastField = field;
  lastTime = Date.now();
  redo.length = 0;
}
function travel(from, to) {
  if (!from.length) return;
  to.push({ doc: projectCopy(doc), pos });
  ({ doc, pos } = from.pop());
  lastField = "";
  restoreUI();
}
function editTheme(patch, field = "") {
  if (Object.entries(patch).every(([k, v]) => doc.theme[k] === v)) return;
  checkpoint(field);
  Object.assign(doc.theme, patch);
  doc.pages.forEach((page) => (page.checked = false));
  applyDesign();
  schedule();
}
function tab(key) {
  all("[data-tab]").forEach((el) => {
    const active = el.dataset.tab === key;
    el.setAttribute("aria-pressed", String(active));
    $(el.dataset.tab).hidden = !active;
  });
}
function drawReview() {
  const done = doc.pages.filter((page) => page.checked).length;
  $("progress").max = doc.pages.length;
  $("progress").value = done;
  $("progressText").textContent = done + " / " + doc.pages.length;
  $("pending").disabled = done === doc.pages.length;
  $("checked").checked = here().checked;
  $("commentList").replaceChildren();
  doc.pages.forEach((page, i) => {
    if (!page.comment.trim()) return;
    const btn = document.createElement("button");
    btn.textContent = number(i) + "   " + page.comment;
    btn.onclick = () => select(i);
    $("commentList").append(btn);
  });
}
function drawFilm() {
  const rail = $("film");
  const scroll = rail.scrollTop,
    left = rail.scrollLeft;
  rail.replaceChildren();
  $("grid").replaceChildren();
  doc.pages.forEach((page, i) => {
    const btn = document.createElement("button");
    btn.className = "thumb" + (i === pos ? " active" : "");
    btn.draggable = true;
    btn.setAttribute("aria-label", "第 " + (i + 1) + " 页 " + (views[i]?.title || ""));
    btn.setAttribute("aria-current", String(i === pos));
    const vector = views[i]?.svg || "";
    btn.innerHTML = '<span class="num">' + number(i) + '</span><span class="mini">' + vector + "</span>";
    if (page.checked || page.comment.trim()) {
      const flag = document.createElement("span");
      flag.className = page.checked ? "flag ok" : "flag";
      btn.append(flag);
    }
    btn.onclick = () => select(i);
    btn.ondragstart = (event) => {
      dragging = i;
      event.dataTransfer.setData("text/plain", String(i));
      event.dataTransfer.effectAllowed = "move";
    };
    btn.ondragover = (event) => {
      if (dragging === null) return;
      event.preventDefault();
      btn.classList.add("target");
    };
    btn.ondragleave = () => btn.classList.remove("target");
    btn.ondragend = () => {
      dragging = null;
      all(".target").forEach((el) => el.classList.remove("target"));
    };
    btn.ondrop = (event) => {
      event.preventDefault();
      btn.classList.remove("target");
      if (dragging === null || dragging === i) return;
      checkpoint();
      const [page] = doc.pages.splice(dragging, 1);
      doc.pages.splice(i, 0, page);
      pos = i;
      dragging = null;
      restoreUI();
    };
    rail.append(btn);
    if (overview) {
      const tile = document.createElement("button");
      tile.innerHTML = vector;
      if (pos === i) tile.className = "active";
      tile.onclick = () => select(i);
      $("grid").append(tile);
    }
  });
  rail.scrollTop = scroll;
  rail.scrollLeft = left;
}
function draw() {
  const last = doc.pages.length - 1;
  $("count").textContent = last + 1;
  $("position").value = $("playPosition").value = number(pos) + " / " + number(last);
  $("prev").disabled = $("back").disabled = pos === 0;
  $("next").disabled = $("forward").disabled = pos === last;
  $("remove").disabled = !last;
  $("add").disabled = $("duplicate").disabled = last >= 99;
  $("kind").textContent = kinds[views[pos]?.kind] || "";
  $("canvas").hidden = overview;
  $("grid").hidden = !overview;
  $("toggle").querySelector("span").textContent = overview ? "单页预览" : "页面总览";
  $("canvas").innerHTML = views[pos]?.svg || "";
  $("big").innerHTML = $("theater").open ? $("canvas").innerHTML : "";
  drawReview();
  drawFilm();
}
function select(index, scroll = true) {
  lastField = "";
  overview = false;
  pos = Math.min(doc.pages.length - 1, Math.max(0, index));
  $("source").value = here().source;
  $("discardPhoto").hidden = !imagePattern.test(here().source);
  $("notes").value = here().notes;
  $("comment").value = here().comment;
  draw();
  if (scroll && !$("theater").open) {
    document.querySelector(".thumb.active")?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }
}
function schedule(delay = 0) {
  $("discardPhoto").hidden = !imagePattern.test(here().source);
  status();
  $("error").hidden = true;
  $("play").disabled = $("expand").disabled = $("export").disabled = $("checked").disabled = true;
  const version = ++revision;
  clearTimeout(renderTimer);
  activeRender?.abort();
  drawReview();
  renderTimer = setTimeout(async () => {
    activeRender = new AbortController();
    try {
      const response = await request("preview", payload(), activeRender.signal);
      const data = await response.json();
      if (version !== revision) return;
      views = data;
      $("canvas").removeAttribute("aria-invalid");
      draw();
      $("play").disabled = $("expand").disabled = $("export").disabled = $("checked").disabled = false;
    } catch (err) {
      if (version !== revision) return;
      $("error").textContent = err.message;
      $("error").hidden = false;
      $("canvas").setAttribute("aria-invalid", "true");
    }
  }, delay);
}
function themeCard(style) {
  const { paper, ink, accent, sea, motif } = style;
  let art;
  if (motif === "coast") {
    art =
      '<circle cx="121" cy="38" r="23" fill="' +
      accent +
      '"/>' +
      '<path d="M0 68L50 70 94 55 118 58 160 39V90H0Z" fill="' +
      sea +
      '"/>' +
      '<path d="M0 77L65 73 130 82 160 67V90H0Z" fill="' +
      ink +
      '" opacity=".68"/>';
  } else {
    art =
      '<path d="M95 0H160V90H60L126 31Z" fill="' +
      sea +
      '"/>' +
      '<path d="M84 70L160 12V90H129Z" fill="' +
      accent +
      '"/>' +
      '<path d="M84 70L160 12 111 70Z" fill="' +
      paper +
      '" opacity=".35"/>';
  }
  return (
    '<svg viewBox="0 0 160 90" aria-hidden="true"><rect width="160" height="90" fill="' +
    paper +
    '"/>' +
    art +
    '<text x="15" y="48" font-family="Georgia, serif" font-size="37" font-weight="bold" fill="' +
    ink +
    '">Aa</text></svg>'
  );
}
function initDesign() {
  for (const [name, theme] of Object.entries(initial.styles)) {
    const btn = document.createElement("button");
    btn.dataset.preset = name;
    btn.innerHTML = themeCard(theme) + name + "<i>" + icon("check") + "</i>";
    btn.onclick = () => {
      defaultTheme = clone(theme);
      editTheme(theme);
    };
    $("themes").append(btn);
  }
  for (const [key, label] of Object.entries(roles)) {
    const swatch = document.createElement("label");
    const picker = document.createElement("input");
    picker.type = "color";
    picker.id = "role-" + key;
    picker.oninput = () => editTheme({ [key]: picker.value.toUpperCase() }, key);
    swatch.append(picker, label);
    $("colors").append(swatch);
  }
  all("[data-motif]").forEach((b) => (b.onclick = () => editTheme({ motif: b.dataset.motif })));
  $("reset").onclick = () =>
    editTheme(Object.fromEntries(Object.keys(roles).map((k) => [k, defaultTheme[k]])));
  $("font").onchange = (event) => editTheme({ font: event.target.value });
}
function applyDesign() {
  const style = doc.theme;
  for (const key of Object.keys(roles)) {
    const input = $("role-" + key);
    if (input.value.toUpperCase() !== style[key]) input.value = style[key];
    input.title = style[key];
  }
  const families = new Set([
    "Microsoft YaHei",
    "DengXian",
    "SimSun",
    "PingFang SC",
    "Noto Sans CJK SC",
    "Arial",
    "Georgia",
    ...extraFaces,
    style.font,
  ]);
  $("font").replaceChildren(...Array.from(families, (family) => new Option(family, family)));
  $("font").value = style.font;
  $("themeName").textContent = "自定义";
  all("[data-preset]").forEach((el) => {
    const preset = initial.styles[el.dataset.preset];
    const active = Object.keys(preset).every((k) => style[k] === preset[k]);
    el.setAttribute("aria-pressed", String(active));
    if (active) $("themeName").textContent = el.dataset.preset;
  });
  all("[data-motif]").forEach((el) =>
    el.setAttribute("aria-pressed", String(style.motif === el.dataset.motif)),
  );
}
function clearSample() {
  sampleId++;
  activeFile = null;
  extraFaces = [];
  $("refInput").value = "";
  $("refDetails").hidden = true;
  $("drop").hidden = false;
  $("drop").disabled = false;
  $("sample").disabled = false;
}
async function sample(file, page) {
  if (!file) return;
  if (file.size > 32 * 1024 * 1024) return toast("参考文件不能超过 32 MiB");
  const currentId = ++sampleId;
  $("sample").disabled = $("drop").disabled = true;
  try {
    const res = await request("reference?page=" + encodeURIComponent(page), file);
    const data = await res.json();
    if (currentId !== sampleId) return;
    activeFile = file;
    extraFaces = data.fonts;
    $("drop").hidden = true;
    $("refDetails").hidden = false;
    $("refName").textContent = file.name;
    $("refPicker").hidden = data.total === 1;
    $("refPage").max = data.total;
    $("refPage").value = data.page;
    $("total").textContent = "/ " + data.total;
    $("faces").textContent = data.fonts.length ? "参考字体 · " + data.fonts.join("、") : "";
    $("sampleColors").replaceChildren(
      ...data.colors.map((color) => {
        const el = document.createElement("span");
        el.style.background = color;
        el.title = color;
        return el;
      }),
    );
    editTheme(Object.fromEntries(Object.keys(roles).map((k) => [k, data.theme[k]])));
    toast("已按参考稿第 " + data.page + " 页调整配色");
  } catch (err) {
    if (currentId === sampleId) toast(err.message);
  } finally {
    if (currentId === sampleId) {
      $("sample").disabled = $("drop").disabled = false;
      $("refInput").value = "";
    }
  }
}
function restoreUI() {
  $("name").value = doc.name;
  applyDesign();
  views = [];
  select(pos, false);
  schedule();
}
function fileName() {
  return (
    doc.name
      .trim()
      .replace(/[<>:"/\\|?*\u0000-\u001F]/g, "_")
      .slice(0, 70) || "Deckstitch"
  );
}
function download(value, extension) {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    value instanceof Blob ? value : new Blob([value], { type: "text/plain;charset=utf-8" }),
  );
  link.download = fileName() + extension;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 30000);
}
function save() {
  download(serialize(doc, 2), ".deck.json");
  savePoint = serialize(doc);
  status();
}
async function output(type) {
  try {
    const version = revision;
    const res = await request(type, payload());
    const data = await res.blob();
    if (version !== revision) return toast("导出期间项目已更改，请重新导出。");
    download(data, "." + type);
  } catch (err) {
    toast(err.message);
  }
}
function notesReport() {
  const lines = ["# " + doc.name + " · 批注", ""];
  doc.pages.forEach((page, i) => {
    lines.push("- [" + (page.checked ? "x" : " ") + "] " + number(i) + " " + views[i].title);
    if (page.comment.trim()) lines.push("  " + page.comment.trim().replaceAll("\n", "\n  "));
  });
  download(lines.join("\n") + "\n", "-review.md");
}
function validFile(project) {
  return (
    project &&
    project.format === form &&
    typeof project.name === "string" &&
    project.theme &&
    Object.keys(initial.styles["海岸"]).every((key) => typeof project.theme[key] === "string") &&
    Array.isArray(project.pages) &&
    project.pages.length >= 1 &&
    project.pages.length <= 100 &&
    project.pages.every(
      (p) =>
        p &&
        ["source", "notes", "comment"].every((k) => typeof p[k] === "string") &&
        typeof p.checked === "boolean",
    )
  );
}
async function loadProject(project, saved = false) {
  if (!validFile(project)) throw new Error("无法识别这个项目，请选择 Deckstitch 项目文件");
  if (doc) {
    checkpoint();
    clearSample();
  }
  doc = projectCopy(project);
  pos = 0;
  defaultTheme = clone(doc.theme);
  savePoint = saved ? serialize(doc) : "";
  restoreUI();
}
function blank(name, pages, themeName) {
  return { format: form, name, pages, theme: initial.styles[themeName] };
}
function example() {
  return loadProject(blank("潮汐来信", initial.pages, "海岸"));
}
async function openFile(file) {
  if (!file) return;
  try {
    if (file.size > 32 * 1024 * 1024) throw new Error("项目文件或大纲过大");
    const text = await file.text();
    if (file.name.toLowerCase().endsWith(".json")) {
      await loadProject(JSON.parse(text), true);
    } else {
      const result = await request("parse", { source: text });
      const pages = await result.json();
      await loadProject(blank(file.name.replace(/\.[^.]*$/, ""), pages, "蓝图"));
    }
  } catch (err) {
    toast(err.message);
  } finally {
    $("openInput").value = "";
  }
}
function addPage(duplicate) {
  checkpoint();
  const page = duplicate
    ? { ...here(), comment: "", checked: false }
    : fresh("## 新的一页\n在这里写下正文。");
  doc.pages.splice(++pos, 0, page);
  restoreUI();
  tab("edit");
  $("source").focus({ preventScroll: true });
  if (!duplicate) $("source").setSelectionRange(3, 7);
  document.querySelector(".thumb.active")?.scrollIntoView({ block: "nearest" });
}
function textEdit(key, value) {
  checkpoint(key);
  if (key === "name") doc.name = value;
  else here()[key] = value;
  if (key === "source" || key === "notes") {
    here().checked = false;
    schedule(180);
  } else {
    status();
    drawReview();
    drawFilm();
  }
}
function play() {
  if ($("play").disabled) return;
  overview = false;
  $("theater").showModal();
  draw();
}
function closeMenus() {
  all("[data-menu]").forEach((btn) => {
    $(btn.dataset.menu).hidden = true;
    btn.setAttribute("aria-expanded", "false");
  });
}
function bind() {
  all("[data-menu]").forEach((btn) => {
    btn.onclick = (event) => {
      event.stopPropagation();
      const menu = $(btn.dataset.menu);
      const toggle = menu.hidden;
      closeMenus();
      menu.hidden = !toggle;
      btn.setAttribute("aria-expanded", String(toggle));
    };
  });
  document.addEventListener("click", closeMenus);
  $("create").onclick = () => {
    loadProject(blank("未命名演示", [fresh("# 新的标题\n在这里写下副标题。")], "蓝图"));
    tab("edit");
  };
  $("save").onclick = save;
  $("saveOutline").onclick = () => {
    if (Object.keys(usedPhotos(doc)).length) toast("Markdown 仅保留图片标记，保存项目可一并保留图片。");
    download(markdown(), ".md");
  };
  $("example").onclick = example;
  $("open").onclick = $("import").onclick = () => $("openInput").click();
  $("openInput").onchange = (e) => openFile(e.target.files[0]);
  $("pptx").onclick = () => output("pptx");
  $("html").onclick = () => output("html");
  $("report").onclick = notesReport;
  $("undo").onclick = () => travel(undo, redo);
  $("redo").onclick = () => travel(redo, undo);
  $("add").onclick = () => addPage(false);
  $("duplicate").onclick = () => addPage(true);
  $("remove").onclick = () => {
    checkpoint();
    doc.pages.splice(pos, 1);
    pos = Math.min(pos, doc.pages.length - 1);
    restoreUI();
  };
  $("prev").onclick = $("back").onclick = () => select(pos - 1);
  $("next").onclick = $("forward").onclick = () => select(pos + 1);
  $("toggle").onclick = () => {
    overview = !overview;
    draw();
  };
  $("play").onclick = $("expand").onclick = play;
  $("big").onclick = () => select(pos + 1);
  $("exitPlay").onclick = () => $("theater").close();
  $("fullscreen").hidden = !document.fullscreenEnabled;
  $("fullscreen").onclick = async () => {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  };
  $("theater").onclose = () => {
    if (document.fullscreenElement) document.exitFullscreen();
    $("big").replaceChildren();
  };
  all("[data-tab]").forEach((b) => (b.onclick = () => tab(b.dataset.tab)));
  $("canvas").ondblclick = () => {
    tab("edit");
    $("source").focus();
  };
  for (const key of ["name", "source", "notes", "comment"]) {
    $(key).oninput = (event) => textEdit(key, event.target.value);
  }
  all("[data-line]").forEach(
    (b) =>
      (b.onclick = () => {
        let text = here().source.trimEnd();
        if (!b.dataset.line.startsWith("@")) text = text.replace(/^# /, "## ");
        $("source").value = text + "\n" + b.dataset.line;
        textEdit("source", $("source").value);
        $("source").focus();
        $("source").setSelectionRange(text.length + 3, $("source").value.length);
      }),
  );
  $("checked").onchange = (event) => {
    checkpoint();
    here().checked = event.target.checked;
    status();
    drawReview();
    drawFilm();
  };
  $("pending").onclick = () => {
    for (let n = 1; n <= doc.pages.length; n++) {
      const i = (pos + n) % doc.pages.length;
      if (!doc.pages[i].checked) return select(i);
    }
  };
  $("photo").onclick = () => $("photoInput").click();
  $("photoInput").onchange = (event) => attachPhoto(event.target.files[0]);
  $("discardPhoto").onclick = () => {
    const content = here().source.replace(imagePattern, "").trim();
    $("source").value = content;
    textEdit("source", content);
  };
  $("drop").onclick = () => $("refInput").click();
  $("refInput").onchange = (event) => sample(event.target.files[0], 1);
  $("clearRef").onclick = () => {
    clearSample();
    applyDesign();
  };
  $("sample").onclick = () => sample(activeFile, $("refPage").value);
  $("drop").ondragover = (event) => {
    event.preventDefault();
    $("drop").classList.add("drag");
  };
  $("drop").ondragleave = () => $("drop").classList.remove("drag");
  $("drop").ondrop = (event) => {
    event.preventDefault();
    $("drop").classList.remove("drag");
    sample(event.dataTransfer.files[0], 1);
  };
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape") closeMenus();
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
      event.preventDefault();
      save();
      return;
    }
    if (event.target.closest("input,textarea,select") || event.altKey) return;
    if (event.ctrlKey || event.metaKey) {
      if (event.key.toLowerCase() === "z" && !$("theater").open) {
        event.preventDefault();
        event.shiftKey ? travel(redo, undo) : travel(undo, redo);
      }
      return;
    }
    if (event.key === "ArrowRight" || event.key === "PageDown") select(pos + 1);
    else if (event.key === "ArrowLeft" || event.key === "PageUp") select(pos - 1);
    else if (event.key === "Escape" && overview) select(pos);
    else return;
    event.preventDefault();
  });
}
async function start() {
  initial = await (await fetch("/api/start")).json();
  initDesign();
  bind();
  let stored;
  try {
    stored = JSON.parse(sessionStorage.getItem(form));
  } catch {}
  if (validFile(stored)) await loadProject(stored);
  else await example();
}
start().catch((error) => toast("无法启动编辑器 · " + error.message));
