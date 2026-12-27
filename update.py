#!/usr/bin/env python3
"""把小米運動健康（Mi Fitness）的匯出檔彙整成 data.json。

用法：python update.py "放匯出資料夾的位置"

會找出該位置底下所有匯出檔，重複的紀錄以最後更新的為準。
data.json 只有每週與每月的統計，不含帳號、裝置編號、逐日數值或作息時間。
"""
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

START = date(2024, 12, 30)  # 從這天起才有連續配戴的紀錄
MIN_DAYS = 4                # 少於 4 天的週或月不輸出，避免彙總值等於單日明細
MIN_SESSION = 5 * 60        # 不到 5 分鐘的運動視為誤觸
MAX_INDOOR = 3 * 3600       # 室內運動超過 3 小時視為忘了按停止
SLEEP_GOAL = 7 * 60

CATEGORIES = {
    "step": {"step_training", "stepper"},
    "bike": {"indoor_riding", "spinning_bike"},
    "yoga": {"yoga", "pilates", "flexibility_training", "ballet"},
    "barbell": {"barbell_training"},
    "swim": {"pool_swimming"},
    "outdoor": {"indoor_running", "outdoor_running", "outdoor_walking",
                "outdoor_hiking", "outdoor_riding"},
}
CATEGORY_OF = {key: cat for cat, keys in CATEGORIES.items() for key in keys}
OUTDOOR = {"outdoor_running", "outdoor_walking", "outdoor_hiking", "outdoor_riding"}


