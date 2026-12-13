'use strict';
// Each edition owns a sparse set of local changes. Source cues stay immutable.
const $ = id => document.getElementById(id);
const editions = ['Live', 'TV', 'Live-UHD'];
const fields = ['ja', 'zh', 'accent', 'dx', 'dy', 'scale'];
const prefix = 'powdersnow:proof:1:';
const state = {edition: 'Live', project: null, cue: null, frame: 0, mode: 'mix',
  filter: 'all', visible: [], drafts: {}, invalid: null, storage: true, job: null};
const pad = n => String(n).padStart(2, '0');
function time(f, short = false) {
  const ms = Math.round(f * 1000 / (state.project?.fps || 60));
  return pad(Math.floor(ms / 60000)) + ':' + pad(Math.floor(ms / 1000) % 60)
    + (short ? '' : '.' + String(ms % 1000).padStart(3, '0'));
}
function read(key) {
  try {
    const text = localStorage.getItem(prefix + key);
    if (key.startsWith('drafts:')) state.disk = text;
    return JSON.parse(text);
  }
  catch { state.storage = false; return null; }
}
function save(key, data) {
  try {
    const text = JSON.stringify(data);
    localStorage.setItem(prefix + key, text);
    if (key.startsWith('drafts:')) state.disk = text;
  }
  catch { state.storage = false; }
}
function saved() {
  $('storage').classList.toggle('warn', !state.storage);
  $('storage').textContent = state.storage ? '本机自动保存' : '仅本页有效';
}
function press(id, value) {
  for (const button of $(id).querySelectorAll('[data-value]')) {
    button.setAttribute('aria-pressed', button.dataset.value === value);
  }
}
function group(id, callback) {
  $(id).addEventListener('click', e => {
    const b = e.target.closest('[data-value]');
    if (b && !b.disabled) callback(b.dataset.value);
  });
}
async function api(path, body, image = false) {
  const opts = {cache: 'no-store', signal: AbortSignal.timeout(60000)};
  if (body) Object.assign(opts, {method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify(body)});
  let response;
  try { response = await fetch('/api/' + path, opts); }
  catch (e) { throw Error(e.name === 'TimeoutError' ? '本机服务响应超时。' : '请检查校样室的本机服务。'); }
  if (image && response.ok && response.headers.get('content-type')?.startsWith('image/png')) {
    return response.blob();
  }
  const json = await response.json().catch(() => ({}));
  if (!response.ok || image || json.error) throw Error(json.error || '本机服务返回异常（' + response.status + '）。');
  return json;
}

