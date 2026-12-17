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

def latest_game_version():
    try:
        versions = json.loads(get_text("https://ddragon.leagueoflegends.com/api/versions.json"))
        return versions[0] if versions else ""
    except Exception:
        return ""

def clean(line):
    line = re.sub(r"^\s*[-*]\s*", "", line.strip())
    line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
    line = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", line)
    return re.sub(r"\s+", " ", line).strip(" #|")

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

    version_match = re.search(r"(?:패치|patch)\s*(2\d\.\d{1,2})|(2\d\.\d{1,2})\s*(?:패치|patch)", raw, re.I)
    if not version_match:
        version_match = re.search(r"\bv\s*(2\d\.\d{1,2})\b", raw, re.I)
    patch = next((x for x in (version_match.groups() if version_match else []) if x), None) or old.get("patch")
    if not patch:
        raise RuntimeError("Could not identify the latest patch version")

    lines = [clean(x) for x in raw.splitlines()]
    lines = [x for x in lines if x]
    sections = {"champion": [], "item": [], "system": []}
    section = None
    pending_image = ""
    status_re = re.compile(r"^(.+?)\s+(상향|하향|조정|강화|약화|buff|nerf|adjustment)(?:\s+.*)?$", re.I)

    for idx, line in enumerate(lines):
        low = line.lower()
        if "챔피언 변경점" in line or "champion changes" in low:
            section = "champion"
            pending_image = ""
            continue
        if "아이템/룬/스펠 변경점" in line or "item, rune, and spell changes" in low:
            section = "item"
            pending_image = ""
            continue
        if "함께 볼 변경점" in line or "기타 변경점" in line or "other changes" in low:
            section = "system"
            pending_image = ""
            continue
        if section is None:
            continue
        if line.lower().startswith("image:"):
            pending_image = line.split(":", 1)[1].strip()
            continue

        match = status_re.match(line)
        kind = None
        name = ""
        if match:
            name = match.group(1).strip()
            status = match.group(2).lower()
            kind = "buff" if status in ("상향", "강화", "buff") else "nerf" if status in ("하향", "약화", "nerf") else "adjust"
        elif section == "system" and pending_image and any(k in line for k in ("시스템", "버그 수정", "대기열", "종료", "랭크", "음성 채팅", "요구사항", "스킨", "크로마")):
            name = pending_image
            kind = "adjust"
        else:
            continue

        if pending_image and (name == pending_image or name.startswith(pending_image + " ")):
            name = pending_image
        details = []
        for nxt in lines[idx + 1:]:
            if nxt.lower().startswith("image:") or status_re.match(nxt) or nxt.startswith("## "):
                break
            if nxt.startswith(("신뢰도", "Confidence", "플레이할 때", "상대할 때", "When playing", "When facing")):
                continue
            details.append(nxt)
            if len(details) >= 4:
                break
        summary = next((x for x in details if len(x) > 12), line)
        label = "상향" if kind == "buff" else "하향" if kind == "nerf" else "조정"
        sections[section].append({
            "id": "",
            "name": name,
            "type": kind,
            "label": label,
            "summary": summary[:320],
        })
        pending_image = ""

    same_patch = patch == old.get("patch")
    if len(sections["champion"]) < 5:
        old_champions = old.get("championChanges", [])
        if same_patch and len(old_champions) >= 5:
            sections["champion"] = old_champions
        else:
            raise RuntimeError(
                f"Only {len(sections['champion'])} champion changes parsed for patch {patch}; "
                "refusing to overwrite the trusted snapshot with incomplete data"
            )

    old_champions = {x.get("name"): x.get("id", "") for x in old.get("championChanges", [])}
    for change in sections["champion"]:
        change["id"] = old_champions.get(change.get("name"), change.get("id", ""))

    # Preserve the complete trusted snapshot when the same patch's page markup is partially rendered.
    for key in ("item", "system"):
        old_key = "itemChanges" if key == "item" else "systemChanges"
        if same_patch and len(sections[key]) < len(old.get(old_key, [])):
            sections[key] = old.get(old_key, [])

    items = sections["item"]
    systems = sections["system"]
    champions = sections["champion"]
    changed = (
        patch != old.get("patch")
        or champions != old.get("championChanges", [])
        or items != old.get("itemChanges", [])
        or systems != old.get("systemChanges", [])
    )
    now = datetime.now(timezone.utc)
    data = {
        "schemaVersion": 1,
        "patch": patch,
        "gameVersion": latest_game_version() or old.get("gameVersion", patch),
        "updatedAt": now.date().isoformat() if changed else old.get("updatedAt", now.date().isoformat()),
        "syncedAt": now.isoformat(timespec="minutes") if changed else old.get("syncedAt", now.isoformat(timespec="minutes")),
        "source": "OP.GG",
        "sourceUrl": OPGG,
        "officialUrl": old.get("officialUrl", ""),
        "summary": f"OP.GG 최신 패치 {patch} · 챔피언 {len(champions)}종 · 아이템 {len(items)}건 · 기타 {len(systems)}건",
        "championChanges": champions,
        "itemChanges": items,
        "systemChanges": systems,
        "rawText": raw[:120000] if changed else old.get("rawText", raw[:120000]),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Synced OP.GG patch {patch}: {len(champions)} champions, {len(items)} items, {len(systems)} other changes")

if __name__ == "__main__":
    main()
