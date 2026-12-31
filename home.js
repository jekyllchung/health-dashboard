"use strict";
const $ = id => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
const num = (v, d = 0) => v == null ? "–" : v.toLocaleString("zh-TW", {minimumFractionDigits: d, maximumFractionDigits: d});
const signed = (v, d) => (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), d);
const still = matchMedia("(prefers-reduced-motion: reduce)");
const TOUR_MS = 11000, CLIP_MS = 4200;  // 每個面向至少停留多久；動作多的面向，每個動作至少播多久

// loop 會首尾相接；其餘的動作來回播放，hold 是兩端停留的毫秒數
const CLIPS = {
  sleep: {ms: 2600, hold: [500, 500], alt: "穿著月亮星星睡衣仰睡的人"},
  deadlift: {ms: 1250, hold: [550, 700], alt: "穿無袖上衣和運動鞋做硬舉的人，衣服上是夕陽下的山"},
  step: {name: "踏板", ms: 620, hold: [90, 180], alt: "穿運動服和運動鞋踩上踏板並抬膝的人"},
  bike: {name: "飛輪", ms: 1000, loop: true, alt: "騎飛輪的人"},
  ubound: {name: "Ubound", ms: 900, loop: true, alt: "在彈跳床上前傾上身、收腿騰空的人，頭跟著小幅上下"},
  strong: {name: "Strong Nation", ms: 3400, loop: true, alt: "做波比跳的人"},
  sit: {ms: 2600, hold: [500, 500], alt: "穿蓮花圖案瑜珈服、光腳盤腿合掌靜坐的人"},
};
const MODES = {
  sleep: {name: "睡眠", clips: ["sleep"], unit: "小時／晚", digits: 1, target: 7, value: x => x.sleep?.hours, trend: "每晚睡眠，單位為小時"},
  strength: {name: "阻力運動", clips: ["deadlift"], unit: "次／週", digits: 1, target: 2, value: x => x.strength.times, trend: "每週槓鈴次數"},
  aerobic: {name: "有氧運動", clips: ["step", "bike", "ubound", "strong"], unit: "分／週", digits: 0, target: 150, value: x => x.aerobic.minutes, trend: "每週有氧時間，單位為分鐘"},
  mind: {name: "身心運動", clips: ["sit"], unit: "分／週", digits: 0, value: x => x.mind.minutes, trend: "每週瑜珈與伸展時間，單位為分鐘"},
};
// before：和哪一期比較；bars：趨勢圖最多畫幾期
const UNITS = {
  week: {name: "週", before: "前一週", bars: 26},
  month: {name: "月", before: "前一個月", bars: 24},
  quarter: {name: "季", before: "前一季", bars: 12},
  year: {name: "年", before: "前一年"},
};
const NEW_SENSING = "2026-01-26";  // 從這天起手環量到的平均心率整體變低
const ids = Object.keys(MODES);
let unit = "year", at = -1;  // 目前選的期間
let data, tracks, mode = "sleep", clip = "sleep", touring = !still.matches, tourStart = 0;
const frames = {};

function el(tag, attrs = {}, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  node.append(...kids.filter(k => k != null));
  return node;
}
function svg(tag, attrs, parent, text) {
  const node = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (text != null) node.textContent = text;
  parent.append(node);
  return node;
}
const rows = () => data.periods[unit];
const now = () => rows()[at];
const known = id => MODES[id].value(now()) != null;
const met = id => !MODES[id].target || MODES[id].value(now()) >= MODES[id].target;
function periodName(r, u = unit) {
  const [y, m, d] = r.start.split("-").map(Number);
  return {week: `${y}/${m}/${d} 起的一週`, month: `${y} 年 ${m} 月`, quarter: `${y} 年第 ${(m + 2) / 3} 季`, year: `${y} 年`}[u];
}

function load(name) {
  if (frames[name]) return frames[name];
  const n = tracks[name].head.length;
  const list = Array.from({length: n}, (_, i) => {
    const image = new Image();
    image.src = `figure/${name}-${String(i).padStart(2, "0")}.webp?v=13`;
    return image;
  });
  return frames[name] = list;
}