function lyricRule(cue) {
  return cue.type === 'lyric' && ['slots','words'].includes(cue.lyricRule) ? cue.lyricRule : null;
}
function language(cue) { return lyricRule(cue) === 'words' ? '英文' : '日文'; }
function defaults(cue) {
  if (cue.type === 'lyric') return lyricRule(cue) ? {ja:cue.ja,zh:cue.zh} : {zh:cue.zh};
  return {ja:cue.ja, zh:cue.zh, accent:cue.accent || '', dx:0, dy:0, scale:1};
}
function value(cue) { return {...defaults(cue), ...state.drafts[cue.id]}; }
function differs(cue, data) {
  const initial = defaults(cue);
  return Object.keys(initial).some(k => data[k] !== initial[k]);
}
function restoreDrafts() {
  const stored = read('drafts:' + state.edition);
  state.drafts = {};
  if (!stored || typeof stored !== 'object') return;
  for (const cue of state.project.cues) {
    const row = stored[cue.id];
    if (!row || typeof row !== 'object') continue;
    const draft = defaults(cue);
    for (const k of Object.keys(draft)) {
      if (typeof row[k] === typeof draft[k] || row[k] === '') draft[k] = row[k];
    }
    if (differs(cue, draft)) state.drafts[cue.id] = draft;
  }
}
const glyphCount = s => [...s.replaceAll(' ','')].length;
const wordCount = s => s.split(' ').filter(Boolean).length;
function guide(cue) {
  const content = $('ja').value;
  if (lyricRule(cue) === 'words') return wordCount(content)+' / '+wordCount(cue.ja)+' 词 · 单空格';
  if (lyricRule(cue) === 'slots') return glyphCount(content)+' / '+glyphCount(cue.ja)+' 字 · 保留空格';
  if (cue.type === 'lyric') return '逐字动画 · 只读';
  return cue.vertical ? '竖排 · 用 | 分列' : '横排 · 用 | 分行';
}
function checkLyric(cue, text) {
  if (lyricRule(cue) === 'words') {
    const n = wordCount(cue.ja);
    if (text.length > 48 || !text.length || /[^A-Za-z '-]/.test(text)) return ['ja','英文限 1–48 个字符，仅可用字母、空格、撇号和连字符。'];
    const parts = text.split(' ');
    if (parts.length !== n || !parts.every(w => /^[A-Za-z]+(?:['-][A-Za-z]+)*$/.test(w))) {
      return ['ja','请保留 '+n+' 个英文单词，词间用一个空格。'];
    }
    return null;
  }
  if (/[^ 々〇、。「」『』…！？・〜\u3041-\u3096\u30A1-\u30FF\u3400-\u9FFF\uF900-\uFAFF]/u.test(text)) {
    return ['ja','请使用假名、汉字或日文标点，保留原空格。'];
  }
  const n = glyphCount(cue.ja);
  if (glyphCount(text) !== n) return ['ja','请保留 '+n+' 个字，空格不计入字数。'];
  const before = [...cue.ja], after = [...text];
  if (before.length !== after.length || before.some((c,i) => (c === ' ') !== (after[i] === ' '))) {
    return ['ja','请保留原文空格的位置和数量。'];
  }
  return null;
}
function validate(d,cue) {
  const len = s => [...s].length;
  const control = /[\p{Cc}\p{Cs}\p{Cf}\p{Zl}\p{Zp}]/u;
  if (!d.zh.trim() || control.test(d.zh) || len(d.zh) > 36) return ['zh', '中文需为单行，限 1–36 字。'];
  if (!('ja' in d)) return null;
  if (cue.type === 'lyric') return checkLyric(cue,d.ja);
  const parts = d.ja.split('|');
  if (parts.length > 4 || parts.some(p => !p.trim())) return ['ja', '日文最多分 4 段，分隔符两侧需要文字。'];
  if (len(parts.join('')) > 38 || control.test(d.ja)) return ['ja', '日文限 1–38 字，分行请用半角 | 。'];
  if (control.test(d.accent) || len(d.accent) > 10) return ['accent', '强调字最多 10 个，可留空。'];
  for (const [k, max, name] of [['dx', 600, '水平'], ['dy', 420, '垂直']]) {
    if (!Number.isInteger(d[k]) || Math.abs(d[k]) > max) return [k, name + '偏移应为 ±' + max + ' 以内的整数。'];
  }
  if (d.scale < .75 || d.scale > 1.2) return ['scale', '缩放范围为 75% – 120%。'];
  return null;
}
function examine() {
  state.invalid = null;
  for (const k of fields) $(k).removeAttribute('aria-invalid');
  for (const [id, d] of Object.entries(state.drafts)) {
    const error = validate(d,state.project.cues.find(c => c.id === id));
    if (error && (!state.invalid || state.cue.id === id)) state.invalid = {id, field:error[0], message:error[1]};
  }
  const issue = state.invalid;
  $('problem').hidden = !issue;
  if (issue) {
    const here = issue.id === state.cue.id;
    if (here) $(issue.field).setAttribute('aria-invalid', true);
    $('problem').textContent = issue.id + ' · ' + issue.message + (here ? '' : '  定位此句 ↗');
  }
  $('resetCue').disabled = !Object.hasOwn(state.drafts, state.cue.id);
  $('guide').textContent = guide(state.cue);
  $('length').textContent = [...$('zh').value].length + ' / 36';
  $('count').textContent = Object.keys(state.drafts).length;
  available();
}
function correct() {
  const issue = state.invalid;
  if (!issue) return;
  focusMode(false);
  if (issue.id !== state.cue.id) {
    $('search').value = '';
    state.filter = 'all';
    press('filters', state.filter);
    select(state.project.cues.find(c => c.id === issue.id));
  }
  $(issue.field).focus();
}
$('problem').onclick = correct;
function writeDraft() {
  if (!state.cue) return;
  const d = defaults(state.cue);
  for (const key of Object.keys(d)) {
    const input = $(key);
    d[key] = input.type !== 'number' || input.value === '' ? input.value
      : input.valueAsNumber / (key === 'scale' ? 100 : 1);
  }
  if (differs(state.cue, d)) state.drafts[state.cue.id] = d;
  else delete state.drafts[state.cue.id];
  save('drafts:' + state.edition, state.drafts);
  saved();
  list();
  examine();
  queueFrame(300);
}
for (const k of fields) {
  $(k).oninput = e => { if (!e.isComposing) writeDraft(); };
  $(k).oncompositionend = writeDraft;
}
$('resetCue').onclick = () => {
  delete state.drafts[state.cue.id];
  save('drafts:' + state.edition, state.drafts);
  select(state.cue, true);
};
function node(tag, className, text = '') {
  const el = document.createElement(tag);
  el.className = className;
  el.textContent = text;
  return el;
}
const normalized = s => String(s ?? '').normalize('NFKC').toLowerCase().replace(/[\s|]/g, '');
function list() {
  const q = normalized($('search').value);
  const frag = document.createDocumentFragment();
  state.visible = (state.project?.cues || []).filter(c => {
    const d = value(c);
    return (state.filter === 'all' || (state.filter === 'edited' ? !!state.drafts[c.id] : c.type === state.filter))
      && [c.id,c.ja,c.zh,c.speaker,d.zh,d.ja].some(s => normalized(s).includes(q));
  });
  for (const c of state.visible) {
    const d = value(c);
    const lyric = c.type === 'lyric';
    const row = node('button','row' + (lyric ? ' song' : '') + (state.drafts[c.id] ? ' edited' : ''));
    row.dataset.id = c.id;
    if (state.cue === c) row.setAttribute('aria-current','true');
    const meta = node('span','meta');
    meta.append(node('b','',c.id),node('span','',time(c.start)),node('span','who',lyric ? '歌词' : c.speaker || '对白'));
    const ja = node('span','original',(d.ja ?? c.ja).replaceAll('|',' '));
    ja.lang = lyricRule(c)==='words' ? 'en' : 'ja';
    row.title = ja.textContent + '\n' + d.zh;
    row.append(meta, ja, node('span','translation', d.zh));
    frag.append(row);
  }
  if (!state.visible.length) frag.append(node('p','empty',state.project ? '没有符合条件的字幕' : ''));
  $('cues').replaceChildren(frag);
  $('total').textContent = state.visible.length + ' 句';
}
function select(cue, keepFrame = false) {
  if (!cue) return;
  cancelDrag();
  state.cue = cue;
  if (!keepFrame) state.frame = Math.floor((cue.start + cue.end - 1) / 2);
  const lyric = cue.type === 'lyric';
  const d = value(cue);
  $('number').textContent = cue.id;
  $('person').textContent = lyric ? ('歌词' + (cue.speaker ? ' · ' + cue.speaker : '')) : (cue.speaker || '对白');
  $('inputs').disabled = false;
  $('editor').classList.toggle('lyric',lyric);
  $('ja').readOnly = lyric && !lyricRule(cue);
  $('sourceLanguage').textContent = language(cue);
  $('ja').lang = lyricRule(cue) === 'words' ? 'en' : 'ja';
  for (const key of fields) {
    const v = d[key] ?? cue[key] ?? '';
    $(key).value = key === 'scale' && v !== '' ? Number((v * 100).toFixed(2)) : v;
  }
  $('frame').min = cue.start;
  $('frame').max = cue.end - 1;
  $('in').textContent = time(cue.start);
  $('out').textContent = time(cue.end - 1);
  $('frame').disabled = !state.project.ready;
  save('cue:' + state.edition, cue.id);
  saved();
  list();
  $('cues').querySelector('[aria-current]')?.scrollIntoView({block:'nearest'});
  examine();
  position();
  queueFrame(0);
}
$('cues').onclick = e => {
  const item = e.target.closest('[data-id]');
  if (!item) return;
  closeBrowser();
  select(state.visible.find(c => c.id === item.dataset.id));
  if (e.detail === 0) $('cues').querySelector('[aria-current]')?.focus();
};
function filter() { list(); $('cues').scrollTop = 0; }
group('filters', f => { state.filter = f; press('filters',f); filter(); });
$('search').oninput = filter;
$('search').onkeydown = e => {
  if (e.key === 'Enter' && !e.isComposing && state.visible.length) {
    closeBrowser(); select(state.visible[0]); $('zh').focus();
  }
};

// Allow one renderer request at a time. Never relabel a late response as the requested frame.
let projectRevision = 0;
let frameRevision = 0;
let wanted = false, fetching = false, timer, pictureURL;
function clearPicture() {
  $('picture').hidden = true;
  $('picture').removeAttribute('src');
  if (pictureURL) URL.revokeObjectURL(pictureURL);
  pictureURL = null;
}
function notice(message, retry = null, busy = false) {
  $('notice').hidden = !message;
  $('notice').classList.toggle('busy', busy);
  $('noticeText').textContent = message;
  $('retry').hidden = !retry;
  $('retry').onclick = retry;
}
function available() {
  const off = !state.project?.ready || !state.cue;
  $('drafts').disabled = !state.cue;
  const canMove = !off && !state.invalid && state.cue.type === 'speech' && state.mode !== 'plate';
  $('picture').classList.toggle('move',canMove);
  $('moveTip').hidden = !canMove;
  for (const b of $('modes').querySelectorAll('button')) b.disabled = off;
  for (const k of ['preview','patch','fullExport']) {
    $(k).disabled = off || !!state.invalid || !!state.job?.active;
  }
}
function position() {
  const {cue,frame} = state;
  if (!cue) return;
  const off = !state.project.ready;
  $('frame').value = frame;
  $('time').textContent = time(frame);
  $('frame').setAttribute('aria-valuetext', time(frame) + '，第 ' + frame + ' 帧');
  $('serial').textContent = 'F ' + String(frame).padStart(5, '0');
  $('frame').style.setProperty('--position', (frame - cue.start) * 100 / Math.max(1, cue.end - 1 - cue.start) + '%');
  $('before').disabled = off || frame <= cue.start;
  $('after').disabled = off || frame >= cue.end - 1;
}
function queueFrame(delay) {
  frameRevision++;
  clearTimeout(timer);
  wanted = false;
  if (!state.project?.ready) {
    clearPicture();
    notice('素材准备中，可先改字。', () => load(state.edition));
    return;
  }
  if (state.invalid) {
    clearPicture();
    notice('请先检查 ' + state.invalid.id + ' 的修改。');
    return;
  }
  if (delay === 0) clearPicture();
  notice('正在取帧…', null, !!pictureURL);
  timer = setTimeout(() => { wanted = true; updateFrame(); }, delay);
}
// The ordinary monitor and draft preflight share the same serialized frame queue.
let frameQueue = Promise.resolve();
function renderFrame(body) {
  const next = frameQueue.then(() => api('frame',body,true));
  frameQueue = next.then(() => {},() => {});
  return next;
}
async function updateFrame() {
  if (fetching || !wanted) return;
  wanted = false;
  fetching = true;
  const revision = frameRevision;
  const {edition, frame, mode, drafts} = state;
  let url;
  try {
    const blob = await renderFrame({edition, frame, mode, edits:pack(drafts).edits});
    if (revision !== frameRevision) return;
    url = URL.createObjectURL(blob);
    const img = new Image();
    img.src = url;
    await img.decode();
    if (revision !== frameRevision) return;
    clearPicture();
    pictureURL = url;
    $('picture').src = url;
    $('picture').classList.toggle('matte', mode === 'matte');
    $('picture').alt = edition + ' · ' + state.cue.id + ' · ' + time(frame) + ' · ' + $('modes').querySelector('[aria-pressed=true]').textContent;
    $('picture').hidden = false;
    notice('');
  } catch(e) {
    if (revision === frameRevision) { clearPicture(); notice(e.message, () => queueFrame(0)); }
  } finally {
    if (url && url !== pictureURL) URL.revokeObjectURL(url);
    fetching = false;
    if (wanted) updateFrame();
  }
}
function seek(f, delay = 300) {
  const {project, cue} = state;
  if (!project?.ready || !cue) return;
  const next = Math.min(cue.end - 1, Math.max(cue.start, f));
  if (next === state.frame) return;
  state.frame = next;
  position();
  queueFrame(delay);
}
$('before').onclick = () => seek(state.frame - 1);
$('after').onclick = () => seek(state.frame + 1);
$('frame').oninput = () => seek($('frame').valueAsNumber);
group('modes', m => {
  if (m === state.mode) return;
  state.mode = m;
  press('modes',m);
  available();
  queueFrame(0);
});
// Dragging is relative to the actual image, excluding the side bars. Only the engine paints text.
let drag;
function cancelDrag() {
  if (!drag) return;
  const d = drag;
  drag = null;
  $('offsets').hidden = true;
  $('picture').releasePointerCapture(d.id);
}
$('picture').onpointerdown = e => {
  const img = e.currentTarget;
  if (drag || !e.isPrimary || e.button !== 0 || !img.classList.contains('move') || !$('notice').hidden) return;
  const {width,height} = img.getBoundingClientRect();
  drag = {id:e.pointerId,x:e.clientX,y:e.clientY,width,height,dx:+$('dx').value,dy:+$('dy').value};
  img.setPointerCapture(e.pointerId);
};
$('picture').onpointermove = e => {
  if (!drag || drag.id !== e.pointerId) return;
  const x = e.clientX-drag.x, y = e.clientY-drag.y;
  if (!drag.changed && Math.hypot(x,y)<3) return;
  drag.changed = true;
  drag.left = Math.max(-600,Math.min(600,Math.round(drag.dx+x*1920/drag.width)));
  drag.top = Math.max(-420,Math.min(420,Math.round(drag.dy+y*1080/drag.height)));
  $('offsets').textContent = '水平 ' + drag.left + '　垂直 ' + drag.top + '　·　松开预览';
  $('offsets').hidden = false;
};
$('picture').onpointerup = e => {
  if (!drag || drag.id !== e.pointerId) return;
  const d = drag;
  cancelDrag();
  if (d.changed) {
    $('dx').value = d.left;
    $('dy').value = d.top;
    writeDraft();
  }
};
$('picture').onpointercancel = $('picture').onlostpointercapture = cancelDrag;
async function load(edition) {
  cancelDrag();
  const id = ++projectRevision;
  state.edition = edition;
  $('version').textContent = edition;
  state.project = state.cue = state.invalid = null;
  state.filter = 'all';
  state.drafts = {};
  press('editions',edition);
  press('filters','all');
  save('edition',edition);
  $('search').value = '';
  $('inputs').disabled = $('before').disabled = $('after').disabled = $('frame').disabled = true;
  $('problem').hidden = true;
  for (const k of fields) $(k).value = '';
  for (const k of ['resolution','number','person','in','out','serial','guide','length','count']) $(k).textContent = '';
  $('time').textContent = '00:00.000';
  list();
  available();
  frameRevision++;
  clearTimeout(timer);
  wanted = false;
  clearPicture();
  notice('正在读取字幕…');
  try {
    const p = await api('project?edition=' + encodeURIComponent(edition));
    if (projectRevision !== id) return;
    if (p.edition !== edition || !p.cues?.length) throw Error('找不到这个片版的字幕。');
    state.project = p;
    restoreDrafts();
    $('resolution').textContent = p.width + ' × ' + p.height;
    const last = read('cue:' + edition);
    select(p.cues.find(c => c.id === last) || p.cues[0]);
  } catch(e) {
    if (projectRevision === id) notice(e.message, () => load(edition));
  }
}
group('editions', e => { if (e !== state.edition || !state.project?.ready) load(e); });

// Portable drafts contain changes only. Live and Live-UHD share design pixels and cue IDs.
const format = 'powder-snow-draft';
const draftDialog = $('draftDialog');
const draftFields = {ja:'日文',zh:'中文',accent:'强调字',dx:'水平',dy:'垂直',scale:'缩放'};
let candidate, reviewId = 0;
function pack(drafts) {
  const edits = {};
  for (const cue of state.project.cues) {
    const row = drafts[cue.id];
    if (!row) continue;
    const base = defaults(cue);
    const diff = Object.entries(row).filter(([k,v]) => v !== base[k]);
    if (diff.length) edits[cue.id] = Object.fromEntries(diff);
  }
  return {format,version:1,edition:state.edition,edits};
}
function insist(ok,why) { if (!ok) throw Error(why); }
function plain(data) { return !!data && typeof data === 'object' && Object.getPrototypeOf(data) === Object.prototype; }
function unpack(data,restore) {
  const cues = new Map(state.project.cues.map(c => [c.id,c]));
  insist(plain(data) && plain(data.edits) && editions.includes(data.edition),'请选用本工具导出的 JSON 或 edit.json。');
  const keys = Object.keys(data).sort().join(',');
  const strict = keys === 'edition,edits,format,version' && data.format === format && data.version === 1;
  const engine = keys === 'edition,edits,id,kind' && ['patch','preview','full'].includes(data.kind);
  insist(strict || (!restore && engine),'草稿格式或版本不受支持。');
  insist((data.edition === 'TV') === (state.edition === 'TV'),'TV 使用独立时间轴，不能与 Live 或 Live-UHD 互导。');
  if (restore) insist(data.edition === state.edition,'备份与当前片版不一致。');
  if (engine) insist(cues.has(data.id),'找不到此文件对应的字幕编号。');
  const rows = Object.entries(data.edits);
  insist(rows.length <= cues.size,'草稿中的字幕条数超过当前片版。');
  const result = restore ? {} : {...state.drafts};
  for (const [id,fields] of rows) {
    insist(cues.has(id) && plain(fields) && Object.keys(fields).length,'草稿中存在无效的编号或空记录。');
    const cue = cues.get(id), base = defaults(cue);
    const row = {...base,...result[id]};
    for (const [key,v] of Object.entries(fields)) {
      insist(Object.hasOwn(base,key),id+' 含有不可编辑的字段。');
      insist(typeof v === typeof base[key] && (typeof v !== 'number' || Number.isFinite(v)),id+' 字段类型有误。');
      row[key] = v;
    }
    const error = validate(row,cue);
    if (error) throw Error(id+' · '+error[1]);
    if (differs(cue,row)) result[id] = row;
    else delete result[id];
  }
  return result;
}
async function readDraft(file) {
  insist(/\.json$/i.test(file.name) && file.size>0 && file.size<=100000,'请选择不超过 100 KB 的 JSON 文件。');
  try {
    const bytes = await file.arrayBuffer();
    return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
  } catch { throw Error('文件不是有效的 UTF-8 JSON。'); }
}
function describeDiff(next) {
  const changes = [];
  for (const c of state.project.cues) {
    const old = value(c), row = next[c.id] || defaults(c);
    for (const k of Object.keys(row)) {
      if (row[k] !== old[k]) changes.push({cue:c,key:k,before:old[k],after:row[k]});
    }
  }
  return changes;
}
async function preflight(next,cue) {
  const target = state.project;
  let check = target;
  if (!target.ready && target.edition !== 'TV') {
    const alternate = target.edition === 'Live' ? 'Live-UHD' : 'Live';
    check = await api('project?edition='+alternate);
    const same = check.edition === alternate && check.fps === target.fps &&
      check.frames === target.frames && check.cues?.length === target.cues.length &&
      check.cues.every((c,i) => {
        const other = target.cues[i];
        return ['id','start','end','type','ja','zh','accent','vertical','lyricRule'].every(k => c[k] === other[k]);
      });
    insist(same,'两个片版的时间轴或字幕原文不同，暂缓导入。');
  }
  insist(check.ready,'素材尚未就绪，暂时无法校对草稿。请稍后再试。');
  const blob = await renderFrame({edition:check.edition,frame:Math.floor((cue.start+cue.end-1)/2),
    mode:'mix',edits:pack(next).edits});
  const decoded = await createImageBitmap(blob);
  decoded.close();
  return check.edition;
}
function draftMessage(text,warn=false) {
  $('draftInfo').textContent = text;
  $('draftInfo').classList.toggle('warn',warn);
}
function sameDraft() {
  insist(state.storage && localStorage.getItem(prefix+'drafts:'+state.edition) === state.disk,
    '本机草稿有变动或存储不可用。请先导出当前草稿，再刷新页面。');
}
function showChanges(changes) {
  const fmt = (key,v) => key === 'scale' ? Number((v*100).toFixed(4))+'%' : String(v) || '空';
  $('differences').replaceChildren(...changes.map(c => {
    const item = document.createElement('li');
    item.append(node('b','',c.cue.id+' '+(c.key==='ja' ? language(c.cue) : draftFields[c.key])),
      node('del','',fmt(c.key,c.before)),node('ins','',fmt(c.key,c.after)));
    return item;
  }));
  $('differences').scrollTop = 0;
}
async function review(file) {
  const id = ++reviewId, restore = !file;
  candidate = null;
  $('draftChoices').hidden = true;
  draftMessage('正在校对全部修改…');
  try {
    sameDraft();
    const data = restore ? read('previous:'+state.edition) : await readDraft(file);
    if (id !== reviewId || !draftDialog.open) return;
    const next = unpack(data,restore);
    const changes = describeDiff(next);
    insist(changes.length,'当前草稿与所选内容一致，无需更新。');
    const cue = changes[0].cue;
    const checked = await preflight(next,cue);
    if (id !== reviewId || !draftDialog.open) return;
    sameDraft();
    candidate = {next,cue,restore};
    const count = new Set(changes.map(c => c.cue.id)).size;
    const label = restore ? '恢复上一版' : '导入草稿';
    const source = restore || data.edition === state.edition ? state.edition : data.edition+' → '+state.edition;
    $('draftTitle').textContent = label;
    $('draftStats').textContent = source+' · 改动 '+count+' 句';
    draftMessage((checked !== state.edition ? '已用 '+checked+' 版校对。' : '')+
      (restore ? '恢复后，当前稿将成为上一版。' : '只更新下列字段。当前稿会保留为上一版。'));
    showChanges(changes);
    $('review').hidden = false;
    $('applyDraft').textContent = restore ? '确认恢复' : '确认导入';
    $('differences').focus();
  } catch(e) {
    if (id !== reviewId || !draftDialog.open) return;
    $('draftChoices').hidden = false;
    draftMessage(e.message,true);
  }
}

function draftMenu() {
  if (!state.cue) return;
  const count = Object.keys(state.drafts).length;
  const previous = read('previous:'+state.edition);
  $('draftTitle').textContent = '草稿管理';
  $('draftStats').textContent = state.edition+' · 已改 '+count+' 句';
  $('draftChoices').hidden = false;
  $('review').hidden = true;
  $('undoDraft').hidden = !previous;
  $('undoDraft').querySelector('span').textContent = '已改 '+Object.keys(previous?.edits || {}).length+' 句';
  $('exportDraft').disabled = !count || !!state.invalid;
  $('undoDraft').disabled = $('importDraft').disabled = !state.storage || !!state.invalid;
  if (state.invalid) draftMessage('请先修正 '+state.invalid.id+' 的输入。',true);
  else if (!state.storage) draftMessage('本机存储不可用，请导出草稿留存。',true);
  else draftMessage('Live 和 Live-UHD 可互导，位移不变。TV 单独保存。');
  draftDialog.showModal();
}
$('drafts').onclick = draftMenu;
draftDialog.onclose = () => { reviewId++; candidate = null; };
$('importDraft').onclick = () => $('draftFile').click();
$('draftFile').onchange = e => {
  const file = e.target.files[0];
  e.target.value = '';
  if (file) review(file);
};
$('undoDraft').onclick = () => review(null);
$('exportDraft').onclick = () => {
  const data = JSON.stringify(pack(state.drafts),null,2)+'\n';
  const file = new Blob([data],{type:'application/json;charset=utf-8'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(file);
  a.download = 'PowderSnow-'+state.edition+'-'+new Date().toISOString().replace(/\D/g,'').slice(0,14)+'.json';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href),30000);
};
$('applyDraft').onclick = () => {
  if (!candidate) return;
  const {next,cue,restore} = candidate;
  try {
    sameDraft();
    const currentKey = prefix+'drafts:'+state.edition;
    const priorKey = prefix+'previous:'+state.edition;
    const oldPrior = localStorage.getItem(priorKey);
    const text = JSON.stringify(next);
    localStorage.setItem(priorKey,JSON.stringify(pack(state.drafts)));
    try { localStorage.setItem(currentKey,text); }
    catch (e) {
      if (oldPrior === null) localStorage.removeItem(priorKey);
      else localStorage.setItem(priorKey,oldPrior);
      throw e;
    }
    state.disk = text;
  } catch(e) {
    draftMessage(e instanceof DOMException ? '本机空间不足或存储受限，未更改当前稿。' : e.message,true);
    return;
  }
  candidate = null;
  draftDialog.close();
  closeBrowser();
  state.drafts = next;
  state.filter = 'all';
  press('filters','all');
  $('search').value = '';
  select(cue);
  $('storage').textContent = restore ? '已恢复' : '已导入';
  if (matchMedia('(min-width:1071px)').matches) $('drafts').focus();
};

// A render owns its submission's edition and cue, regardless of later typing/navigation.
const kinds = {patch:'透明补丁',full:'整轨与成片',preview:'动效预览'};
const jobTitle = job => job.edition + (job.kind === 'full' ? '' : ' · ' + job.id) + ' · ' + kinds[job.kind];
const video = $('player').querySelector('video');
function jobUI(status, detail = '', progress = null, retry = false) {
  const j = state.job;
  $('job').hidden = !j;
  available();
  if (!j) return;
  $('jobText').textContent = jobTitle(j) + ' · ' + status;
  $('jobDetail').textContent = detail;
  $('bar').hidden = progress == null;
  if (progress != null) $('bar').value = progress;
  $('reveal').hidden = !j.folder;
  $('replay').hidden = !j.media;
  $('continue').hidden = !retry;
  $('dismiss').hidden = j.active && !retry;
}
function play() {
  if (!state.job?.media) return;
  $('playTitle').textContent = jobTitle(state.job);
  $('playNote').hidden = true;
  $('player').showModal();
  video.src = state.job.media;
  video.play().catch(() => {
    if (!$('player').open) return;
    $('playNote').hidden = false;
    $('playNote').textContent = '请点击视频播放。若文件已移走，请重新预览。';
  });
}
$('player').onclose = () => { video.pause(); video.removeAttribute('src'); video.load(); };
async function poll(j, autoOpen = true) {
  if (state.job !== j) return;
  try {
    const r = await api('status?job=' + encodeURIComponent(j.token));
    if (state.job !== j) return;
    if (r.state === 'working') {
      const v = Math.max(0,Math.min(1,Number(r.progress) || 0));
      jobUI(Math.min(99,Math.floor(v * 100)) + '%',r.note,v);
      setTimeout(() => poll(j, autoOpen), j.kind === 'full' ? 2000 : 750);
      return;
    }
    if (r.state === 'failed') {
      save('pending', null);
      j.active = false;
      jobUI('未完成', [r.note || '请检查源文件或输出目录。', r.folder].filter(Boolean).join(' '));
      return;
    }
    if (r.state !== 'done') throw Error('未识别任务状态，请重新查询。');
    save('pending',null);
    j.active = false;
    j.folder = r.folder || '';
    if (j.kind === 'preview') {
      const media = r.media && new URL(r.media,location.href);
      if (!media || media.origin !== location.origin || media.pathname !== '/api/media') {
        jobUI('未取得播放地址', j.folder);
        return;
      }
      j.media = media.href;
      jobUI('可播放', j.folder);
      if (autoOpen && j.edition === state.edition && j.id === state.cue?.id && !document.querySelector('dialog[open]')) play();
    } else jobUI('已导出',j.folder || r.note);
  } catch(e) { if (j === state.job) jobUI('状态待确认', e.message, null, true); }
}
async function submit(kind) {
  const {edition,cue,project,drafts} = state;
  if (!project?.ready || !cue || state.invalid || state.job?.active) return;
  const j = state.job = {edition,kind,id:cue.id,active:true};
  jobUI('正在提交…');
  try {
    const response = await api('render',{edition,edits:pack(drafts).edits,id:cue.id,kind});
    if (!response.job) throw Error('没有收到任务编号。');
    j.token = response.job;
    save('pending',j);
    saved();
    jobUI('处理中…');
    poll(j);
  } catch(e) {
    j.active = false;
    jobUI('未能确认任务',e.message);
  }
}
$('reveal').onclick = async () => {
  const j = state.job;
  try { await api('reveal',{job:j.token}); }
  catch(e) { if (j === state.job) $('jobDetail').textContent = e.message + ' · ' + j.folder; }
};
$('replay').onclick = play;
$('dismiss').onclick = () => { state.job = null; save('pending', null); jobUI(); };
$('continue').onclick = () => { jobUI('重新查询…'); poll(state.job, false); };
$('patch').onclick = () => submit('patch');
$('preview').onclick = () => submit('preview');
$('fullExport').onclick = () => {
  const n = Object.keys(state.drafts).length;
  $('confirmText').textContent = state.edition + ' 版' + (n ? '将应用 ' + n + ' 句修改' : '将沿用全部原文')
    + '，生成新版透明字幕轨和合成成片。';
  $('confirm').showModal();
};
$('start').onclick = () => { $('confirm').close(); submit('full'); };
for (const b of document.querySelectorAll('[data-close]')) b.onclick = () => b.closest('dialog').close();
$('shortcuts').onclick = () => $('keys').showModal();

function focusMode(enabled) {
  document.body.classList.toggle('focus',enabled);
  $('editor').inert = $('sidebar').inert = enabled;
  $('drawer').disabled = enabled;
  $('expand').querySelector('use').setAttribute('href', enabled ? '#shrink' : '#full');
  const label = enabled ? '还原监看区' : '放大监看区';
  $('expand').title = label + ' · F';
  $('expand').setAttribute('aria-label',label);
  if (enabled) $('expand').focus();
}
function closeBrowser() {
  if (!document.body.classList.contains('browse')) return;
  document.body.classList.remove('browse');
  $('drawer').setAttribute('aria-expanded','false');
  document.querySelector('main').inert = false;
  $('drawer').focus();
}
function openBrowser() {
  if (!matchMedia('(max-width:1070px)').matches) return;
  document.body.classList.add('browse');
  document.querySelector('main').inert = true;
  $('drawer').setAttribute('aria-expanded','true');
  $('cues').querySelector('[aria-current]')?.scrollIntoView({block:'nearest'});
  $('search').focus();
}
$('drawer').onclick = openBrowser;
$('closeDrawer').onclick = closeBrowser;
$('shade').onclick = closeBrowser;
matchMedia('(max-width:1070px)').onchange = closeBrowser;
$('expand').onclick = () => focusMode(!document.body.classList.contains('focus'));
document.addEventListener('keydown',e => {
  if (e.isComposing || document.querySelector('dialog[open]')) return;
  const key = e.key.toLowerCase();
  if (drag) {
    if (key === 'escape') cancelDrag();
    return;
  }
  const focus = document.body.classList.contains('focus');
  if (key === 's' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    if (focus) focusMode(false);
    draftMenu();
  } else if (key === 'escape') {
    if (focus) focusMode(false);
    else closeBrowser();
  } else if (key === 'f' && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    if (focus) focusMode(false);
    openBrowser();
    $('search').focus();
    $('search').select();
  } else if (e.altKey && ['arrowup','arrowdown'].includes(key)) {
    e.preventDefault();
    const i = state.visible.indexOf(state.cue);
    select(state.visible[i < 0 ? 0 : i + (key === 'arrowup' ? -1 : 1)]);
  } else if (!e.ctrlKey && !e.altKey && !e.metaKey && !e.target.matches('input') && !document.body.classList.contains('browse')) {
    if (key === 'f') $('expand').click();
    if (key === 'arrowleft' || key === 'arrowright') {
      e.preventDefault();
      seek(state.frame + (key === 'arrowleft' ? -1 : 1));
    }
  }
});
const lastEdition = read('edition');
load(editions.includes(lastEdition) ? lastEdition : 'Live');
const pending = read('pending');
if (pending?.token && pending.active && Object.hasOwn(kinds,pending.kind)) {
  state.job = pending;
  jobUI('正在确认进度…');
  poll(pending, false);
}
