"use strict";

const $ = id => document.getElementById(id);
const original = JSON.parse($("fixture").textContent);
const cues = structuredClone(original);
const slots = [0, 1, 0]; // The fixture has fixed timestamps.
const segmenter = new Intl.Segmenter("ja", {granularity: "grapheme"});
const clamp = (n, lo, hi) => Math.max(lo, Math.min(n, hi));
const smooth = n => {
  const t = clamp(n, 0, 1);
  return t*t*(3 - 2*t);
};
let current = 0;

function advance(text) {
  let em = 0;
  for (const c of text) {
    if (/[\p{Mn}\p{Me}\p{Cf}]/u.test(c)) continue;
    const wide = /[\u1100-\u115f\u2329\u232a\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe10-\ufe19\ufe30-\ufe6f\uff01-\uff60\uffe0-\uffe6\u{1b000}-\u{1b2ff}\u{1f300}-\u{1faff}\u{20000}-\u{3fffd}]/u;
    em += wide.test(c) ? 1 : /\s/u.test(c) ? .51 : .6;
  }
  return em;
}

function metrics(cue, index) {
  const prefix = "第 " + (index + 1) + " 句";
  const sub = cue.translation;
  const units = cue.units;
  if (!units.length || !sub.trim() ||
      units.some(u => !u.trim() || !advance(u)) || !advance(sub) ||
      /[\p{Cc}\p{Cs}\p{Zl}\p{Zp}\ufffe\uffff]/u.test(units.join("") + sub))
    throw Error(prefix + "需要两行有效文字。");
  const widths = units.map(advance);
  const size = Math.min(110, (1560 - (units.length - 1)*cue.track)/widths.reduce((a,b) => a+b));
  const subSize = Math.min(45, 1560/advance(sub));
  if (Math.min(size, subSize) < 23) throw Error(prefix + "太长，请缩短文字或减小字距。");
  if ((units.length - 1)*cue.step_ms >= cue.end_ms - cue.start_ms)
    throw Error(prefix + "末字来不及入场，请缩短逐字间隔。");
  return {size, subSize, widths: widths.map(w => w*size)};
}

// Mirrors titlekit.pose. The layout contains no playback loop.
function pose(text, x, y, width, size, age, duration, delay, hit, motion, slot) {
  const short = duration < 2800;
  const enter = short ? 290 : 570;
  const u = smooth((age-delay)/enter);
  const rem = 1-u;
  let [dx, dy, angle, k] = {
    glide: [.28, .08, 0, 1],
    rise: [-.31, .42, 7, 1],
    script: [-.13, .07, -5, 1],
    pulse: [0, 0, 8, .56 + .44*u + .09*Math.sin(Math.PI*u)],
    sub: [.28, 0, 0, 1]
  }[motion];
  x += dx*size*rem;
  y += dy*size*rem;
  angle *= rem;
  const left = duration-age;
  const release = smooth(1-left/Math.min(540, duration*.19));
  if (motion === "script") { x += 22*release; y -= 12*release; }
  if (motion === "pulse") k *= 1 + .04*release;
  if (hit != null && hit > delay+200) {
    const pulse = smooth((age-hit+200)/240)*smooth((hit+620-age)/580);
    k += .038*pulse;
    y -= .035*size*pulse;
  }
  const alpha = smooth((age-delay)/(.63*enter))*smooth(left/(short ? 147 : 345));
  const c = Math.abs(Math.cos(angle*Math.PI/180)), s = Math.abs(Math.sin(angle*Math.PI/180));
  const ex = (c*width+s*size)/2, ey = (s*width+c*size)/2;
  k = Math.min(k, 956/ex, 266/ey);
  x = clamp(x, 4+ex*k, 1916-ex*k);
  y = clamp(y, 544+ey*k, 1076-ey*k)-slot*540;
  return {text, x, y, width: width*k, size: size*k, angle, alpha};
}

function layout(at) {
  const result = [];
  cues.forEach((cue, i) => {
    const {widths, size, subSize} = metrics(cue, i);
    if (at < cue.start_ms || at >= cue.end_ms) return;
    const age = at-cue.start_ms;
    const duration = cue.end_ms-cue.start_ms;
    const span = widths.reduce((a,b) => a+b)+(widths.length-1)*cue.track;
    let cursor = -span/2;
    cue.units.forEach((unit,j) => {
      const x = cursor+widths[j]/2;
      const y = 777 + cue.arc*((2*x/span)**2-1);
      result.push(pose(unit, 960+x, y, widths[j], size, age, duration, j*cue.step_ms,
                       cue.hits_ms?.[j], cue.motion, slots[i]));
      cursor += widths[j]+cue.track;
    });
    result.push(pose(cue.translation, 960, 968, advance(cue.translation)*subSize, subSize,
                     age, duration, Math.min(220, Math.floor(duration/5)), null, "sub", slots[i]));
  });
  return result;
}

