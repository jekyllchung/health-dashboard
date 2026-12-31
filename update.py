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
MIN_COUNT = 3               # 不到 3 次的運動項目合併成「其他」
MIN_SESSION = 5 * 60        # 不到 5 分鐘的運動視為誤觸
MAX_INDOOR = 3 * 3600       # 室內運動超過 3 小時視為忘了按停止
SLEEP_GOAL = 7 * 60
OTHER_BAND = 15             # 睡眠平均心率比全天最低高出這麼多，視為另一支手環的紀錄
MIN_CLASH = 3               # 和主要手環同時記錄運動達這個次數，判定是別人戴的手環
OWN_LIMIT = 62              # 混到另一支手環的月份裡，睡眠平均心率到這個數字的晚上也不採用
MIN_OWN = 0.5               # 一個月裡自己的晚上不到這個比例，整個月的睡眠都不採用
MIN_COVER = 0.5             # 有睡眠紀錄的晚上不到配戴天數的一半，就不算這段期間的睡眠

CATEGORIES = {
    "step": {"step_training", "stepper"},
    "bike": {"indoor_riding", "spinning_bike"},
    "yoga": {"yoga", "pilates", "flexibility_training", "ballet"},
    "barbell": {"barbell_training"},
    "swim": {"pool_swimming"},
    "outdoor": {"indoor_running", "outdoor_running", "outdoor_walking",
                "outdoor_hiking", "outdoor_riding"},
}
# 入口頁把運動分成三類；不屬於這三類的（例如體感遊戲）只算在完整數據裡
GROUPS = {
    "strength": CATEGORIES["barbell"],
    "aerobic": CATEGORIES["step"] | CATEGORIES["bike"] | CATEGORIES["swim"]
    | CATEGORIES["outdoor"] | {"boxing", "kickboxing", "aerobics", "mixed_aerobics",
                               "high_interval_training", "rope_skipping"},
    "mind": CATEGORIES["yoga"],
}
HOME_SPORTS = {"step": CATEGORIES["step"], "bike": CATEGORIES["bike"],
               "run": {"indoor_running", "outdoor_running"}, "swim": CATEGORIES["swim"]}
CATEGORY_OF = {key: cat for cat, keys in CATEGORIES.items() for key in keys}
ZONES = ("warm_up", "fat_burning", "aerobic", "anaerobic", "extreme")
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
    # 有另一支手環睡眠紀錄的月份
    daily["shared_months"] = {d.replace(day=1) for d in daily["sleep"] if far_above(daily, d)}
    return daily


def other_bands(root):
    """帳號裡可能連過別人的手環。一個人不會同時戴兩支運動，所以用同時記錄的次數判斷。"""
    spans = defaultdict(list)
    for row in read_latest(root, "hlth_center_sport_record.csv", ("Sid", "Key", "Time")):
        v = json.loads(row["Value"])
        spans[row["Sid"]].append((v["start_time"], v["end_time"]))
    main = max(spans, key=lambda s: len(spans[s]))
    return {sid for sid, own in spans.items() if sid != main and sum(
        any(a < d and b > c for c, d in spans[main]) for a, b in own) >= MIN_CLASH}


def mixed_days(root, others, daily):
    """混到別人手環的日子：有那支手環標記的每日紀錄，或當晚的睡眠是那支記的。"""
    days = {d for d in daily["sleep"] if not is_own(daily, d)}
    for row in read_latest(root, "hlth_center_aggregated_fitness_data.csv",
                           ("Sid", "Tag", "Key", "Time")):
        if row["Tag"] == "daily_report" and row["Sid"] in others:
            days.add(datetime.fromtimestamp(int(row["Time"]), timezone.utc).date())
    return days


def is_own(daily, day):
    """那一晚的睡眠是不是自己的手環記的。

    睡著時的平均心率通常比全天最低高 3 到 11 下，別人手環的紀錄會高出 15 下以上，兩群分得很開。
    全天最低也來自那支手環時，差距會變小而漏掉，所以同一個月再加上平均心率的上限。
    """
    beat = night_beat(daily, day)
    return not (far_above(daily, day)
                or beat >= OWN_LIMIT and day.replace(day=1) in daily["shared_months"])