def read_latest(root, suffix, key_fields):
    """讀取所有同類檔案，同一筆紀錄只留 UpdateTime 最新的版本。"""
    rows = {}
    files = sorted(Path(root).rglob(f"*{suffix}"))
    if not files:
        sys.exit(f"找不到 {suffix}，請確認匯出資料夾的位置")
    for path in files:
        with open(path, encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                key = tuple(row[k] for k in key_fields)
                if key not in rows or int(row["UpdateTime"]) >= int(rows[key]["UpdateTime"]):
                    rows[key] = row
    return list(rows.values())


def load_daily(root):
    daily = defaultdict(dict)
    for row in read_latest(root, "hlth_center_aggregated_fitness_data.csv",
                           ("Tag", "Key", "Time")):
        if row["Tag"] == "daily_report":
            day = datetime.fromtimestamp(int(row["Time"]), timezone.utc).date()
            daily[row["Key"]][day] = json.loads(row["Value"])
    return daily


def drop_overlaps(segments):
    """兩支手環同時記錄同一段睡眠時，只留較長的那一段。"""
    kept = []
    for seg in sorted(segments, key=lambda s: -s["duration"]):
        if all(seg["wake_up_time"] <= k["bedtime"] or seg["bedtime"] >= k["wake_up_time"]
               for k in kept):
            kept.append(seg)
    return kept


def summarise_night(value):
    segments = drop_overlaps(value["segment_details"])
    main = [s for s in segments if s["sleep_deep_duration"] + s["sleep_light_duration"] > 0]
    total = lambda field, segs: sum(s[field] for s in segs)
    return {
        "night": total("duration", main),
        "nap": total("duration", segments) - total("duration", main),
        "deep": total("sleep_deep_duration", main),
        "light": total("sleep_light_duration", main),
        "rem": total("sleep_rem_duration", main),
    }


def load_workouts(root):
    rows = read_latest(root, "hlth_center_sport_record.csv", ("Sid", "Key", "Time"))
    main_device = Counter(r["Sid"] for r in rows).most_common(1)[0][0]
    items = []
    for row in rows:
        v = json.loads(row["Value"])
        local = datetime.fromtimestamp(
            v["start_time"] + v["timezone"] * 900, timezone.utc).date()
        items.append({"device": row["Sid"], "key": row["Key"], "day": local,
                      "start": v["start_time"], "end": v["end_time"],
                      "seconds": v["duration"]})

    # 兩支手環同時記錄時，重疊超過一半就只留主要那支的紀錄
    items.sort(key=lambda w: (w["device"] != main_device, w["start"]))
    kept = []
    for w in items:
        duplicate = any(
            k["device"] != w["device"]
            and min(k["end"], w["end"]) - max(k["start"], w["start"])
            > 0.5 * min(k["end"] - k["start"], w["end"] - w["start"])
            for k in kept)
        if not duplicate:
            kept.append(w)
    kept = [w for w in kept if w["seconds"] >= MIN_SESSION]

    # 忘了按停止的紀錄仍算一次運動，時間改用同類運動的中位數
    by_key = defaultdict(list)
    for w in kept:
        by_key[w["key"]].append(w["seconds"])
    capped = 0
    for w in kept:
        if w["key"] not in OUTDOOR and w["seconds"] > MAX_INDOOR:
            normal = [s for s in by_key[w["key"]] if s <= MAX_INDOOR]
            w["seconds"] = statistics.median(normal) if normal else 3600
            capped += 1
    print(f"運動 {len(rows)} 筆，去除重複與誤觸後 {len(kept)} 筆，修正時間 {capped} 筆")
    return kept


def mean(values, digits=None):
    values = list(values)
    return round(statistics.fmean(values), digits) if values else None


def summarise(label, first, days, daily, nights, workouts):
    worn = [d for d in days if d in daily["steps"]]
    if len(worn) < MIN_DAYS:
        return None
    slept = [nights[d] for d in days if d in nights]
    main = [n for n in slept if n["night"] > 0]
    staged = [n for n in main if n["rem"] > 0]
    rhr = [daily["heart_rate"][d]["avg_rhr"] for d in worn if d in daily["heart_rate"]]
    rhr = [x for x in rhr if x > 0]
    row = {
        "k": label, "start": first.isoformat(), "days": len(worn),
        "steps": mean(daily["steps"][d]["steps"] for d in worn),
        "active": round(sum(daily["intensity"].get(d, {}).get("duration", 0)
                            for d in worn) / len(worn) * 7),
        "rhr": mean(rhr, 1) if len(rhr) >= MIN_DAYS else None,
        "nights": len(main), "night": None, "nap": None, "goal": None,
        "deep": None, "light": None, "rem": None,
    }
    if len(main) >= MIN_DAYS:
        row["night"] = mean(n["night"] for n in main)
        row["nap"] = mean(n["nap"] for n in slept)
        row["goal"] = round(100 * sum(n["night"] >= SLEEP_GOAL for n in main) / len(main))
    # 手環 2026 年 1 月下旬才開始分辨快速動眼期；多數晚上有資料才輸出
    if len(staged) >= MIN_DAYS and len(staged) > 0.8 * len(main):
        for stage in ("deep", "light", "rem"):
            row[stage] = mean(n[stage] for n in staged)
    span = set(days)
    sports = {}
    for w in workouts:
        if w["day"] in span:
            item = sports.setdefault(CATEGORY_OF.get(w["key"], "other"), [0, 0])
            item[0] += 1
            item[1] += w["seconds"] / 60
    row["sports"] = {c: [n, round(m)] for c, (n, m) in sports.items()}
    return row


def build(root):
    daily = load_daily(root)
    # 匯出當天通常還沒過完，不列入
    last = max(daily["steps"]) - timedelta(days=1)
    nights = {d: summarise_night(v) for d, v in daily["sleep"].items()}
    workouts = load_workouts(root)
    weeks, months = defaultdict(list), defaultdict(list)
    day = START
    while day <= last:
        weeks[day - timedelta(days=day.weekday())].append(day)
        if day.year >= 2025:
            months[day.replace(day=1)].append(day)
        day += timedelta(days=1)

    def rows(groups, label):
        out = [summarise(label(first), first, days, daily, nights, workouts)
               for first, days in sorted(groups.items())]
        return [r for r in out if r]

    return {
        "through": last.isoformat(),
        "month": rows(months, lambda d: d.strftime("%Y-%m")),
        "week": rows(weeks, lambda d: "%d-W%02d" % d.isocalendar()[:2]),
    }


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    result = build(sys.argv[1])
    target = Path(__file__).with_name("data.json")
    target.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
                      encoding="utf-8")
    print(f"已更新 {target.name}：{len(result['month'])} 個月、{len(result['week'])} 週，"
          f"資料到 {result['through']}")
