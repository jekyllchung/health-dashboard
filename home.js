"use strict";
const $ = id => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg";
const num = (v, d = 0) => v == null ? "–" : v.toLocaleString("zh-TW", {minimumFractionDigits: d, maximumFractionDigits: d});
const signed = (v, d) => (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), d);
const still = matchMedia("(prefers-reduced-motion: reduce)");
const TOUR_MS = 11000;

// loop 會首尾相接；其餘的動作來回播放，hold 是兩端停留的毫秒數
const CLIPS = {
  sleep: {ms: 2600, hold: [500, 500], alt: "仰睡的人，身體裡是夜晚的山林"},
  deadlift: {ms: 1250, hold: [550, 700], alt: "做硬舉的人，身體裡是山稜"},
  step: {name: "踏板", ms: 620, hold: [90, 180], alt: "踩上踏板並抬膝的人"},
  bike: {name: "飛輪", ms: 1000, loop: true, alt: "騎飛輪的人"},
  ubound: {name: "Ubound", ms: 1300, loop: true, alt: "在彈跳床上抬膝的人"},
  strong: {name: "Strong Nation", ms: 330, hold: [420, 200], alt: "出拳的人"},
  tree: {name: "樹式", ms: 1500, hold: [350, 3600], alt: "做瑜珈樹式的人，身體裡是晨光中的山林"},
  warrior: {name: "戰士式", ms: 1500, hold: [350, 3600], alt: "做瑜珈戰士二式的人"},
};
const MODES = {
  sleep: {name: "睡眠", clips: ["sleep"], unit: "小時／晚", digits: 1, target: 7, value: x => x.sleep.hours, trend: "每晚睡眠，單位為小時"},
  strength: {name: "阻力運動", clips: ["deadlift"], unit: "次／週", digits: 1, target: 2, value: x => x.strength.times, trend: "每週槓鈴次數"},
  aerobic: {name: "有氧運動", clips: ["step", "bike", "ubound", "strong"], unit: "分／週", digits: 0, target: 150, value: x => x.aerobic.minutes, trend: "每週有氧時間，單位為分鐘"},
  mind: {name: "身心運動", clips: ["tree", "warrior"], unit: "分／週", digits: 0, value: x => x.mind.minutes, trend: "每週瑜珈與伸展時間，單位為分鐘"},
};
const ids = Object.keys(MODES);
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
const met = (id, x = data.now) => !MODES[id].target || MODES[id].value(x) >= MODES[id].target;