def night_beat(daily, day):
    main = max(daily["sleep"][day]["segment_details"], key=lambda s: s["duration"], default=None)
    return main and main.get("avg_hr") or 0


def far_above(daily, day):
    lowest = daily["heart_rate"].get(day, {}).get("min_hr")
    return bool(lowest) and night_beat(daily, day) - lowest >= OTHER_BAND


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
        "beat": max(main, key=lambda s: s["duration"]).get("avg_hr") if main else None,
        "nap": total("duration", segments) - total("duration", main),
        "deep": total("sleep_deep_duration", main),
        "light": total("sleep_light_duration", main),
        "rem": total("sleep_rem_duration", main),
    }


def own_nights(daily):
    """只留下自己手環的睡眠。匯出檔的每晚睡眠只留一支，混到別人手環太多的月份整月不採用。"""
    kept, seen = {}, defaultdict(list)
    for day, value in daily["sleep"].items():
        own = is_own(daily, day)
        seen[day.replace(day=1)].append(own)
        if own:
            kept[day] = summarise_night(value)
    mixed = {m for m, flags in seen.items() if sum(flags) < MIN_OWN * len(flags)}
    print(f"睡眠 {len(daily['sleep'])} 晚，採用 "
          f"{sum(d.replace(day=1) not in mixed for d in kept)} 晚，"
          f"整月不採用：{', '.join(f'{m:%Y-%m}' for m in sorted(mixed)) or '無'}")
    return {d: n for d, n in kept.items() if d.replace(day=1) not in mixed}


def load_workouts(root, others):
    rows = read_latest(root, "hlth_center_sport_record.csv", ("Sid", "Key", "Time"))
    total = len(rows)
    rows = [r for r in rows if r["Sid"] not in others]
    main_device = Counter(r["Sid"] for r in rows).most_common(1)[0][0]
    items = []
    for row in rows:
        v = json.loads(row["Value"])
        local = datetime.fromtimestamp(
            v["start_time"] + v["timezone"] * 900, timezone.utc).date()
        items.append({"device": row["Sid"], "key": row["Key"], "day": local,
                      "start": v["start_time"], "end": v["end_time"],
                      "seconds": v["duration"], "kcal": v.get("calories") or 0,
                      "hr": v.get("avg_hrm") or 0, "peak": v.get("max_hrm") or 0,
                      "vo2": v.get("vo2_max") or 0, "load": v.get("train_load") or 0,
                      "metres": v.get("distance") or 0,
                      "zones": [v.get(f"hrm_{z}_duration") or 0 for z in ZONES]})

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
            ratio = (statistics.median(normal) if normal else 3600) / w["seconds"]
            for field in ("seconds", "kcal", "load"):
                w[field] *= ratio
            w["zones"] = [z * ratio for z in w["zones"]]
            capped += 1
    print(f"運動 {total} 筆，去除別人手環、重複與誤觸後 {len(kept)} 筆，修正時間 {capped} 筆")
    return kept


def mean(values, digits=None):
    values = list(values)
    return round(statistics.fmean(values), digits) if values else None


def sport_details(workouts):
    """各項運動的 [次數, 分鐘, 大卡, 有心率的分鐘, 心率×分鐘, 有氧以上的分鐘, 公尺]。

    不到 MIN_COUNT 次的項目併入 other，避免平均值等於單次紀錄。
    """
    counts = Counter(w["key"] for w in workouts)
    out = {}
    for w in workouts:
        item = out.setdefault(w["key"] if counts[w["key"]] >= MIN_COUNT else "other", [0] * 7)
        minutes = w["seconds"] / 60
        item[0] += 1
        item[1] += minutes
        item[2] += w["kcal"]
        if w["hr"]:
            item[3] += minutes
            item[4] += w["hr"] * minutes
            item[5] += sum(w["zones"][2:]) / 60
        item[6] += w["metres"]
    return {k: [round(x) for x in v] for k, v in out.items()}


