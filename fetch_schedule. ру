#!/usr/bin/env python3
"""Забирает PDF с расписанием из группы ВК, вырезает колонку нужной группы
и сохраняет schedule.json. Только стандартная библиотека + pdftotext (poppler)."""
import html, json, os, re, subprocess, sys, tempfile, urllib.parse, urllib.request
from datetime import date, datetime, timedelta, timezone

GROUP = os.environ.get("GROUP", "2553")            # номер вашей группы
VK_DOMAIN = os.environ.get("VK_DOMAIN", "nk_knn")  # адрес сообщества
TITLE_FILTER = os.environ.get("TITLE_FILTER", "1,2")  # какие посты берём ("1,2 курс")
OUT = os.environ.get("OUT", "schedule.json")
KEEP_DAYS_BACK = 2

# ---------------------------------------------------------------- разбор PDF
WORD = re.compile(
    r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
PAGE = re.compile(r"<page ")
START = re.compile(r"^\d{1,2}\.\d{2}-$")
END = re.compile(r"^\d{1,2}\.\d{2}$")
GROUP_RE = re.compile(r"^\d{4}$")


def read_words(pdf):
    xml = subprocess.run(["pdftotext", "-bbox", pdf, "-"], capture_output=True,
                         check=True).stdout.decode("utf-8", "replace")
    pages, cur = [], None
    for line in xml.splitlines():
        if PAGE.search(line):
            cur = []
            pages.append(cur)
        m = WORD.search(line)
        if m and cur is not None:
            x0, y0, x1, y1, t = m.groups()
            cur.append(dict(x0=float(x0), y0=float(y0), x1=float(x1), y1=float(y1),
                            t=html.unescape(t)))
    return pages


def norm_time(t):
    h, m = t.rstrip("-").split(".")
    return f"{int(h):02d}:{m}"


def parse_group(pdf, group):
    """Возвращает список пар группы: n, start, end, s (предмет), t (преподаватель), r (кабинет)."""
    for words in read_words(pdf):
        heads = [w for w in words if w["t"] == group]
        if not heads:
            continue
        h = heads[0]
        cx = (h["x0"] + h["x1"]) / 2
        # низ секции = следующий заголовок группы ниже или конец страницы
        others = [w["y0"] for w in words if GROUP_RE.match(w["t"]) and w["y0"] > h["y1"] + 20]
        bottom = min(others) if others else 1e9
        sec = [w for w in words if h["y1"] < w["y0"] < bottom]

        starts = [w for w in sec if START.match(w["t"])]
        # колонки времени: кластеры по x
        cols = []
        for w in sorted(starts, key=lambda w: w["x0"]):
            if cols and abs(w["x0"] - cols[-1][0]["x0"]) < 6:
                cols[-1].append(w)
            else:
                cols.append([w])
        # время стоит слева от своего блока: берём последнюю колонку левее заголовка
        idx = max(i for i, c in enumerate(cols) if c[0]["x0"] < cx)
        col = sorted(cols[idx], key=lambda w: w["y0"])
        bx0 = max(w["x1"] for w in col) + 1
        bx1 = cols[idx + 1][0]["x0"] - 1 if idx + 1 < len(cols) else 1e9

        rows = []
        for n, w in enumerate(col, 1):
            below = [e for e in sec if END.match(e["t"]) and abs(e["x0"] - w["x0"]) < 6
                     and 0 < e["y0"] - w["y1"] < 14]
            e = min(below, key=lambda e: e["y0"]) if below else None
            yc = (w["y0"] + (e["y1"] if e else w["y1"])) / 2
            rows.append(dict(n=n, start=norm_time(w["t"]),
                             end=norm_time(e["t"]) if e else None, yc=yc))
        if not rows:
            return []

        top = col[0]["y0"] - 6  # всё выше первой строки (буква смены А/Б) — не пары
        block = [w for w in sec if bx0 <= (w["x0"] + w["x1"]) / 2 < bx1 and w["y0"] >= top]
        room_x = (min(bx1, max(w["x1"] for w in block) if block else bx1)) - 34
        for w in block:
            r = min(rows, key=lambda r: abs(r["yc"] - (w["y0"] + w["y1"]) / 2))
            r.setdefault("w", []).append(w)

        out = []
        for r in rows:
            ws = r.get("w")
            if not ws:
                continue
            lines = []
            for w in sorted(ws, key=lambda w: (round((w["y0"] + w["y1"]) / 2 / 3), w["x0"])):