// 目前該畫第幾格
function frameAt(name, t) {
  const c = CLIPS[name], n = tracks[name].head.length;
  if (still.matches) return c.loop ? 0 : n - 1;
  if (c.loop) return Math.floor(t / c.ms * n) % n;
  const [low, high] = c.hold;
  t %= 2 * c.ms + low + high;
  if (t < low) return 0;
  t -= low;
  if (t < c.ms) return Math.round(t / c.ms * (n - 1));
  t -= c.ms;
  if (t < high) return n - 1;
  return Math.round((1 - (t - high) / c.ms) * (n - 1));
}

// 每個標籤：[身體部位, 標籤位置 %, 主要文字, 說明]
function tagsFor(name) {
  const x = now(), {inbody} = data, last = inbody.records.at(-1);
  const count = k => `${x.sports[k]?.[0] || 0} 次`;
  const heart = [num(x.aerobic.hr), "有氧平均心率"];
  // 踏板、Ubound、Strong Nation 在手環上都記成踏步，分不開，所以三個畫面顯示同一個合計
  const steps = [count("step"), "踏步類合計"];
  const calm = [num(x.mind.hr), "平均心率"], often = [`${num(x.mind.times, 1)} 次`, "每週瑜珈・伸展"];
  const deep = x.sleep?.stages ? [`${x.sleep.stages[0]}% 深睡`, `${x.sleep.stages[1]}% 快速動眼期`] : [`${num(x.sleep?.hours, 1)} 小時`, "每晚睡眠"];
  return {
    sleep: [["head", [20, 27], ...deep], ["heart", [66, 30], num(x.heart?.rest, 1), "安靜心率"]],
    deadlift: [["arm", [17, 24], `${num(inbody.arms.left.standard)}–${num(inbody.arms.right.standard)}%`, "手臂肌肉占標準"], ["heart", [82, 20], `${last.muscle} kg`, "骨骼肌"]],
    step: [["heart", [18, 24], ...heart], ["thighL", [84, 46], ...steps]],
    bike: [["heart", [18, 24], ...heart], ["thigh", [15, 62], count("bike"), "飛輪"]],
    ubound: [["heart", [17, 24], ...heart], ["thighL", [86, 52], ...steps]],
    strong: [["thighL", [15, 36], ...steps], ["heart", [86, 28], ...heart]],
    sit: [["heart", [16, 34], ...calm], ["thighL", [84, 44], ...often]],
  }[name];
}

let tagList = [], shown = -1, clipStart = 0;
function setClip(name) {
  clip = name;
  shown = -1;
  clipStart = performance.now();
  load(name);
  $("figure").setAttribute("aria-label", CLIPS[name].alt);
  $("tags").replaceChildren();
  $("lines").replaceChildren();
  tagList = tagsFor(name).map(([part, [x, y], value, label]) => {
    const dot = el("i", {class: "dot"}), tag = el("div", {class: "tag", style: `left:${x}%;top:${y}%`}, el("b", {}, value), label);
    $("tags").append(dot, tag);
    return {part, x, y, dot, line: svg("path", {}, $("lines"))};
  });
  for (const b of $("clips").children) b.setAttribute("aria-pressed", b.dataset.clip === name);
}
function draw(time) {
  const i = frameAt(clip, time - clipStart), image = load(clip)[i];
  if (i !== shown && image.complete && image.naturalWidth) {
    shown = i;
    const c = $("figure"), size = Math.round(c.clientWidth * Math.min(2, devicePixelRatio || 1));
    if (c.width !== size) c.width = c.height = size;
    const ctx = c.getContext("2d");
    ctx.clearRect(0, 0, size, size);
    ctx.drawImage(image, 0, 0, size, size);
    for (const t of tagList) {
      const [x, y] = tracks[clip][t.part][i];
      t.dot.style.left = `${x}%`;
      t.dot.style.top = `${y}%`;
      t.line.setAttribute("d", `M${x},${y}L${x + (t.x - x) * .45},${t.y}L${t.x},${t.y}`);
    }
  }
  const stay = Math.max(TOUR_MS, MODES[mode].clips.length * CLIP_MS);
  if (touring && !document.hidden && time - tourStart > stay) setMode(ids[(ids.indexOf(mode) + 1) % ids.length], time);
  if (!still.matches) {
    // 沒有手動選動作時，同一類的動作輪流出現
    const list = MODES[mode].clips, turn = Math.floor((time - tourStart) / (stay / list.length)) % list.length;
    if (touring && list[turn] !== clip) setClip(list[turn]);
  }
  if (!still.matches || shown < 0) requestAnimationFrame(draw);
}