function load(name) {
  if (frames[name]) return frames[name];
  const n = tracks[name].head.length;
  const list = Array.from({length: n}, (_, i) => {
    const image = new Image();
    image.src = `figure/${name}-${String(i).padStart(2, "0")}.webp?v=4`;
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
  const {now, inbody} = data, last = inbody.records.at(-1), sport = data.details12;
  const count = keys => keys.reduce((s, k) => s + (sport[k]?.[0] || 0), 0);
  const heart = [`${now.aerobic.hr}`, "有氧平均心率"];
  // 踏板、Ubound、Strong Nation 在手環上都記成踏步，分不開，所以三個畫面顯示同一個合計
  const steps = [`${count(["step_training", "stepper"])} 次`, "近一年踏步類合計"];
  return {
    sleep: [["head", [20, 27], `${now.sleep.stages[0]}% 深睡`, `${now.sleep.stages[1]}% 快速動眼期`], ["heart", [66, 30], num(now.rhr, 1), "靜止心率"]],
    deadlift: [["arm", [17, 24], `${num(inbody.arms.left.standard)}–${num(inbody.arms.right.standard)}%`, "手臂肌肉占標準"], ["heart", [82, 20], `${last.muscle} kg`, "骨骼肌"]],
    step: [["heart", [18, 24], ...heart], ["thighL", [84, 46], ...steps]],
    bike: [["heart", [18, 24], ...heart], ["thigh", [15, 62], `${count(["indoor_riding", "spinning_bike"])} 次`, "近 12 個月飛輪"]],
    ubound: [["heart", [18, 26], ...heart], ["thighL", [84, 40], ...steps]],
    strong: [["heart", [16, 26], ...heart], ["thighL", [84, 64], ...steps]],
    tree: [["heart", [17, 40], `${now.mind.hr}`, "平均心率"], ["thighL", [84, 44], `${num(now.mind.times, 1)} 次`, "每週瑜珈・伸展"]],
    warrior: [["head", [22, 18], `${now.mind.hr}`, "平均心率"], ["thighL", [84, 22], `${num(now.mind.times, 1)} 次`, "每週瑜珈・伸展"]],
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
function draw(now) {
  const i = frameAt(clip, now - clipStart), image = load(clip)[i];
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
  if (touring && !document.hidden && now - tourStart > TOUR_MS) setMode(ids[(ids.indexOf(mode) + 1) % ids.length], now);
  if (!still.matches) {
    // 沒有手動選動作時，同一類的動作輪流出現
    const list = MODES[mode].clips, turn = Math.floor((now - tourStart) / (TOUR_MS / list.length)) % list.length;
    if (touring && list[turn] !== clip) setClip(list[turn]);
  }
  if (!still.matches || shown < 0) requestAnimationFrame(draw);
}

function ring() {
  const m = MODES[mode], part = m.target ? Math.min(1, m.value(data.now) / m.target) : 0, root = $("ring");
  root.replaceChildren();
  svg("circle", {class: "base", cx: 50, cy: 50, r: 41}, root);
  for (let i = 0; i < 120; i++) {
    const a = i / 60 * Math.PI - Math.PI / 2, on = i < Math.round(part * 120), r = on ? 44.6 : i % 10 ? 42.6 : 43.6;
    svg("line", {class: on ? "on" : "tick", x1: 50 + 42 * Math.cos(a), y1: 50 + 42 * Math.sin(a), x2: 50 + r * Math.cos(a), y2: 50 + r * Math.sin(a)}, root);
  }
  $("ringNote").textContent = m.target ? `外圈金色是達成目標的比例：${num(100 * m.value(data.now) / m.target)}%` : "這一類沒有通用的時間目標";
}

function trend(id) {
  const m = MODES[id], rows = data.trend, W = $("panel").clientWidth, H = 112, top = Math.max(m.target || 0, ...rows.map(r => r[id])) * 1.08;
  const Y = v => 92 - 86 * v / top, band = W / rows.length;
  const box = document.createElementNS(NS, "svg");
  box.setAttribute("viewBox", `0 0 ${W} ${H}`);
  box.setAttribute("role", "img");
  box.setAttribute("aria-label", `${m.trend}：${rows.map(r => `${r.k} ${num(r[id], m.digits)}`).join("，")}`);
  rows.forEach((r, i) => {
    const g = svg("g", {}, box);
    svg("title", {}, g, `${r.k.replace("-", " 年 ").replace(/ 0/, " ")} 月：${num(r[id], m.digits)} ${m.unit}`);
    svg("rect", {x: band * i, y: 0, width: band, height: 92, style: "fill:transparent"}, g);
    svg("rect", {class: i >= rows.length - 3 ? "now" : "", x: band * i + band * .15, y: Y(r[id]), width: band * .7, height: 92 - Y(r[id]), rx: 2}, g);
    if (r.k.endsWith("-01") || i === rows.length - 1) svg("text", {x: band * i + (i ? band / 2 : 2), y: 108, "text-anchor": i ? i === rows.length - 1 ? "end" : "middle" : "start"}, box, i === rows.length - 1 ? `${+r.k.slice(5)} 月` : `${r.k.slice(0, 4)}/1`);
  });
  if (m.target) svg("line", {x1: 0, x2: W, y1: Y(m.target), y2: Y(m.target)}, box);
  return el("div", {class: "trend"}, el("p", {}, `${m.trend}${m.target ? "，虛線是目標" : ""}，金色是最近 3 個月`), box);
}

function panel(id) {
  const {now, before, recent} = data, m = MODES[id], gap = m.value(now) - m.value(before);
  const change = `比前一年${gap >= 0 ? "多" : "少"} `;
  const text = {
    sleep: () => [met(id) ? "睡眠達到 7 小時" : `每晚還差 ${num((m.target - now.sleep.hours) * 60)} 分鐘`,
      `${change}${num(Math.abs(gap), 1)} 小時。成人建議每晚至少 7 小時。`,
      [["睡滿 7 小時的晚上", `${now.sleep.goal}%`], ["近 90 天平均", `${num(recent.sleep.hours, 1)} 小時`], ["靜止心率", `${num(now.rhr, 1)} 下／分`]]],
    strength: () => [recent.strength.times < now.strength.times * .75 ? `近 90 天掉到每週 ${num(recent.strength.times, 1)} 次` : met(id) ? "每週練到兩次了" : `每週還差 ${num(m.target - now.strength.times, 1)} 次`,
      `${change}${num(Math.abs(gap), 1)} 次。WHO 建議每週至少 2 天肌力訓練，這裡只算槓鈴。`,
      [["離目標", met(id) ? "已達標" : `差 ${num(m.target - now.strength.times, 1)} 次／週`], ["每次時間", `${num(now.strength.minutes / now.strength.times)} 分`], ["每週時間", `${num(now.strength.minutes)} 分`]]],
    aerobic: () => {
      const names = {踏步類: ["step_training", "stepper"], 飛輪: ["indoor_riding", "spinning_bike"], 跑步: ["indoor_running", "outdoor_running"], 游泳: ["pool_swimming"]};
      const top = Object.entries(names).map(([k, v]) => [k, v.reduce((s, x) => s + (data.details12[x]?.[1] || 0), 0) / 60]).sort((a, b) => b[1] - a[1]).slice(0, 3);
      return [met(id) ? `是建議量的 ${num(now.aerobic.minutes / m.target, 1)} 倍` : `每週還差 ${num(m.target - now.aerobic.minutes)} 分鐘`,
        `${change}${num(Math.abs(gap))} 分鐘。WHO 建議每週至少 150 分鐘中等強度有氧。`,
        top.map(([k, h]) => [`${k}，近 12 個月`, `${num(h)} 小時`])];
    },
    mind: () => [`每週 ${num(now.mind.times, 1)} 次，讓身體慢下來`,
      `${change}${num(Math.abs(gap))} 分鐘。包含瑜珈、皮拉提斯和伸展。`,
      [["近 90 天平均", `${num(recent.mind.minutes)} 分／週`], ["平均心率", `${now.mind.hr} 下／分`], ["有氧時心率", `${now.aerobic.hr} 下／分`]]],
  }[id]();
  const facts = el("dl", {class: "facts"}, ...text[2].map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", {}, v))));
  $("panel").replaceChildren(el("h2", {}, text[0]), el("p", {}, text[1]), facts, ...(id === "aerobic" ? [el("p", {class: "remark"}, "踏板、Ubound 和 Strong Nation 在手環上都記成踏步，所以踏步類是三項合計。")] : []), trend(id));
  $("panel").setAttribute("aria-labelledby", `mode-${id}`);
}

function setMode(id, now = performance.now()) {
  mode = id;
  tourStart = now;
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

function modes() {
  $("modes").replaceChildren(...ids.map(id => {
    const m = MODES[id], ok = met(id);
    const state = m.target ? el("em", {class: ok ? "" : "short"}, ok ? "✓ 達標" : "▲ 未達標") : null;
    const b = el("button", {type: "button", role: "tab", id: `mode-${id}`, "aria-controls": "panel"},
      el("span", {}, m.name, state), el("b", {}, num(m.value(data.now), m.digits), el("small", {}, m.unit)));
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
  const good = ids.filter(id => MODES[id].target && met(id)), short = ids.filter(id => !met(id));
  const join = list => list.map(id => MODES[id].name.replace("運動", "")).join("和");
  $("headline").replaceChildren(...(short.length && good.length ? [`${join(good)}達標了，`, el("span", {}, `${join(short)}還差一點`)]
    : short.length ? [`${join(short)}都還差一點`] : ["三個目標都達標了"]));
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
  data = {...all.home, details12: all.details["12"]};
  tracks = t;
  $("period").textContent = `近一年的平均，數據到 ${all.through.replace(/-0?/g, "/")}`;
  modes();
  inbody();
  const wanted = location.hash.slice(1);
  if (MODES[wanted]) touring = false;
  tourLabel();
  setMode(MODES[wanted] ? wanted : "sleep");
  if (!still.matches) requestAnimationFrame(draw);
  $("tour").hidden = still.matches;
  $("tour").addEventListener("click", () => { touring = !touring; tourStart = performance.now(); tourLabel(); });
  addEventListener("hashchange", () => { const id = location.hash.slice(1); if (MODES[id] && id !== mode) { stopTour(); setMode(id); } });
  addEventListener("resize", () => { shown = -1; panel(mode); if (still.matches) requestAnimationFrame(draw); });
}).catch(error => {
  console.error(error);
  $("period").textContent = "數據讀取失敗，請重新整理頁面。";
});