def clean(days, daily):
    """沒有混到別人手環的日子；不夠多就回傳空的，不拿來算平均。"""
    good = [d for d in days if d not in daily["mixed"]]
    return good if len(good) >= max(MIN_DAYS, MIN_COVER * len(days)) else []


def heart(days, daily, workouts):
    """一段期間的最低、安靜、平均、最高心率；安靜和平均是逐日數值的平均。

    混到別人手環的日子，平均不採用，最高改看自己手環的運動紀錄。最低和安靜心率不受影響。
    """
    days = [d for d in days if d in daily["heart_rate"]]
    beats = {d: daily["heart_rate"][d] for d in days}
    if len(beats) < MIN_DAYS:
        return None
    rest = [b["avg_rhr"] for b in beats.values() if b["avg_rhr"] > 0]
    peaks = [b["max_hr"] for d, b in beats.items() if d not in daily["mixed"]]
    peaks += [min(w["peak"], beats[w["day"]]["max_hr"]) for w in workouts
              if w["day"] in beats and w["day"] in daily["mixed"] and w["peak"]]
    return {"min": min(b["min_hr"] for b in beats.values() if b["min_hr"] > 0),
            "rest": mean(rest, 1) if len(rest) >= MIN_DAYS else None,
            "avg": mean((beats[d]["avg_hr"] for d in clean(days, daily)), 1),
            "max": max(peaks) if peaks else None}


def summarise(label, first, days, daily, nights, workouts):
    worn = [d for d in days if d in daily["steps"]]
    if len(worn) < MIN_DAYS:
        return None
    good = clean(worn, daily)
    slept = [nights[d] for d in days if d in nights]
    main = [n for n in slept if n["night"] > 0]
    staged = [n for n in main if n["rem"] > 0]
    rhr = [daily["heart_rate"][d]["avg_rhr"] for d in worn if d in daily["heart_rate"]]
    rhr = [x for x in rhr if x > 0]
    row = {
        "k": label, "start": first.isoformat(), "days": len(worn),
        "steps": mean(daily["steps"][d]["steps"] for d in good),
        "active": round(sum(daily["intensity"].get(d, {}).get("duration", 0)
                            for d in good) / len(good) * 7) if good else None,
        "rhr": mean(rhr, 1) if len(rhr) >= MIN_DAYS else None,
        "hr": heart(worn, daily, workouts),
        "nights": len(main), "night": None, "nap": None, "goal": None,
        "deep": None, "light": None, "rem": None, "score": None,
    }
    if len(main) >= max(MIN_DAYS, MIN_COVER * len(worn)):
        row["night"] = mean(n["night"] for n in main)
        row["nap"] = mean(n["nap"] for n in slept)
        row["goal"] = round(100 * sum(n["night"] >= SLEEP_GOAL for n in main) / len(main))
        scores = [daily["sleep"][d]["sleep_score"] for d in days
                  if d in nights and nights[d]["night"] > 0]
        row["score"] = mean(x for x in scores if x > 0)
        # 手環 2026 年 1 月下旬才開始分辨快速動眼期，之前都算在淺睡裡；
        # 分辨得出的晚上過半時，只用那些晚上計算
        if len(staged) >= MIN_DAYS and len(staged) >= len(main) / 2:
            for stage in ("deep", "light", "rem"):
                row[stage] = mean(n[stage] for n in staged)
        else:
            row["deep"] = mean(n["deep"] for n in main)
            row["light"] = mean(n["light"] + n["rem"] for n in main)
    span = set(days)
    done = [w for w in workouts if w["day"] in span]
    sports = {}
    for w in done:
        item = sports.setdefault(CATEGORY_OF.get(w["key"], "other"), [0, 0])
        item[0] += 1
        item[1] += w["seconds"] / 60
    row["sports"] = {c: [n, round(m)] for c, (n, m) in sports.items()}
    weekly = 7 / len(worn)
    row["kcal"] = round(sum(w["kcal"] for w in done) * weekly)
    row["load"] = round(sum(w["load"] for w in done) * weekly)
    row["zones"] = [round(sum(w["zones"][i] for w in done) / 60 * weekly)
                    for i in range(len(ZONES))]
    return row


