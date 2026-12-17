#!/usr/bin/env python3
"""Refresh the DRAFT LAB patch-note snapshot from OP.GG via Jina Reader."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "patch_notes.json"
OPGG = "https://op.gg/ko/lol/patch-notes"
URLS = [
    "https://r.jina.ai/http://op.gg/ko/lol/patch-notes",
    "https://r.jina.ai/https://op.gg/ko/lol/patch-notes",
]
HEADERS = {"User-Agent": "Mozilla/5.0 DRAFT-LAB-patch-sync/1.0"}

def get_text(url):
    req = Request(url, headers=HEADERS)
    with urlopen(req, timeout=35) as response:
        return response.read().decode("utf-8", "replace")

def clean(line):
    line = re.sub(r"^\s*[-*]\s*", "", line.strip())
    line = re.sub(r"^Image:\s*", "", line, flags=re.I)
    line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
    line = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", line)
    return re.sub(r"\s+", " ", line).strip(" #|")

def latest_game_version():
    try:
        versions = json.loads(get_text("https://ddragon.leagueoflegends.com/api/versions.json"))
        return versions[0] if versions else ""
    except Exception:
        return ""

def main():
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    raw = ""
    errors = []
    for url in URLS:
        try:
            raw = get_text(url)
            if len(raw) > 1000 and ("패치" in raw or "Patch" in raw):
                break
        except Exception as exc:
            errors.append(str(exc))
    if len(raw) < 1000:
        raise RuntimeError("OP.GG patch notes could not be fetched: " + "; ".join(errors))

    version_match = re.search(r"\bv\s*(\d{1,2}\.\d{1,2})\b", raw, re.I)
    if not version_match:
        version_match = re.search(r"(?:패치|patch)\s*(\d{1,2}\.\d{1,2})", raw, re.I)
    patch = version_match.group(1) if version_match else old.get("patch")
    if not patch:
        raise RuntimeError("Could not identify the latest patch version")

    lines = [clean(x) for x in raw.splitlines()]
    lines = [x for x in lines if x]
    in_champions = False
    current_image = ""
    changes = []
    seen = set()
    status_re = re.compile(r"^(.+?)\s+(상향|하향|조정|강화|약화|buff|nerf|adjustment)$", re.I)
    for idx, line in enumerate(lines):
        low = line.lower()
        if "챔피언 변경점" in line or "champion changes" in low:
            in_champions = True
            current_image = ""
            continue
        if in_champions and any(x in line for x in ["아이템/룬/스펠 변경점", "함께 볼 변경점", "기타 변경점", "Item, rune", "Other changes"]):
            in_champions = False
        if not in_champions:
            continue
        if line.lower().startswith("image:"):
            current_image = clean(line)
            continue
        match = status_re.match(line)
        if not match:
            continue
        name = match.group(1).strip() or current_image
        status = match.group(2).lower()
        kind = "buff" if status in ("상향", "강화", "buff") else "nerf" if status in ("하향", "약화", "nerf") else "adjust"
        details = []
        for nxt in lines[idx + 1:]:
            if nxt.lower().startswith("image:") or status_re.match(nxt) or nxt.startswith("## "):
                break
            if nxt.startswith("신뢰도") or nxt.startswith("Confidence"):
                continue
            if nxt in ("플레이할 때", "상대할 때", "When playing", "When facing"):
                continue
            details.append(nxt)
            if len(details) >= 3:
                break
        summary = next((x for x in details if len(x) > 12), line)
        key = (name, kind)
        if key in seen:
            continue
        seen.add(key)
        changes.append({
            "id": "",
            "name": name,
            "type": kind,
            "label": "상향" if kind == "buff" else "하향" if kind == "nerf" else "조정",
            "summary": summary[:280],
        })

    # OP.GG sometimes renders the status text without the "Image:" prefix.
    # Keep the previous trusted champion mapping if the page format changes.
    same_patch = patch == old.get("patch")
    if not changes and same_patch:
        changes = old.get("championChanges", [])
    if not changes:
        raise RuntimeError("Patch note page was fetched, but champion changes were not parsed; keeping previous snapshot")

    # Keep stable champion IDs from the previous snapshot where names match.
    old_by_name = {x.get("name"): x.get("id", "") for x in old.get("championChanges", [])}
    for change in changes:
        change["id"] = old_by_name.get(change["name"], change.get("id", ""))

    # Preserve item/system sections until their structure is parsed with confidence.
    data = {
        "schemaVersion": 1,
        "patch": patch,
        "gameVersion": latest_game_version() or old.get("gameVersion", patch),
        "updatedAt": datetime.now(timezone.utc).date().isoformat(),
        "syncedAt": datetime.now(timezone.utc).isoformat(timespec="minutes"),
        "source": "OP.GG",
        "sourceUrl": OPGG,
        "officialUrl": old.get("officialUrl", ""),
        "summary": f"OP.GG 최신 패치 {patch} · 챔피언 변경 {len(changes)}개",
        "championChanges": changes,
        "itemChanges": old.get("itemChanges", []) if same_patch else [],
        "systemChanges": old.get("systemChanges", []) if same_patch else [],
        "rawText": raw[:120000],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Synced OP.GG patch {patch}: {len(changes)} champion changes")

if __name__ == "__main__":
    main()
