"use strict";
(() => {
  const data = window.SNOW_DATA;
  const $ = id => document.getElementById(id);
  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text != null) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  }
  let hide;
  async function copy(value, result) {
    try {
      await navigator.clipboard.writeText(value);
      clearTimeout(hide);
      $("toast").textContent = result;
      hide = setTimeout(() => { $("toast").textContent = ""; }, 2700);
    } catch {
      $("plain").value = value;
      $("manual").showModal();
      $("plain").focus();
      $("plain").select();
    }
  }
  $("close").onclick = () => $("manual").close();
  const choice = {powder: "本片复刻提示词", prompt: "同风格原创提示词", credits: "完整致谢文本"};
  function pick(key) {
    for (const k of ["powder", "prompt"]) {
      $("pick-" + k).setAttribute("aria-pressed", String(k === key));
      $("about-" + k).hidden = k !== key;
    }
    const preview = $("brief");
    preview.textContent = data[key];
    preview.setAttribute("aria-label", choice[key]);
    preview.scrollTop = 0;
  }
  $("pick-powder").onclick = () => pick("powder");
  $("pick-prompt").onclick = () => pick("prompt");
  pick("powder");
  for (const button of document.querySelectorAll("[data-copy]")) {
    const key = button.dataset.copy;
    button.onclick = () => {
      if (key !== "credits") pick(key);
      copy(data[key], "已复制" + choice[key]);
    };
  }
  // file: pages can open adjacent text files in the active tab instead of saving them.
  // Retain real links for readers without scripts and export the same UTF-8 bytes locally.
  const downloads = new Map([
    ["PROMPT-POWDER-SNOW.zh-CN.txt", data.powder], ["PROMPT.zh-CN.txt", data.prompt],
    ["examples/powder-snow-cuts.csv", data.cutsCsv], ["examples/shots.csv", data.shotsCsv]
  ]);
  for (const link of document.querySelectorAll("a[download]")) {
    const path = link.getAttribute("href");
    if (!downloads.has(path)) continue;
    link.addEventListener("click", e => {
      if (e.metaKey || e.ctrlKey || e.altKey || e.shiftKey) return;
      e.preventDefault();
      const type = (path.endsWith(".csv") ? "text/csv" : "text/plain") + ";charset=utf-8";
      const url = URL.createObjectURL(new Blob([downloads.get(path)], {type}));
      const save = node("a");
      save.href = url;
      save.download = path.split("/").pop();
      document.body.append(save);
      save.click();
      save.remove();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    });
  }
  const tools = [
    ["model", "FORM", "静态人台", "用水平截面检查下颌与鼻尖的变化。另有体素重建、四边形控制网与手足示例。", "python snow.py check blender"],
    ["motion", "MOTION", "动作与重心", "重定向到目标骨架，求解肘膝弯曲，核对脚底支撑点在落地时有没有滑动。", "python snow.py check motion"],
    ["stage", "STAGE", "剧场与机位", "生成剧场和六臂雪晶，查看 30 个机位、灯光、手部跟随与独立的骨架组件。", "python snow.py check stage"],
    ["titles", "TYPE", "双语动字", "编辑每个词的入场节奏和弧高，切换底色，导出 JSON、SRT、SVG 或透明字轨。", "python snow.py check base"],
    ["tracks", "TRACKS", "画面、字幕与声音", "让三轨独立修改。先找出准确切点，再替换受影响的区间，验证原声和其余画面。", "python snow.py check tracks"],
    ["foley", "FOLEY", "桌面拟音", "从振荡器与噪声合成铅笔、翻页、按键和放映机。每个声音都有自己的起音点。", "python snow.py check foley"]
  ];
  tools.forEach(([id, english, title, intro, cmd], i) => {
    const card = node("article", null, "card");
    const head = node("div", null, "card-top");
    head.append(node("b", "0" + (i + 1)), node("small", english));
    const link = node("a", "查看说明 ↗");
    link.href = "kits/" + id + "/README.md";
    link.setAttribute("aria-label", title + "说明");
    const run = node("button", "复制检查命令");
    run.type = "button";
    run.title = cmd;
    run.setAttribute("aria-label", "复制" + title + "检查命令");
    run.onclick = () => copy(cmd, "已复制 " + cmd);
    const actions = node("div", null, "card-bottom");
    actions.append(link, run);
    card.append(head, node("h3", title), node("p", intro), actions);
    $("cards").append(card);
  });
  const panels = [["重心", "weight"], ["视线", "gaze"], ["道具与接触", "contact"], ["摄影机", "camera"], ["转场", "transition"], ["构图帧", "boards"]];
  function shot(active) {
    Array.from($("shots").children).forEach((el, i) => el.setAttribute("aria-pressed", String(active === i)));
    const row = data.shots[active];
    const stack = node("dl");
    for (const [name, field] of panels) {
      const group = node("div");
      let value = row[field];
      if (field === "boards") {
        value = value.split("|").join("  /  ");
        if (row.cue_frame) value += "　·　" + row.sound + "在 " + row.cue_frame + " 帧";
      }
      group.append(node("dt", name), node("dd", value));
      stack.append(group);
    }
    $("shot").replaceChildren(node("h3", row.goal), stack);
  }
  data.shots.forEach((row, i) => {
    const step = node("button", row.shot);
    step.setAttribute("aria-label", "镜头 " + row.shot + " " + row.goal);
    step.append(node("small", row.start_frame + "–" + (Number(row.end_exclusive) - 1)));
    step.onclick = () => shot(i);
    step.type = "button";
    $("shots").append(step);
  });
  shot(1);

  const labels = {contact:"道具接触",extras:"花絮工具",history:"早期方案",measurement:"形体检验",
    model:"身体建模",native:"原生计算",performance:"动作表演",post:"后期合成",projection:"镜头投影",
    scene:"场景叙事",shader:"着色器",sound:"声音分析",stage:"舞台搭建",typography:"文字与节拍"};
  const counts = {};
  const docs = data.files.map(([path, group, lines, symbols, imports]) => {
    counts[group] = (counts[group] || 0) + 1;
    const text = [path, group, labels[group], symbols, imports].join(" ").toLowerCase();
    return {path, group, lines, text, symbols};
  });
  Object.entries(labels).forEach(([key, name]) => {
    const item = node("option", name + "  ·  " + counts[key]);
    item.value = key;
    $("group").append(item);
  });
  let filtered = [], shown = 0;
  function showMore(focus) {
    const rows = document.createDocumentFragment();
    const first = shown;
    for (const {path, group, lines, symbols} of filtered.slice(first, first + 10)) {
      const row = node("li");
      const link = node("a", path);
      const rel = "sourcebook/" + path;
      link.href = rel.split("/").map(encodeURIComponent).join("/");
      link.target = "_blank";
      link.rel = "noopener";
      if (symbols) link.title = symbols.slice(0, 240);
      const action = node("button", "复制路径");
      action.type = "button";
      action.setAttribute("aria-label", "复制路径 " + path);
      action.onclick = () => copy(rel, "已复制项目相对路径");
      row.append(node("span", labels[group]), link, node("small", lines + " 行"), action);
      rows.append(row);
      shown++;
    }
    if (!filtered.length) rows.append(node("li", "没有找到匹配项。试试 hand、sole 或 shader。", "empty"));
    $("catalog").append(rows);
    $("nresults").textContent = "已显示 " + shown + " / " + filtered.length + " 项";
    $("more").hidden = shown >= filtered.length;
    if (focus && shown > first) $("catalog").children[first].querySelector("a").focus({preventScroll:true});
  }
  function search() {
    const words = $("query").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const current = $("group").value;
    filtered = docs.filter(d => (!current || d.group === current) && words.every(w => d.text.includes(w)));
    shown = 0;
    $("catalog").replaceChildren();
    showMore(false);
  }
  $("query").oninput = $("group").onchange = search;
  $("more").onclick = () => showMore(true);
  $("clear").onclick = () => {
    $("query").value = $("group").value = "";
    $("query").focus();
    search();
  };
  search();

  // Orthographic projection of the stage kit's six-arm mesh. Redraw only on user input or resize.
  const [verts, faces, shades] = data.crystal;
  const canvas = $("flake");
  const ctx = canvas.getContext("2d");
  let tilt = 0.24, drag, pending = false;
  function draw() {
    pending = false;
    const box = canvas.getBoundingClientRect();
    const ratio = Math.min(2, window.devicePixelRatio || 1);
    const w = Math.round(box.width * ratio), h = Math.round(box.height * ratio);
    if (!w || !h || !ctx) return;
    if (canvas.width !== w) canvas.width = w;
    if (canvas.height !== h) canvas.height = h;
    ctx.clearRect(0, 0, w, h);
    const rad = Number($("turn").value) * Math.PI / 180;
    const cs = Math.cos(rad), sn = Math.sin(rad), s = Math.sin(tilt), c = Math.cos(tilt);
    const scale = .421 * Math.min(w, h);
    const pts = [];
    for (let i = 0; i < verts.length; i += 3) {
      const x = cs*verts[i] - sn*verts[i+1], y = sn*verts[i] + cs*verts[i+1], z = verts[i+2];
      pts.push([w/2 + scale*x, h/2 + scale*(y*c - z*s), y*s+z*c]);
    }
    const tris = [];
    for (let i = 0; i < faces.length; i += 3) {
      const a = pts[faces[i]], b = pts[faces[i+1]], v = pts[faces[i+2]];
      const d = (b[0]-a[0])*(v[1]-a[1]) - (b[1]-a[1])*(v[0]-a[0]);
      if (d <= 0) continue;
      tris.push([a,b,v,a[2]+b[2]+v[2],shades[i/3]]);
    }
    tris.sort((a,b) => a[3]-b[3]);
    const artBounds = canvas.parentElement.parentElement.getBoundingClientRect();
    const center = (artBounds.top + artBounds.height/2 - box.top) * ratio;
    const seam = Math.tan(20*Math.PI/180);
    const x0 = w/2 + seam*center, x1 = w/2 + seam*(center - h);
    for (const light of [true, false]) {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(light ? 0 : w, 0);
      ctx.lineTo(x0, 0);ctx.lineTo(x1, h);ctx.lineTo(light ? 0 : w, h);
      ctx.closePath();ctx.clip();
      ctx.lineWidth = 0.62*ratio;
      ctx.lineJoin = "round";
      for (const [a,b,v,z,tint] of tris) {
        const level = Math.round(light ? 178+72*tint : 12+54*tint);
        ctx.fillStyle = ctx.strokeStyle = "rgb(" + level + "," + level + "," + (level + (light ? -2 : 1)) + ")";
        ctx.beginPath();
        ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.lineTo(v[0],v[1]);
        ctx.closePath();ctx.fill();ctx.stroke();
      }
      ctx.restore();
    }
  }
  function update() {
    $("deg").textContent = $("turn").value + "°";
    if (!pending) {
      pending = true;
      requestAnimationFrame(draw);
    }
  }
  $("turn").oninput = update;
  $("reset").onclick = () => { tilt = .24; $("turn").value = "18"; update(); };
  canvas.onpointerdown = e => {
    if (e.button !== 0 || !e.isPrimary) return;
    canvas.setPointerCapture(e.pointerId);
    drag = [e.clientX,e.clientY,Number($("turn").value),tilt];
  };
  canvas.onpointermove = e => {
    if (!drag || !canvas.hasPointerCapture(e.pointerId)) return;
    const rotation = drag[2]+(e.clientX-drag[0])*270/Math.max(canvas.clientWidth, 1);
    $("turn").value = Math.round((((rotation + 180)%360)+360)%360 - 180);
    tilt = Math.max(-1.35,Math.min(1.35,drag[3]+(e.clientY-drag[1])*.01));
    update();
  };
  canvas.onlostpointercapture = () => { drag = null; };
  window.addEventListener("resize",update);
  update();
})();