def overview(first, last, daily, nights, workouts):
    """一段期間（含頭尾）的三類運動與睡眠，運動換算成每週。"""
    weeks = ((last - first).days + 1) / 7
    out = {}
    for group, keys in GROUPS.items():
        done = [w for w in workouts if w["key"] in keys and first <= w["day"] <= last]
        beats = [w for w in done if w["hr"]]
        beat_seconds = sum(w["seconds"] for w in beats)
        out[group] = {
            "times": round(len(done) / weeks, 2),
            "minutes": round(sum(w["seconds"] for w in done) / 60 / weeks),
            "hr": round(sum(w["hr"] * w["seconds"] for w in beats) / beat_seconds)
            if beat_seconds else None,
        }
    main = [n for d, n in nights.items() if first <= d <= last and n["night"] > 0]
    staged = [n for n in main if n["rem"] > 0]
    worn = sum(first <= d <= last for d in daily["steps"])
    out["sleep"] = None if len(main) < max(MIN_DAYS, MIN_COVER * worn) else {
        "hours": mean((n["night"] / 60 for n in main), 2),
        "goal": round(100 * sum(n["night"] >= SLEEP_GOAL for n in main) / len(main)),
        "stages": [round(100 * sum(n[s] for n in staged)
                         / sum(n["deep"] + n["rem"] + n["light"] for n in staged))
                   for s in ("deep", "rem", "light")] if len(staged) > len(main) / 2 else None,
    }
    out["heart"] = heart([first + timedelta(days=i) for i in range((last - first).days + 1)], daily, workouts)
    # 入口頁標籤用到的單項運動：[次數, 分鐘]
    out["sports"] = {}
    for name, keys in HOME_SPORTS.items():
        done = [w for w in workouts if w["key"] in keys and first <= w["day"] <= last]
        if done:
            out["sports"][name] = [len(done), round(sum(w["seconds"] for w in done) / 60)]
    return out