function ring() {
  const m = MODES[mode], part = m.target ? Math.min(1, (m.value(now()) || 0) / m.target) : 0, root = $("ring");
  root.replaceChildren();
  svg("circle", {class: "base", cx: 50, cy: 50, r: 41}, root);
  for (let i = 0; i < 120; i++) {
    const a = i / 60 * Math.PI - Math.PI / 2, on = i < Math.round(part * 120), r = on ? 44.6 : i % 10 ? 42.6 : 43.6;
    svg("line", {class: on ? "on" : "tick", x1: 50 + 42 * Math.cos(a), y1: 50 + 42 * Math.sin(a), x2: 50 + r * Math.cos(a), y2: 50 + r * Math.sin(a)}, root);
  }
  $("ringNote").textContent = m.target ? known(mode) ? `外圈金色是達成目標的比例：${num(100 * m.value(now()) / m.target)}%` : "這段期間的紀錄不夠" : "這一類沒有通用的時間目標";
}

function trend(id) {
  // 以年為單位時改畫每個月，才看得出一年裡的起伏
  const m = MODES[id], u = unit === "year" ? "month" : unit, all = data.periods[u], size = UNITS[u].bars, chosen = now();
  const inside = r => r.start >= chosen.start && r.end <= chosen.end, middle = all.findIndex(inside);
  const from = Math.max(0, Math.min((unit === "year" ? all.findLastIndex(inside) + 1 - size : middle - (size >> 1)), all.length - size)), shown = all.slice(from, from + size);
  const W = Math.max(240, $("panel").clientWidth), H = 112, top = Math.max(m.target || 0, ...shown.map(r => m.value(r) || 0)) * 1.08 || 1;
  const Y = v => 92 - 86 * v / top, band = Math.min(90, W / shown.length), w = Math.min(44, band * .7);
  const box = document.createElementNS(NS, "svg");
  box.setAttribute("viewBox", `0 0 ${W} ${H}`);
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", `${m.trend}：${shown.map(r => `${periodName(r, u)} ${num(m.value(r), m.digits)}`).join("，")}`);
  let labelled = -99;
  shown.forEach((r, i) => {
    const v = m.value(r) || 0, X = band * (i + .5), g = svg("g", {class: "bar"}, box);
    svg("title", {}, g, `${periodName(r, u)}：${num(m.value(r), m.digits)} ${m.unit}`);
    svg("rect", {class: "hit", x: band * i, y: 0, width: band, height: H}, g);
    svg("rect", {class: inside(r) ? "now" : "", x: X - w / 2, y: Y(v), width: w, height: 92 - Y(v), rx: 2}, g);
    g.addEventListener("click", () => { stopTour(); choose(u, from + i); });
    const [y, mo] = r.start.split("-").map(Number), prev = shown[i - 1]?.start.split("-").map(Number);
    const text = {week: prev?.[1] !== mo && `${prev?.[0] !== y ? `${y}/` : ""}${mo}${prev?.[0] !== y ? "" : " 月"}`, month: (i === 0 || mo === 1) && `${y}/${mo}`,
      quarter: `${prev?.[0] !== y ? `${y} ` : ""}Q${(mo + 2) / 3}`}[u];
    if (text && X - labelled > 46 && X < W - 12) { labelled = X; svg("text", {x: Math.max(X, 20), y: 108, "text-anchor": "middle"}, box, text); }
  });
  if (m.target) svg("line", {x1: 0, x2: band * shown.length, y1: Y(m.target), y2: Y(m.target)}, box);
  return el("div", {class: "trend"}, el("p", {}, `${m.trend}${m.target ? "，虛線是目標" : ""}，金色是所選的期間`), box);
}

