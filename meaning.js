"use strict";
{
const $ = id => document.getElementById(id);
const NS = "http://www.w3.org/2000/svg", NEW = "2026-02";   // 開啟進階監測後的第一個完整月份
const num = (v, d = 0) => v.toFixed(d);
const make = (tag, at, parent, text) => {
  const n = document.createElementNS(NS, tag);
  for (const k in at) n.setAttribute(k, at[k]);
  if (text != null) n.textContent = text;
  parent?.append(n);
  return n;
};
const month = k => `${k.slice(0, 4)} 年 ${+k.slice(5)} 月`;
const season = k => `${k.slice(2, 4)} 年第 ${k.slice(6)} 季`;
const tip = $("tip");
const hint = (node, text) => {
  node.setAttribute("tabindex", 0);
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", text);
  const show = () => { const r = node.getBoundingClientRect(); tip.textContent = text; tip.hidden = false;
    const half = tip.offsetWidth / 2 + 8; tip.style.left = `${Math.min(innerWidth - half, Math.max(half, r.x + r.width / 2))}px`; tip.style.top = `${Math.max(50, r.y)}px`; };
  for (const e of ["pointerenter", "focus"]) node.addEventListener(e, show);
  for (const e of ["pointerleave", "blur"]) node.addEventListener(e, () => { tip.hidden = true; });
};
const frame = (id, height) => {
  const box = $(id), width = box.clientWidth;
  box.replaceChildren();
  return [make("svg", {viewBox: `0 0 ${width} ${height}`, height}, box), width];
};

// 折線：lines 是 [{key, name, color, digits}]，mark 之前之後不連線
function line(id, rows, lines, {height = 250, ticks, label, mark, say}) {
  const [s, w] = frame(id, height), l = 34, r = 74, t = 14, b = 26, W = w - l - r, H = height - t - b;
  const lo = ticks[0], hi = ticks.at(-1), step = W / (rows.length - 1);
  const X = i => l + step * i, Y = v => t + H * (1 - (v - lo) / (hi - lo));
  for (const v of ticks) { make("line", {class: "grid", x1: l, x2: l + W, y1: Y(v), y2: Y(v)}, s); make("text", {x: l - 8, y: Y(v) + 4, "text-anchor": "end"}, s, v); }
  const cut = mark ? rows.findIndex(q => q.k === mark) : -1;
  if (cut > 0) {
    const x = X(cut - .5);
    make("line", {x1: x, x2: x, y1: t, y2: t + H, stroke: "var(--sub)", "stroke-dasharray": "3 4"}, s);
    make("text", {x: x - 6, y: t + 10, "text-anchor": "end"}, s, "開啟進階監測");
  }
  rows.forEach((q, i) => { const text = label(q, i, w); if (text) make("text", {x: X(i), y: height - 5, "text-anchor": "middle"}, s, text); });
  const ends = lines.map(c => Y(rows.at(-1)[c.key]));
  lines.forEach((c, n) => {
    let d = "", pen = false;
    rows.forEach((q, i) => { const v = q[c.key]; if (v == null) { pen = false; return; } d += `${pen && i !== cut ? "L" : "M"}${X(i)},${Y(v)}`; pen = true; });
    make("path", {d, fill: "none", stroke: c.color, "stroke-width": 2.5, "stroke-linejoin": "round", "stroke-linecap": "round"}, s);
    make("circle", {cx: X(rows.length - 1), cy: ends[n], r: 4.5, fill: c.color}, s);
    make("text", {class: "v", x: X(rows.length - 1) + 10, y: ends[n] + 5}, s, `${c.name} ${num(rows.at(-1)[c.key], c.digits)}`.trim());
  });
  rows.forEach((q, i) => { if (lines.some(c => q[c.key] != null)) hint(make("rect", {class: "hit", x: X(i) - step / 2, y: t, width: step, height: H}, s), say(q)); });
}
const byYear = (q, i, w) => { const m = +q.k.slice(5); return m === 1 ? q.k.slice(0, 4) : (w > 420 ? m % 3 === 1 : m === 7) ? `${m} 月` : ""; };

function body(records) {
  const [s, w] = frame("cBody", 260), first = records[0], last = records.at(-1), scale = (w - 4) / 62;
  [first, last].forEach((q, n) => {
    const y = 24 + n * 118, fat = q.weight * q.fat / 100, parts = [["骨骼肌", q.muscle, "#106775", "#fff"], ["脂肪", fat, "#eab968", "#112e38"], ["骨骼、水分和器官", q.weight - q.muscle - fat, "#d9e4e5", "#112e38"]];
    make("text", {x: 0, y: y - 7}, s, `${month(q.date.slice(0, 7))}，體重 ${num(q.weight, 1)}`);
    let x = 0;
    for (const [name, v, fill, ink] of parts) {
      const width = v * scale - 2;
      make("rect", {x, y, width, height: 62, rx: 3, fill}, s);
      make("text", {x: x + 10, y: y + 26, style: `fill:${ink}`}, s, w < 430 && name.length > 4 ? "其他" : name);
      make("text", {x: x + 10, y: y + 49, style: `fill:${ink};font-size:20px;font-weight:650`}, s, num(v, 1));
      hint(make("rect", {class: "hit", x, y, width, height: 62}, s), `${name} ${num(v, 1)} 公斤`);
      x += v * scale;
    }
  });
  make("text", {x: 0, y: 236}, s, "脂肪由體重乘以體脂率算出");
  const fat = q => q.weight * q.fat / 100;
  $("plantText").textContent = `從 ${month(first.date.slice(0, 7))}到 ${month(last.date.slice(0, 7))}，骨骼肌多了 ${num(last.muscle - first.muscle, 1)} 公斤，脂肪少了 ${num(fat(first) - fat(last), 1)} 公斤，內臟脂肪從 ${first.visceral} 級降到 ${last.visceral} 級。體重計只會告訴我少了 ${num(first.weight - last.weight, 1)} 公斤，真正的改變它看不到。`;
}

// 誤差 ±9.8 出自 Molina-Garcia 2022；參考值 31.9、37.8、45.0 出自 Kaminsky 2015
function vo2(rows) {
  const [s, w] = frame("cVo2", 230), l = 34, H = 180, t = 10, W = w - l - 8, Y = v => t + H * (1 - (v - 20) / 40), X = i => l + W * (i + .5) / rows.length;
  make("rect", {x: l, y: Y(45), width: W, height: Y(31.9) - Y(45), fill: "#d5e8ea"}, s);
  for (const v of [20, 30, 40, 50, 60]) { make("line", {class: "grid", x1: l, x2: l + W, y1: Y(v), y2: Y(v)}, s); make("text", {x: l - 8, y: Y(v) + 4, "text-anchor": "end"}, s, v); }
  rows.forEach(([k, v], i) => {
    make("line", {x1: X(i), x2: X(i), y1: Y(v - 9.8), y2: Y(v + 9.8), stroke: "var(--gold)", "stroke-width": 2}, s);
    make("circle", {cx: X(i), cy: Y(v), r: 6, fill: "var(--gold)"}, s);
    make("text", {class: "v", x: X(i) + 11, y: Y(v) + 5}, s, v);
    make("text", {x: X(i), y: 222, "text-anchor": "middle"}, s, `${k.slice(2, 4)}/${+k.slice(5)}`);
    hint(make("rect", {class: "hit", x: X(i) - 26, y: t, width: 52, height: H}, s), `${month(k)}，估計 ${v}，可能在 ${num(v - 9.8)} 到 ${num(v + 9.8)} 之間`);
  });
}

function spread(rows) {
  const all = new Map(rows), lo = rows[0][0], hi = rows.at(-1)[0], [s, w] = frame("cSpread", 220), H = 165, t = 20, band = w / (hi - lo + 1), top = Math.max(...all.values());
  for (let v = lo; v <= hi; v++) {
    const n = all.get(v) || 0, x = band * (v - lo), h = Math.max(n ? 4 : 0, H * n / top);
    make("rect", {x: x + 1, y: t + H - h, width: band - 2, height: h, rx: Math.min(3, h / 2), fill: v >= 60 ? "var(--gold)" : "var(--bar)"}, s);
    if (v % 5 === 0) make("text", {x: x + band / 2, y: 206, "text-anchor": "middle"}, s, v);
    if (n) hint(make("rect", {class: "hit", x, y: t, width: band, height: H}, s), `${v} 下，${n} 晚`);
  }
  make("line", {class: "grid", x1: 0, x2: w, y1: t + H, y2: t + H}, s);
  const total = rows.reduce((a, [, n]) => a + n, 0), usual = rows.reduce((a, [v, n]) => a + (v >= 50 && v <= 57 ? n : 0), 0);
  return {total, share: 100 * usual / total};
}

// 人物圖上的四個位置，單位是圖片寬高的比例
const SPOTS = {"c-night": [.44, .035], "c-road": [.47, .27], "c-trip": [.58, .3], "c-plant": [.42, .62]};
function leads() {
  const map = document.querySelector(".map"), svg = $("leads"), img = map.querySelector("img"), box = map.getBoundingClientRect(), p = img.getBoundingClientRect();
  svg.replaceChildren();
  for (const [cls, [fx, fy]] of Object.entries(SPOTS)) {
    const c = map.querySelector(`.${cls}`).getBoundingClientRect(), left = c.x < p.x + p.width / 2 && cls !== "c-night" && cls !== "c-trip";
    const x1 = (left ? c.right : c.left) - box.x, y1 = c.y + c.height / 2 - box.y, x2 = p.x + p.width * fx - box.x, y2 = p.y + p.height * fy - box.y;
    make("path", {d: `M${x1},${y1}L${x2},${y2}`}, svg);
    make("circle", {cx: x2, cy: y2, r: 6}, svg);
  }
}

function cradle() {
  const s = $("cradle"), n = 5, r = 13;
  make("line", {x1: 60, x2: 240, y1: 12, y2: 12, "stroke-width": 4, "stroke-linecap": "round"}, s);
  for (let i = 0; i < n; i++) {
    const x = 150 + (i - 2) * 2 * r, g = make("g", {class: `sw ${i === 0 ? "a" : i === n - 1 ? "b" : ""}`, style: `--x:${x}px`}, s);
    make("line", {x1: x, x2: x, y1: 12, y2: 95}, g);
    make("circle", {cx: x, cy: 100, r: r - .5}, g);
  }
}

const load = u => fetch(u, {cache: "no-cache"}).then(r => { if (!r.ok) throw new Error(r.status); return r.json(); });
Promise.all(["story.json", "inbody.json"].map(load)).then(([d, inbody]) => {
  const M = d.months, avg = (key, from, to) => { const v = M.filter(m => m.k >= from && m.k <= to && m[key] != null).map(m => m[key]); return v.reduce((a, b) => a + b, 0) / v.length; };
  const last3 = M.at(-3).k, end = M.at(-1).k;
  const draw = () => {
    body(inbody.records);
    line("cStep", d.steps, [{key: "peak", name: "", color: "var(--accent)", digits: 0}], {height: 210, ticks: [140, 150, 160], label: (q, i, w) => w < 420 && i % 2 ? "" : `${q.k.slice(2, 4)}Q${q.k.slice(6)}`, say: q => `${season(q.k)}，${num(q.peak)}（${q.n} 堂課）`});
    vo2(d.vo2);
    line("cRest", M, [{key: "rest", name: "安靜", color: "var(--accent)", digits: 0}, {key: "low", name: "最低", color: "var(--gold)", digits: 0}], {height: 300, ticks: [40, 45, 50, 55, 60, 65], label: byYear, mark: NEW, say: q => `${month(q.k)}，安靜 ${num(q.rest, 1)}，最低 ${num(q.low, 1)}`});
    const sp = spread(d.spread);
    line("cSleep", M, [{key: "sleep", name: "", color: "var(--bar)", digits: 0}], {height: 200, ticks: [50, 55, 60], label: byYear, say: q => `${month(q.k)}，${num(q.sleep, 1)}`});
    $("nightText").textContent = `睡著之後沒有工作、沒有咖啡，也沒有運動，心率最能反映身體自己的狀態。${sp.total} 晚裡，有 ${num(sp.share)}% 落在 50 到 57 下，所以一旦跳出這個範圍就很明顯。長期來看，每月平均也從 2025 年初的 ${num(avg("sleep", "2025-01", "2025-03"))} 下，降到最近三個月的 ${num(avg("sleep", last3, end))} 下。`;
    leads();
  };
  const S = d.steps, high = S.reduce((a, b) => b.peak > a.peak ? b : a);
  $("roadText").textContent = `手環上的最大攝氧量只有五筆，我更相信自己的課表：上同一類踏步課程，最高心率的中位數從 ${season(high.k)}的 ${num(high.peak)} 下，降到 ${season(S.at(-1).k)}的 ${num(S.at(-1).peak)} 下。2025 年第 1 季只有 ${S[0].n} 堂課，心率也不高，所以要看的是後面這段。做差不多的事，心臟不必跳那麼快，通常代表公路變寬了。`;
  $("tripText").textContent = `我的安靜心率看起來從 ${num(avg("rest", "2025-01", "2025-03"))} 下降到 ${num(avg("rest", last3, end))} 下，但其中約 4 下，是 2026 年 1 月下旬一週之內突然掉的。那時我開啟了手環的進階監測，量得比以前密集，所以這 4 下不能算成進步。每日最低心率比較平順：2025 年從 ${num(avg("low", "2025-01", "2025-03"))} 降到 ${num(avg("low", "2025-10", "2025-12"))}，那之後又從 ${num(avg("low", "2026-02", "2026-04"))} 降到 ${num(avg("low", last3, end))}。`;
  const t = d.tally;
  $("tallyTitle").textContent = `連續運動${M.length >= 24 ? ["兩", "三", "四", "五"][Math.floor(M.length / 12) - 2] + "年" : ` ${M.length} 個月`}`;
  for (const [value, unit, text] of [[d.sessions, "次", "2025 年 1 月起的次數"], [t.weeks, "週", "沒有一週中斷"], [t.days, "天", `有運動，最近一年只休息 ${t.off} 天`], [t.hours, "小時", "全部的運動時間"]]) {
    const box = document.createElement("div"), dt = document.createElement("dt"), dd = document.createElement("dd"), b = document.createElement("b");
    dt.textContent = text; b.textContent = value; dd.append(b, unit); box.append(dt, dd); $("tally").append(box);
  }
  $("endText").textContent = `這 ${M.length} 個月裡，運動最少的一個月也有 ${d.fewest} 次。數字會起伏，量法會改，但運動這件事沒有停過。`;
  cradle();
  draw();
  $(location.hash.slice(1))?.scrollIntoView();   // 圖表畫好之後版面才定下來
  document.querySelector(".map img").addEventListener("load", leads);
  let w = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== w) { w = innerWidth; draw(); } });
}).catch(() => { $("plantText").textContent = "數據暫時讀不到，請重新整理看看。"; });
}