def quarter_start(day):
    return date(day.year, (day.month - 1) // 3 * 3 + 1, 1)


# 單位：[期間的第一天, 下一期的第一天, 名稱]
UNITS = {
    "week": (lambda d: d - timedelta(days=d.weekday()), lambda d: d + timedelta(days=7),
             lambda d: "%d-W%02d" % d.isocalendar()[:2]),
    "month": (lambda d: d.replace(day=1), lambda d: (d + timedelta(days=32)).replace(day=1),
              lambda d: d.strftime("%Y-%m")),
    "quarter": (quarter_start, lambda d: quarter_start(d + timedelta(days=95)),
                lambda d: f"{d.year}-Q{(d.month + 2) // 3}"),
    "year": (lambda d: d.replace(month=1, day=1), lambda d: date(d.year + 1, 1, 1),
             lambda d: str(d.year)),
}


def build_periods(last, daily, nights, workouts):
    """入口頁可以切換的每一週、月、季、年；最新一期可能還沒過完。"""
    out = {}
    for unit, (floor, following, label) in UNITS.items():
        rows = []
        first = floor(START)
        if first < START and unit != "week":   # 2024 年只有兩天，從 2025 年開始
            first = following(first)
        while first <= last:
            end = min(following(first) - timedelta(days=1), last)
            days = [first + timedelta(days=i) for i in range((end - first).days + 1)]
            if sum(d in daily["steps"] for d in days) >= MIN_DAYS:
                rows.append({"k": label(first), "start": first.isoformat(), "end": end.isoformat(),
                             "open": end < following(first) - timedelta(days=1),
                             **overview(first, end, daily, nights, workouts)})
            first = following(first)
        out[unit] = rows
    return out


def build_home(last, daily, nights, workouts):
    """入口頁：每週、月、季、年的重點，以及兩次 InBody 之間的運動與睡眠。"""
    body = json.loads(Path(__file__).with_name("inbody.json").read_text(encoding="utf-8"))
    dates = [date.fromisoformat(r["date"]) for r in body["records"]]
    between = [overview(a, b - timedelta(days=1), daily, nights, workouts) if a >= START else None
               for a, b in zip(dates, dates[1:])]
    return {
        "periods": build_periods(last, daily, nights, workouts),
        "inbody": body,
        "between": [b and {"sleep": b["sleep"] and b["sleep"]["hours"], "strength": b["strength"]["times"],
                           "aerobic": b["aerobic"]["minutes"], "mind": b["mind"]["minutes"]}
                    for b in between],
    }


def build_story(last, daily, nights, workouts):
    """「數字的意義」頁：把四種指標整理成每月、每季的彙總。"""
    days = [START + timedelta(days=i) for i in range((last - START).days + 1)]
    months, quarters = defaultdict(list), defaultdict(list)
    for d in days:
        if d.year >= 2025:
            months[d.strftime("%Y-%m")].append(d)
            quarters[UNITS["quarter"][2](d)].append(d)
    rows = []
    for k, group in months.items():
        beats = [daily["heart_rate"][d] for d in group if d in daily["heart_rate"]]
        slept = [nights[d] for d in group if d in nights and nights[d]["beat"]]
        full = len(slept) >= MIN_COVER * len(beats)
        rows.append({
            "k": k, "low": mean((b["min_hr"] for b in beats if b["min_hr"] > 0), 1),
            "rest": mean((b["avg_rhr"] for b in beats if b["avg_rhr"] > 0), 1),
            "sleep": mean((n["beat"] for n in slept), 1) if full else None,
            "deep": round(100 * sum(n["deep"] for n in slept) / sum(n["night"] for n in slept), 1)
            if full else None})
    # 同一類課程才能互相比較，所以只取長度像一堂課的踏步
    steps = []
    for k, group in quarters.items():
        span = set(group)
        done = [w for w in workouts if w["key"] == "step_training" and w["day"] in span
                and w["peak"] and 1800 <= w["seconds"] <= 5400]
        steps.append({"k": k, "n": len(done), "peak": statistics.median(w["peak"] for w in done),
                      "avg": mean((w["hr"] for w in done), 1)})
    # 分期改變之後的睡眠心率分布：每個心率有幾晚
    spread = Counter(nights[d]["beat"] for d in days if d >= date(2026, 2, 1)
                     and d in nights and nights[d]["beat"])
    done = [w for w in workouts if w["day"].year >= 2025]
    per_month = Counter(w["day"].strftime("%Y-%m") for w in done)
    active = {w["day"] for w in done}
    # 到資料最後一週為止，連續幾週每週至少運動一次
    active_weeks = {d - timedelta(days=d.weekday()) for d in active}
    week, streak = last - timedelta(days=last.weekday()), 0
    while week in active_weeks:
        week, streak = week - timedelta(days=7), streak + 1
    return {
        "through": last.isoformat(), "months": rows, "steps": steps,
        "vo2": [[w["day"].strftime("%Y-%m"), w["vo2"]] for w in
                sorted(workouts, key=lambda w: w["start"]) if w["vo2"]],
        "spread": sorted(spread.items()),
        "tally": {"weeks": streak, "days": len(active), "off": sum(last - timedelta(days=i) not in active for i in range(365)),
                  "hours": round(sum(w["seconds"] for w in done) / 3600)},
        "sessions": len(done), "fewest": min(per_month.values()),
    }


def build(root):
    daily = load_daily(root)
    # 匯出當天通常還沒過完，不列入
    last = max(daily["steps"]) - timedelta(days=1)
    nights = own_nights(daily)
    others = other_bands(root)
    daily["mixed"] = mixed_days(root, others, daily)
    print(f"混到別人手環的日子：{len(daily['mixed'])} 天")
    workouts = load_workouts(root, others)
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

    first_days = sorted(months)
    details = {}
    for name, count in (("3", 3), ("12", 12), ("all", len(first_days))):
        since = first_days[-count:][0]
        details[name] = sport_details([w for w in workouts if since <= w["day"] <= last])

    story = Path(__file__).with_name("story.json")
    story.write_text(json.dumps(build_story(last, daily, nights, workouts), ensure_ascii=False,
                                separators=(",", ":")) + "\n", encoding="utf-8")
    return {
        "home": build_home(last, daily, nights, workouts),
        "details": details,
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
