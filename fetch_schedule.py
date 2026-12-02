
yk = (w["y0"] + w["y1"]) / 2
                if lines and abs(lines[-1]["y"] - yk) < 3.5:
                    lines[-1]["w"].append(w)
                else:
                    lines.append(dict(y=yk, w=[w]))
            room_words = [w for w in lines[-1]["w"] if w["x0"] >= room_x]
            room = " ".join(w["t"] for w in room_words)
            teach_words = [w for w in lines[-1]["w"] if w["x0"] < room_x]
            if len(lines) == 1:
                subj, teacher = " ".join(w["t"] for w in teach_words), ""
            else:
                subj = " ".join(" ".join(w["t"] for w in l["w"]) for l in lines[:-1])
                teacher = " ".join(w["t"] for w in teach_words)
            out.append(dict(n=r["n"], start=r["start"], end=r["end"],
                            s=subj.strip(), t=teacher.strip(), r=room.strip()))
        return out
    return None  # группа в файле не найдена


# ---------------------------------------------------------------- ВКонтакте
def vk(method, **params):
    params.update(access_token=os.environ["VK_TOKEN"], v="5.199")
    url = f"https://api.vk.com/method/{method}?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=30) as r:
        data = json.load(r)
    if "error" in data:
        raise SystemExit(f"VK API error: {data['error']}")
    return data["response"]


DATE_RE = re.compile(r"(\d{1,2})\.(\d{2})\.(\d{2,4})")


def title_date(title):
    m = DATE_RE.search(title)
    if not m:
        return None
    d, mo, y = int(m[1]), int(m[2]), int(m[3])
    return date(y + 2000 if y < 100 else y, mo, d)


def find_pdfs():
    """date -> url самого свежего подходящего PDF (посты идут от новых к старым)."""
    resp = vk("wall.get", domain=VK_DOMAIN, count=40)
    found = {}
    for post in resp["items"]:
        for att in post.get("attachments", []):
            doc = att.get("doc")
            if not doc:
                continue
            title = doc.get("title", "")
            if TITLE_FILTER not in title or not title.lower().endswith(".pdf"):
                continue
            d = title_date(title)
            if d and d not in found:
                found[d] = doc["url"]
    return found


def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(path, "wb") as f:
        f.write(r.read())


def main():
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, ValueError):
        data = {}
    days = data.get("days", {})
    today = datetime.now(timezone(timedelta(hours=3))).date()

    for d, url in sorted(find_pdfs().items()):
        if d < today - timedelta(days=KEEP_DAYS_BACK):
            continue
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.pdf")
            download(url, path)
            lessons = parse_group(path, GROUP)
        if lessons is None:
            print(f"{d}: группа {GROUP} не найдена в файле, пропускаю")
            continue
        days[d.isoformat()] = lessons
        print(f"{d}: {len(lessons)} пар")

    cutoff = (today - timedelta(days=KEEP_DAYS_BACK)).isoformat()
    days = {k: v for k, v in sorted(days.items()) if k >= cutoff}
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"group": GROUP, "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "days": days}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--test":   # python fetch_schedule.py --test файл.pdf [группа]
        g = sys.argv[3] if len(sys.argv) > 3 else GROUP
        print(json.dumps(parse_group(sys.argv[2], g), ensure_ascii=False, indent=1))
    else:
        main()
21:58