function panel(id) {
  const x = now(), prev = rows()[at - 1], m = MODES[id], v = m.value(x), gap = prev && v != null && m.value(prev) != null ? v - m.value(prev) : null;
  const change = (d, u) => gap == null ? "" : Math.abs(gap) < .5 / 10 ** d ? `和${UNITS[unit].before}差不多。` : `比${UNITS[unit].before}${gap > 0 ? "多" : "少"} ${num(Math.abs(gap), d)} ${u}。`;
  const beats = hr => hr ? `${hr} 下／分` : "–";
  const text = {
    sleep: () => [v == null ? "這段期間的睡眠紀錄不夠" : met(id) ? "睡眠達到 7 小時" : `每晚還差 ${num((m.target - v) * 60)} 分鐘`,
      `${change(1, "小時")}成人建議每晚至少 7 小時。`,
      [["睡滿 7 小時", v == null ? "–" : `${x.sleep.goal}%`], ["深睡比例", x.sleep?.stages ? `${x.sleep.stages[0]}%` : "–"], ["安靜心率", x.heart?.rest ? `${num(x.heart.rest, 1)} 下／分` : "–"]]],
    strength: () => [!v ? "這段期間沒有練槓鈴" : met(id) ? "每週練到兩次了" : `每週還差 ${num(m.target - v, 1)} 次`,
      `${change(1, "次")}WHO 建議每週至少 2 天肌力訓練，這裡只算槓鈴。`,
      [["每次時間", v ? `${num(x.strength.minutes / v)} 分` : "–"], ["每週時間", `${num(x.strength.minutes)} 分`], ["平均心率", beats(x.strength.hr)]]],
    aerobic: () => [met(id) ? `是建議量的 ${num(v / m.target, 1)} 倍` : `每週還差 ${num(m.target - v)} 分鐘`,
      `${change(0, "分鐘")}WHO 建議每週至少 150 分鐘中等強度有氧。`,
      [["踏步類", "step"], ["飛輪", "bike"], ["跑步", "run"], ["游泳", "swim"]].map(([k, s]) => [k, x.sports[s]?.[1] || 0]).filter(q => q[1]).sort((a, b) => b[1] - a[1]).slice(0, 3)
        .map(([k, t]) => [`${k}合計`, `${num(t / 60, t < 600 ? 1 : 0)} 小時`])],
    mind: () => [v ? `每週 ${num(x.mind.times, 1)} 次，讓身體慢下來` : "這段期間沒有瑜珈或伸展",
      `${change(0, "分鐘")}包含瑜珈、皮拉提斯和伸展。`,
      [["每次時間", x.mind.times ? `${num(v / x.mind.times)} 分` : "–"], ["平均心率", beats(x.mind.hr)], ["有氧時心率", beats(x.aerobic.hr)]]],
  }[id]();
  const facts = el("dl", {class: "facts"}, ...text[2].map(([k, t]) => el("div", {}, el("dt", {}, k), el("dd", {}, t))));
  $("panel").replaceChildren(el("h2", {}, text[0]), el("p", {}, text[1]), facts, ...(id === "aerobic" ? [el("p", {class: "remark"}, "踏板、Ubound 和 Strong Nation 在手環上都記成踏步，所以踏步類是三項合計。")] : []), trend(id));
  $("panel").setAttribute("aria-labelledby", `mode-${id}`);
}

// 所選期間的心率：最低到最高畫成一條，中間標出安靜和平均
function heartRange() {
  const h = now().heart, X = v => (v - 30) / 170 * 100;
  $("heart").hidden = !h;
  if (!h) return;
  const item = (k, v, d, cls) => el("div", {class: cls}, el("dt", {}, k), el("dd", {}, num(v, d)));
  const at = (v, cls) => el("i", {class: cls, style: `left:${X(v)}%`});
  const span = el("div", {class: "span", "aria-hidden": "true"}, el("b", {style: `left:${X(h.min)}%;width:${X(h.max) - X(h.min)}%`}), ...(h.rest ? [at(h.rest, "rest")] : []), ...(h.avg ? [at(h.avg, "avg")] : []));
  $("heart").replaceChildren(el("h2", {}, "心率", el("small", {}, "下／分")),
    el("dl", {}, item("最低", h.min, 0, "end"), item("安靜", h.rest, 0, "rest"), item("平均", h.avg, 0, "avg"), item("最高", h.max, 0, "end")), span,
    ...(!h.avg ? [el("p", {}, "這段期間混到別支手環的紀錄，所以不算平均心率。")] : now().start < NEW_SENSING ? [el("p", {}, "2026 年 1 月下旬以前，手環量到的平均心率整體偏高，不宜和之後直接比較。")] : []));
}