function makeSvg(objects, luma) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 1920 1080");
  const gray = Math.round(255*(.07+.93*(1-smooth((luma-.4)/.11))));
  for (const o of objects) {
    const node = document.createElementNS(ns, "text");
    const attrs = {
      transform: "translate("+o.x.toFixed(4)+" "+o.y.toFixed(4)+") rotate("+o.angle.toFixed(4)+")",
      "font-size": o.size.toFixed(4), "font-family": "sans-serif", "text-anchor": "middle",
      "dominant-baseline": "central", textLength: o.width.toFixed(4), lengthAdjust: "spacingAndGlyphs",
      fill: "rgb("+[gray,gray,gray].join(",")+")", opacity: o.alpha.toFixed(6)
    };
    for (const [key,val] of Object.entries(attrs)) node.setAttribute(key, val);
    node.setAttributeNS("http://www.w3.org/XML/1998/namespace", "xml:space", "preserve");
    node.textContent = o.text;
    svg.append(node);
  }
  return svg;
}

function draw() {
  const at = +$("time").value;
  const luma = +$("light").value/100;
  const bg = Math.round(255*luma);
  $("stage").style.backgroundColor = "rgb("+[bg,bg,bg].join(",")+")";
  $("level").textContent = $("light").value+"%";
  $("clock").value = at;
  document.querySelector(".lanes").style.setProperty("--cursor", (at/70)+"%");
  for (const name of ["track", "arc", "step"])
    $(name+"Value").textContent = $(name).value + (name === "step" ? " ms" : " px");
  cues.forEach((cue,i) => {
    $("lane"+i).textContent = "0"+(i+1)+"  "+cue.units.join("");
  });
  try {
    const objects = layout(at);
    $("stage").replaceChildren(makeSvg(objects, luma));
    $("count").textContent = "1920 × 1080  /  "+objects.length+" 个对象";
    $("json").disabled = false;
    $("save").disabled = !objects.some(o => o.alpha > 0);
    const cue = cues[current];
    $("note").className = "";
    $("note").textContent = (at < cue.start_ms || at >= cue.end_ms)
      ? "当前时刻在本句之外。点击上方编号可回到本句。"
      : "按字排版，空格附在相邻字上。拖动时间可查看入场与重音。";
  } catch (err) {
    $("stage").replaceChildren();
    $("count").textContent = "检查句段";
    $("json").disabled = $("save").disabled = true;
    $("note").className = "error";
    $("note").textContent = err.message;
  }
}

function select(i, seek=true) {
  current = i;
  const cue = cues[i];
  $("span").textContent = cue.start_ms+" – "+cue.end_ms+" ms";
  $("primary").value = cue.units.join("");
  $("sub").value = cue.translation;
  $("motion").value = cue.motion;
  $("track").value = cue.track ??= 8;
  $("arc").value = cue.arc ??= 0;
  $("step").value = cue.step_ms ??= 65;
  for (const n of ["lane","tab"])
    cues.forEach((_,j) => $(n+j).setAttribute("aria-pressed", String(i === j)));
  if (seek) $("time").value = cue.start_ms+800;
  draw();
}

function edit() {
  const cue = cues[current];
  const source = original[current];
  const text = $("primary").value;
  if (text === source.units.join("")) {
    cue.units = source.units.slice();
  } else {
    let pending = "";
    cue.units = [];
    for (const {segment} of segmenter.segment(text)) {
      if (!segment.trim()) pending += segment;
      else { cue.units.push(pending+segment); pending = ""; }
    }
    if (pending && cue.units.length) cue.units[cue.units.length-1] += pending;
  }
  if (source.hits_ms) cue.hits_ms = cue.units.map((_, i) => source.hits_ms[i] ?? null);
  cue.translation = $("sub").value;
  cue.motion = $("motion").value;
  cue.track = +$("track").value;
  cue.arc = +$("arc").value;
  cue.step_ms = +$("step").value;
  draw();
}

function download(text, type, name) {
  const url = URL.createObjectURL(new Blob([text], {type}));
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

cues.forEach((cue,i) => {
  cue.step_ms ??= 65;
  cue.track ??= 8;
  cue.arc ??= 0;
  for (const part of ["tab","lane"]) {
    const button = document.createElement("button");
    button.id = part+i;
    button.type = "button";
    button.textContent = "0"+(i+1);
    button.setAttribute("aria-label", "编辑第 "+(i+1)+" 句");
    button.onclick = () => select(i);
    if (part === "lane") {
      button.style.left = cue.start_ms/70+"%";
      button.style.width = (cue.end_ms-cue.start_ms)/70+"%";
      $(slots[i] ? "upper" : "lower").append(button);
    } else $("tabs").append(button);
  }
});
for (const id of ["primary","sub","motion","track","arc","step"]) $(id).oninput = edit;
$("time").oninput = $("light").oninput = draw;
$("clock").onchange = () => { $("time").value = $("clock").value; draw(); };
$("day").onclick = () => { $("light").value = 100; draw(); };
$("night").onclick = () => { $("light").value = 0; draw(); };
$("reset").onclick = () => { cues[current] = structuredClone(original[current]); select(current, false); };
$("json").onclick = () => download(JSON.stringify(cues,null,2), "application/json", "titles.json");
$("save").onclick = () => download(new XMLSerializer().serializeToString($("stage").firstChild),
                                    "image/svg+xml", "titles-"+$("time").value+".svg");
select(0, false);