function setMode(id, time = performance.now()) {
  mode = id;
  tourStart = time;
  document.body.dataset.mode = id;
  for (const b of $("modes").children) {
    const on = b.id === `mode-${id}`;
    b.setAttribute("aria-selected", on);
    b.tabIndex = on ? 0 : -1;
  }
  const list = MODES[id].clips;
  $("clips").replaceChildren(...(list.length > 1 ? list : []).map(name => {
    const b = el("button", {type: "button", "data-clip": name}, CLIPS[name].name);
    b.addEventListener("click", () => { stopTour(); setClip(name); if (still.matches) requestAnimationFrame(draw); });
    return b;
  }));
  setClip(list[0]);
  ring();
  panel(id);
  // 先把下一個畫面抓好，切換時才不會空白
  const next = MODES[ids[(ids.indexOf(id) + 1) % ids.length]].clips[0];
  setTimeout(() => [...list, next].forEach(load), 1200);
  if (still.matches) requestAnimationFrame(draw);
}
function tourLabel() { $("tour").textContent = touring ? "暫停自動輪播" : "自動輪播四個面向"; }
function stopTour() { touring = false; tourLabel(); }
function pick(id) {
  stopTour();
  setMode(id);
  history.replaceState(null, "", `#${id}`);
}

// 換期間：index 省略時選最新一期；今年才剛開始的話先看去年
function choose(next, index) {
  unit = next;
  const all = rows(), last = all.length - 1;
  at = index ?? (unit === "year" && last > 0 && new Date(all[last].end) - new Date(all[last].start) < 60 * 864e5 ? last - 1 : last);
  const r = now(), [, m, d] = r.end.split("-").map(Number);
  for (const b of $("units").children) b.setAttribute("aria-pressed", b.dataset.unit === unit);
  $("period").textContent = periodName(r) + (r.open ? `（到 ${m}/${d}）` : "");
  $("prev").disabled = at === 0;
  $("next").disabled = at === last;
  modes();
  heartRange();
  setMode(mode);
}
function modes() {
  $("modes").replaceChildren(...ids.map(id => {
    const m = MODES[id], ok = met(id);
    const state = m.target && known(id) ? el("em", {class: ok ? "" : "short"}, ok ? "✓ 達標" : "▲ 未達標") : null;
    const b = el("button", {type: "button", role: "tab", id: `mode-${id}`, "aria-controls": "panel"},
      el("span", {}, m.name, state), el("b", {}, num(m.value(now()), m.digits), el("small", {}, m.unit)));
    b.addEventListener("click", () => pick(id));
    b.addEventListener("keydown", e => {
      const step = {ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1}[e.key];
      if (!step) return;
      e.preventDefault();
      const to = ids[(ids.indexOf(id) + step + ids.length) % ids.length];
      pick(to);
      $(`mode-${to}`).focus();
    });
    return b;
  }));
  const good = ids.filter(id => MODES[id].target && known(id) && met(id)), short = ids.filter(id => known(id) && !met(id));
  const join = list => list.map(id => MODES[id].name.replace("運動", "")).join("、").replace(/、([^、]*)$/, "和$1");
  $("headline").replaceChildren(...(short.length && good.length ? [`${join(good)}達標，`, el("span", {}, `${join(short)}還沒達標`)]
    : short.length ? [`${join(short)}都還沒達標`] : ["三個目標都達標了"]));
}

function inbody() {
  const {records, arms, muscle_range: range, headline, note} = data.inbody, last = records.at(-1), first = records[0];
  const ym = r => { const [y, m] = r.date.split("-"); return `${y}/${+m}`; };
  $("bodyTitle").textContent = headline;
  $("bodyLead").textContent = `骨骼肌 ${last.muscle} 公斤，${last.muscle < range[0] ? `離標準下限 ${range[0]} 公斤還差 ${num(range[0] - last.muscle, 1)} 公斤` : "在標準範圍內"}，雙臂是最需要補強的部位。`;
  $("stats").replaceChildren(...[["骨骼肌", "muscle", "kg", 1], ["體脂率", "fat", "%", 1], ["體重", "weight", "kg", 1], ["內臟脂肪", "visceral", "級", 0]].map(([label, key, unit, d]) =>
    el("div", {}, el("dt", {}, label), el("dd", {}, num(last[key], d), el("small", {}, unit)), el("dd", {class: "since"}, `比 ${ym(first)} ${signed(last[key] - first[key], d)}`))));
  $("arms").replaceChildren(...[["左臂", arms.left, "84%"], ["右臂", arms.right, "16%"]].map(([label, a, x]) =>
    el("div", {class: "tag", style: `left:${x};top:${label === "左臂" ? 44 : 36}%`}, el("b", {}, `標準的 ${num(a.standard)}%`), `${label} ${num(a.kg, 2)} kg`)));
  const spans = data.between.map((b, i) => ({b, from: records[i], to: records[i + 1]}));
  const label = (text, unit) => el("span", {}, text, el("small", {}, unit));
  const row = (label, cell, cls) => el("tr", cls ? {class: cls} : {}, el("th", {scope: "row"}, label), ...spans.map(cell));
  const diff = (key, goodUp) => ({from, to}) => { const v = to[key] - from[key]; return el("td", {class: v > 0 === goodUp ? "up" : "down"}, signed(v, 1)); };
  const train = (key, d) => ({b}) => el("td", {}, b ? num(b[key], d) : "–");
  $("between").replaceChildren(
    el("thead", {}, el("tr", {}, el("th", {scope: "col"}, "兩次 InBody 之間"), ...spans.map(({from, to}) => el("th", {scope: "col"}, ym(from), el("br"), `到 ${ym(to)}`)))),
    el("tbody", {}, row(label("骨骼肌變化", "kg"), diff("muscle", true)), row(label("體脂率變化", "百分點"), diff("fat", false)),
      row(label("槓鈴", "次／週"), train("strength", 1), "split"), row(label("有氧", "分／週"), train("aerobic", 0)),
      row(label("瑜珈・伸展", "分／週"), train("mind", 0)), row(label("睡眠", "小時／晚"), train("sleep", 1))));
  $("bodyNote").textContent = note;
}

// no-cache：每次都向伺服器確認版本，避免瀏覽器拿舊數據配新程式
Promise.all(["data.json", "figure/tracks.json"].map(u => fetch(u, {cache: "no-cache"}).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); }))).then(([all, t]) => {
  data = all.home;
  tracks = t;
  $("units").replaceChildren(...Object.entries(UNITS).map(([k, u]) => {
    const b = el("button", {type: "button", "data-unit": k, "aria-label": `以${u.name}為單位`}, u.name);
    b.addEventListener("click", () => { stopTour(); choose(k); });
    return b;
  }));
  $("prev").addEventListener("click", () => { stopTour(); choose(unit, at - 1); });
  $("next").addEventListener("click", () => { stopTour(); choose(unit, at + 1); });
  inbody();
  const wanted = location.hash.slice(1);
  if (MODES[wanted]) touring = false;
  tourLabel();
  if (MODES[wanted]) mode = wanted;
  choose("year");
  if (!still.matches) requestAnimationFrame(draw);
  $("tour").hidden = still.matches;
  $("tour").addEventListener("click", () => { touring = !touring; tourStart = performance.now(); tourLabel(); });
  addEventListener("hashchange", () => { const id = location.hash.slice(1); if (MODES[id] && id !== mode) { stopTour(); setMode(id); } });
  addEventListener("resize", () => { shown = -1; panel(mode); if (still.matches) requestAnimationFrame(draw); });
}).catch(error => {
  console.error(error);
  $("period").textContent = "數據讀取失敗，請重新整理頁面";
});
