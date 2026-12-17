#!/usr/bin/env python3
"""Sync current-season League of Legends pro draft statistics from OP.GG Esports."""
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "pro_stats_current.json"
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,ko;q=0.8",
    "Cache-Control": "no-cache",
}
GRAPHQL_URL = "https://esports.op.gg/matches/graphql"
CATALOG_URL = "https://esports.op.gg/worlds/stats/champion?hl=en_US"

YEAR = datetime.now(timezone.utc).year
SOURCES = {
    f"ewc{YEAR}": {
        "label": f"EWC {YEAR}",
        "shortName": "EWC",
        "url": f"https://esports.op.gg/ewc/stats/champion?year={YEAR}&hl=en_US",
        "fallback": "https://esports.op.gg/?hl=en_US",
        "schedule": f"https://esports.op.gg/ewc/schedules?year={YEAR}",
        "kind": "tournament",
        "stageHint": "Group B" if YEAR == 2026 else "OP.GG current stage",
    },
    f"worlds{YEAR}": {
        "label": f"Worlds {YEAR}",
        "shortName": "Worlds",
        "url": f"https://esports.op.gg/worlds/stats/champion?year={YEAR}&hl=en_US",
        "fallback": "https://esports.op.gg/?hl=en_US",
        "schedule": f"https://esports.op.gg/worlds/schedules?year={YEAR}",
        "kind": "tournament",
        "stageHint": "Play-In" if YEAR == 2026 else "OP.GG current stage",
    },
    f"msi{YEAR}": {
        "label": f"MSI {YEAR}",
        "shortName": "MSI",
        "url": f"https://esports.op.gg/msi/stats/champion?year={YEAR}&hl=en_US",
        "fallback": "https://esports.op.gg/?hl=en_US",
        "schedule": f"https://esports.op.gg/msi/schedules?year={YEAR}",
        "kind": "tournament",
        "stageHint": "Play-In" if YEAR == 2026 else "OP.GG current stage",
    },
    f"lck{YEAR}": {
        "label": f"LCK {YEAR}",
        "shortName": "LCK",
        "url": f"https://esports.op.gg/lck/stats/champion?year={YEAR}&hl=en_US",
        "fallback": f"https://esports.op.gg/leagues/LCK/{YEAR}?hl=en_US",
        "schedule": f"https://esports.op.gg/leagues/LCK/{YEAR}",
        "kind": "league",
        "stageHint": "OP.GG current stats view",
    },
    f"lpl{YEAR}": {
        "label": f"LPL {YEAR}",
        "shortName": "LPL",
        "url": f"https://esports.op.gg/lpl/stats/champion?year={YEAR}&hl=en_US",
        "fallback": f"https://esports.op.gg/leagues/LPL/{YEAR}?hl=en_US",
        "schedule": f"https://esports.op.gg/lpl/schedules?year={YEAR}&month={datetime.now(timezone.utc).month}",
        "kind": "league",
        "stageHint": "OP.GG current stats view",
    },
}

ROLE_HINTS = {
    "TOP": set("aatrox akali camille chogath darius drmundo fiora gnar gragas gwen illaoi irelia jax jayce kennen kled ksante malphite mordekaiser nasus olaf ornn pantheon poppy quinn renekton rumble sett shen singed sion tahmkench teemo trundle tryndamere urgot volibear yorick yone yasuo gangplank heimerdinger kayle maokai wukong ambessa".split()),
    "JUNGLE": set("amumu belveth briar diana elise evelynn fiddlesticks graves hecarim ivern jarvaniv karthus kayn khazix kindred leesin lillia masteryi nidalee nocturne nunu reksai rengar sejuani shyvana skarner taliyah talon trundle udyr viego vi warwick xinzhao zac zyra brand".split()),
    "MID": set("ahri akali anivia annie aurelionsol aurora azir cassiopeia corki ekko fizz galio hwei jayce kassadin katarina leblanc lissandra lux malzahar naafiri neeko orianna qiyana ryze sylas syndra taliyah talon tristana twistedfate veigar vex viktor vladimir yone yasuo zed zoe mel".split()),
    "ADC": set("aphelios ashe caitlyn corki draven ezreal jhin jinx kaisa kalista kogmaw lucian missfortune nilah samira senna sivir smolder tristana twitch varus vayne xayah zeri ziggs yunara".split()),
    "SUPPORT": set("alistar amumu bard blitzcrank brand braum janna karma leona lulu milio morgana nami nautilus neeko pantheon pyke rakan rell renata senna seraphine sona soraka swain tahmkench taric thresh velkoz xerath yuumi zilean zyra".split()),
}
ALIASES = {
    "wukong": "MonkeyKing", "monkeyking": "MonkeyKing",
    "drmundo": "DrMundo", "doktormundo": "DrMundo",
    "leesin": "LeeSin", "jarvaniv": "JarvanIV", "xinzhao": "XinZhao",
    "kaisa": "Kaisa", "ksante": "KSante", "belveth": "Belveth",
    "chogath": "Chogath", "khazix": "Khazix", "reksai": "RekSai",
    "kogmaw": "KogMaw", "missfortune": "MissFortune", "masteryi": "MasterYi",
    "twistedfate": "TwistedFate", "tahmkench": "TahmKench", "velkoz": "Velkoz",
    "aurelionsol": "AurelionSol", "renataglasc": "Renata", "nunu&willump": "Nunu",
    "nunuandwillump": "Nunu", "renata": "Renata",
}

def norm(value):
    return re.sub(r"[^a-z0-9]", "", str(value or "").lower())

def get_text(url, timeout=40):
    req = Request(url, headers=UA)
    with urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")

def read_page(url):
    # Jina Reader turns OP.GG's rendered tables into stable Markdown for Actions.
    target = READER + url.replace("https://", "").replace("http://", "")
    return get_text(target)

def fetch_champion_map():
    versions = json.loads(get_text("https://ddragon.leagueoflegends.com/api/versions.json", 20))
    version = versions[0]
    maps = {}
    names = {}
    for locale in ("en_US", "ko_KR"):
        url = f"https://ddragon.leagueoflegends.com/cdn/{version}/data/{locale}/champion.json"
        data = json.loads(get_text(url, 30))["data"]
        for champ in data.values():
            maps[norm(champ["name"])] = champ["id"]
            maps[norm(champ["id"])] = champ["id"]
            maps[norm(champ["key"])] = champ["id"]
            names[champ["id"]] = champ["name"]
    for alias, champ_id in ALIASES.items():
        maps[norm(alias)] = champ_id
    return version, maps, names

def clean_cell(value):
    value = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    value = re.sub(r"<[^>]+>", "", value)
    return re.sub(r"\s+", " ", value).strip()

def pct(value):
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", value or "")
    return float(m.group(1)) if m else None

def count_and_rate(value):
    m = re.search(r"(\d+)\s+(\d+(?:\.\d+)?)\s*%", value or "")
    if m:
        return int(m.group(1)), float(m.group(2))
    m = re.search(r"^\s*(\d+)\s*$", value or "")
    return (int(m.group(1)), None) if m else (None, None)

def roles_for(champ_id):
    key = norm(champ_id)
    return [lane for lane, ids in ROLE_HINTS.items() if key in ids]

def role_for(champ_id, role_text=""):
    role = norm(role_text)
    roles = {"top": "TOP", "jungle": "JUNGLE", "jg": "JUNGLE", "jun": "JUNGLE", "mid": "MID", "middle": "MID",
             "adc": "ADC", "bot": "ADC", "bottom": "ADC", "support": "SUPPORT", "sup": "SUPPORT"}
    if role in roles:
        return roles[role]
    key = norm(champ_id)
    for lane, ids in ROLE_HINTS.items():
        if key in ids:
            return lane
    return ""

def parse_game_count(text, rows):
    patterns = [
        r"(\d+)\s+games?\s+total",
        r"total\s+(\d+)\s+games?",
        r"총\s*(\d+)\s*경기",
        r"(\d+)\s*경기\s*전체",
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.I)
        if m:
            return int(m.group(1))
    for row in rows:
        for count, rate in ((row.get("picks"), row.get("pickRate")), (row.get("bans"), row.get("banRate"))):
            if count and rate and rate > 0:
                return max(1, round(count * 100 / rate))
    return 0

def parse_stats_page(text, key, meta, champion_map):
    rows = []
    phase = ""
    for line in text.splitlines():
        stripped = line.strip()
        if not phase and any(x in stripped.lower() for x in ("play-in", "group a", "group b", "swiss", "knockout", "playoffs", "rounds 1-2", "rounds 3-4")):
            phase = clean_cell(stripped.strip("# *"))
        if not re.match(r"^\|?\s*\d+\s*\|", stripped):
            continue
        cells = [clean_cell(x) for x in stripped.strip("|").split("|")]
        if len(cells) < 9 or not cells[0].strip().isdigit():
            continue
        name = cells[1]
        champ_id = champion_map.get(norm(name)) or ALIASES.get(norm(name), "")
        if not champ_id or norm(name) in ("champion", "image"):
            continue
        picks, pick_rate = count_and_rate(cells[4])
        bans, ban_rate = count_and_rate(cells[5])
        wins = int(cells[6]) if cells[6].isdigit() else 0
        losses = int(cells[7]) if cells[7].isdigit() else 0
        win_rate = pct(cells[8])
        presence = pct(cells[3])
        if picks is None and bans is None:
            continue
        rows.append({
            "id": champ_id,
            "name": name,
            "role": role_for(champ_id, cells[2] if len(cells) > 2 else ""),
            "roles": [role_for(champ_id, cells[2] if len(cells) > 2 else "")] if role_for(champ_id, cells[2] if len(cells) > 2 else "") else roles_for(champ_id),
            "picks": picks or 0,
            "bans": bans or 0,
            "pickRate": pick_rate,
            "banRate": ban_rate,
            "wins": wins,
            "losses": losses,
            "winRate": win_rate,
            "presence": presence,
        })
    # Deduplicate champions in case the page contains repeated tables.
    unique = {}
    for row in rows:
        unique[row["id"]] = row
    rows = list(unique.values())
    if not rows:
        return None
    if not phase:
        phase = meta.get("stageHint", "OP.GG 기본 선택 구간")
    games = parse_game_count(text, rows)
    if games:
        for row in rows:
            if row["pickRate"] is None:
                row["pickRate"] = row["picks"] / games * 100
            if row["banRate"] is None:
                row["banRate"] = row["bans"] / games * 100
            if row["presence"] is None and row["pickRate"] is not None and row["banRate"] is not None:
                row["presence"] = row["pickRate"] + row["banRate"]
    # When OP.GG's row includes only champion names and not lane roles, retain
    # inferred role(s) for the existing position filter and recommendation UI.
    rows.sort(key=lambda x: ((x["pickRate"] or 0) + (x["banRate"] or 0)), reverse=True)
    date_match = re.search(r"(20\d{2}[-./]\d{2}[-./]\d{2}\s*(?:~|-)\s*20\d{2}[-./]\d{2}[-./]\d{2})", text)
    date_range = date_match.group(1) if date_match else (phase or "OP.GG 최신 집계")
    return {
        "label": meta["label"] + (f" · {phase}" if phase else ""),
        "shortLabel": meta["label"].upper(),
        "sourceLabel": "OP.GG Esports · Champion Stats",
        "games": games,
        "championsPicked": sum(1 for x in rows if x["picks"] > 0),
        "blueWinRate": None,
        "dateRange": date_range,
        "phase": phase,
        "scopeNote": "OP.GG 챔피언 통계 페이지에서 현재 기본 선택된 단계/스플릿의 스냅샷입니다. 전체 대회·연간 누적과 다를 수 있습니다.",
        "kind": meta["kind"],
        "champions": rows,
        "sources": [
            {"label": meta["label"] + " 챔피언 통계", "url": meta["url"]},
            {"label": meta["label"] + " 경기 일정", "url": meta["schedule"]},
        ],
    }

def parse_summary_rankings(text, key, meta, champion_map):
    # Fallback for league summary pages that expose only the leading pick/ban rankings.
    lines = [clean_cell(x) for x in text.splitlines()]
    mode = None
    rows = {}
    for line in lines:
        low = line.lower()
        if "most picks" in low or "most picked" in low:
            mode = "picks"
            continue
        if "most banned" in low or "most bans" in low:
            mode = "bans"
            continue
        if mode and re.match(r"^\d+\s+", line):
            m = re.match(r"^\d+\s+(.+?)\s+(\d+)\s*$", line)
            if m:
                champ_id = champion_map.get(norm(m.group(1))) or ALIASES.get(norm(m.group(1)), "")
                if champ_id:
                    row = rows.setdefault(champ_id, {"id": champ_id, "name": m.group(1), "role": role_for(champ_id), "roles": roles_for(champ_id), "picks": 0, "bans": 0, "pickRate": None, "banRate": None, "wins": 0, "losses": 0, "winRate": None, "presence": None})
                    row[mode] = int(m.group(2))
            elif line.startswith(("Rank", "순위")):
                mode = None
    if not rows:
        return None
    return {
        "label": meta["label"] + " · 상위 밴픽 순위",
        "shortLabel": meta["label"].upper(),
        "sourceLabel": "OP.GG Esports · League Summary (Top 5 fallback)",
        "games": 0,
        "championsPicked": sum(1 for x in rows.values() if x["picks"] > 0),
        "blueWinRate": None,
        "dateRange": "상위 픽·밴 집계만 제공 · 세부 비율 미제공",
        "phase": "Top 5 only",
        "scopeNote": "OP.GG 리그 요약의 상위 픽·밴 순위만 제공됩니다. 전체 챔피언 통계와 픽률·밴률은 포함되지 않습니다.",
        "kind": meta["kind"],
        "champions": sorted(rows.values(), key=lambda x: x["picks"] + x["bans"], reverse=True),
        "sources": [
            {"label": meta["label"] + " OP.GG 요약", "url": meta["fallback"]},
            {"label": meta["label"] + " 경기 일정", "url": meta["schedule"]},
        ],
    }

def fetch_league_catalog():
    html = get_text(CATALOG_URL, 40)
    match = re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    if not match:
        raise RuntimeError("OP.GG league catalog JSON was not found in the page")
    payload = json.loads(match.group(1))
    props = payload.get("props", {}).get("pageProps", {})
    leagues = props.get("leagues", [])
    if not leagues:
        raise RuntimeError("OP.GG page did not return its league catalog")
    return leagues

GRAPHQL_QUERY = """
query ListChampionStatisticsBySerieId($serieId: ID!, $teamId: ID, $championId: ID, $playerId: ID) {
  championStatisticsBySerie(serieId: $serieId, teamId: $teamId, championId: $championId, playerId: $playerId) {
    tournamentId championId bans presence position games wins loses winRate kda kills deaths assists
    wardsPlaced wardsKilled dpm dtpm gpm cspm dpgr firstBlood firstTower
  }
}
"""

def fetch_series_champion_rows(serie_id):
    body = json.dumps({
        "operationName": "ListChampionStatisticsBySerieId",
        "variables": {"serieId": str(serie_id)},
        "query": GRAPHQL_QUERY,
    }).encode("utf-8")
    headers = {
        **UA,
        "Content-Type": "application/json",
        "Origin": "https://esports.op.gg",
        "Referer": CATALOG_URL,
    }
    req = Request(GRAPHQL_URL, data=body, headers=headers, method="POST")
    with urlopen(req, timeout=45) as response:
        result = json.loads(response.read().decode("utf-8", "replace"))
    if result.get("errors"):
        raise RuntimeError("OP.GG GraphQL error: " + json.dumps(result["errors"], ensure_ascii=False)[:700])
    rows = result.get("data", {}).get("championStatisticsBySerie")
    if rows is None:
        raise RuntimeError("OP.GG GraphQL response did not contain championStatisticsBySerie")
    return rows

def fetch_competition_series(meta, leagues, champion_map, champion_names):
    league = next((x for x in leagues if x.get("shortName") == meta["shortName"]), None)
    if not league:
        raise RuntimeError("OP.GG league catalog did not contain " + meta["shortName"])
    series_list = [x for x in league.get("series", []) if int(x.get("year") or 0) == YEAR]
    if not series_list:
        raise RuntimeError(f"No {YEAR} series found for {meta['shortName']}")

    aggregate = {}
    total_games = 0
    series_meta = []
    all_stages = []
    for serie in series_list:
        serie_id = str(serie.get("id") or "")
        if not serie_id:
            continue
        raw_rows = fetch_series_champion_rows(serie_id)
        if not raw_rows:
            series_meta.append({
                "id": serie_id,
                "season": serie.get("season") or "",
                "tournaments": [t.get("name") for t in serie.get("tournaments", [])],
                "games": 0,
            })
            continue

        picks_in_series = sum(int(row.get("games") or 0) for row in raw_rows)
        bans_in_series = sum(int(row.get("bans") or 0) for row in raw_rows)
        series_games = round(picks_in_series / 10) if picks_in_series else round(bans_in_series / 10)
        if series_games <= 0:
            raise RuntimeError(f"OP.GG series {serie_id} returned champion rows but no game count")
        total_games += series_games

        for row in raw_rows:
            champ_id = champion_map.get(norm(row.get("championId"))) or ALIASES.get(norm(row.get("championId")), "")
            if not champ_id:
                continue
            role = role_for(champ_id, row.get("position") or "")
            item = aggregate.setdefault(champ_id, {
                "id": champ_id,
                "name": champion_names.get(champ_id, champ_id),
                "role": role,
                "roles": [],
                "picks": 0,
                "bans": 0,
                "wins": 0,
                "losses": 0,
            })
            item["picks"] += int(row.get("games") or 0)
            item["bans"] += int(row.get("bans") or 0)
            item["wins"] += int(row.get("wins") or 0)
            item["losses"] += int(row.get("loses") or 0)
            if role and role not in item["roles"]:
                item["roles"].append(role)
            if not item["role"] and role:
                item["role"] = role

        stages = [t.get("name") for t in serie.get("tournaments", []) if t.get("name")]
        all_stages.extend(stages)
        series_meta.append({
            "id": serie_id,
            "season": serie.get("season") or "",
            "tournaments": stages,
            "games": series_games,
        })

    if total_games <= 0 or not aggregate:
        raise RuntimeError("No completed OP.GG games were returned for " + meta["label"])

    champions = []
    for row in aggregate.values():
        row["pickRate"] = row["picks"] / total_games * 100
        row["banRate"] = row["bans"] / total_games * 100
        row["presence"] = (row["picks"] + row["bans"]) / total_games * 100
        picked = row["wins"] + row["losses"]
        row["winRate"] = row["wins"] / picked * 100 if picked else None
        row["roles"] = sorted(set(row["roles"]))
        champions.append(row)
    champions.sort(key=lambda x: ((x["pickRate"] or 0) + (x["banRate"] or 0) * .75), reverse=True)

    seasons = [x.get("season") for x in series_list if x.get("season")]
    phase = ", ".join(dict.fromkeys(seasons + all_stages))
    return {
        "label": meta["label"] + " · 전체 시리즈",
        "shortLabel": meta["label"].upper(),
        "sourceLabel": "OP.GG Esports · GraphQL Series Statistics",
        "games": total_games,
        "championsPicked": sum(1 for x in champions if x["picks"] > 0),
        "blueWinRate": None,
        "dateRange": f"{YEAR} season · all listed series",
        "phase": phase or f"{YEAR} all listed series",
        "scopeNote": f"OP.GG가 {YEAR}년에 등록한 {len(series_meta)}개 시리즈와 해당 시리즈의 전체 스테이지를 합산했습니다. 데이터 갱신 시점과 대회별 경기 수를 함께 확인하세요.",
        "series": series_meta,
        "kind": meta["kind"],
        "champions": champions,
        "sources": [
            {"label": meta["label"] + " 챔피언 통계", "url": meta["url"]},
            {"label": meta["label"] + " 경기 일정", "url": meta["schedule"]},
        ],
    }

def main():
    now = datetime.now(timezone.utc)
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"competitions": {}}
    version, champion_map, champion_names = fetch_champion_map()
    leagues = fetch_league_catalog()
    comps = dict(old.get("competitions", {}))
    success = []
    errors = []
    for key, meta in SOURCES.items():
        try:
            comp = fetch_competition_series(meta, leagues, champion_map, champion_names)
            comps[key] = comp
            success.append(key)
            print(f"[OK] {key}: {comp['games']} games, {len(comp['champions'])} champions, {len(comp.get('series', []))} series")
        except Exception as exc:
            errors.append(f"{key}: {exc}")
            print(f"[KEEP OLD] {key}: {exc}")

    if not success:
        raise RuntimeError("No OP.GG series statistics were parsed. Existing snapshot preserved. " + "; ".join(errors))

    # Event-balanced meta: each of EWC, Worlds, MSI, LCK and LPL has equal influence,
    # regardless of its number of series or games.
    aggregate = {}
    total_games = 0
    included = []
    rate_comps = []
    for key in SOURCES:
        comp = comps.get(key)
        if not comp or not comp.get("games"):
            continue
        rate_comps.append((key, comp))
        total_games += comp["games"]
        included.append(key)
        for row in comp.get("champions", []):
            item = aggregate.setdefault(row["id"], {
                "id": row["id"], "name": row["name"], "role": row.get("role", ""),
                "roles": row.get("roles", []), "picks": 0, "bans": 0, "wins": 0, "losses": 0,
            })
            item["picks"] += row.get("picks") or 0
            item["bans"] += row.get("bans") or 0
            item["wins"] += row.get("wins") or 0
            item["losses"] += row.get("losses") or 0
            item["roles"] = sorted(set(item["roles"] + row.get("roles", [])))

    combined_rows = []
    for row in aggregate.values():
        event_rows = [
            next((x for x in comp.get("champions", []) if x["id"] == row["id"]), None)
            for _, comp in rate_comps
        ]
        event_count = len(rate_comps)
        row["pickRate"] = sum((x or {}).get("pickRate") or 0 for x in event_rows) / event_count if event_count else None
        row["banRate"] = sum((x or {}).get("banRate") or 0 for x in event_rows) / event_count if event_count else None
        picked = row["wins"] + row["losses"]
        row["winRate"] = row["wins"] / picked * 100 if picked else None
        row["presence"] = (row["pickRate"] or 0) + (row["banRate"] or 0)
        combined_rows.append(row)
    combined_rows.sort(key=lambda x: ((x["pickRate"] or 0) + (x["banRate"] or 0) * .75), reverse=True)

    meta_key = f"meta{YEAR}"
    comps[meta_key] = {
        "label": f"{YEAR} OP.GG 전체 시리즈 통합 메타",
        "shortLabel": f"{YEAR} META",
        "sourceLabel": "OP.GG Esports · EWC + Worlds + MSI + LCK + LPL",
        "games": total_games,
        "championsPicked": sum(1 for x in combined_rows if x["picks"] > 0),
        "blueWinRate": None,
        "dateRange": f"{YEAR} season · all series listed by OP.GG",
        "phase": "All listed series · event-balanced",
        "scopeNote": "각 대회/리그의 OP.GG 등록 시리즈 전체를 수집합니다. 픽률·밴률은 EWC, Worlds, MSI, LCK, LPL 각 이벤트를 동일 비중으로 평균합니다. 승률은 선택 경기 수를 합산해 계산합니다.",
        "includedCompetitions": included,
        "weighting": "각 이벤트 동일 비중의 픽률·밴률 평균; 승률은 픽 경기 수 합산",
        "kind": "combined",
        "champions": combined_rows,
        "sources": [{"label": SOURCES[k]["label"] + " 챔피언 통계", "url": SOURCES[k]["url"]} for k, comp in rate_comps],
    }
    data = {
        "schemaVersion": 4,
        "currentYear": YEAR,
        "activeCompetitionKeys": [meta_key, *SOURCES.keys()],
        "defaultCompetitionKey": meta_key,
        "combinedCompetitionKey": meta_key,
        "updatedAt": now.date().isoformat(),
        "syncedAt": now.isoformat(timespec="minutes"),
        "gameVersion": version,
        "source": "OP.GG Esports",
        "methodology": "OP.GG Esports의 공개 GraphQL 통계를 시리즈 단위로 수집합니다. EWC·Worlds·MSI는 해당 연도 시리즈의 모든 스테이지, LCK·LPL은 OP.GG에 등록된 해당 연도 모든 시리즈/스플릿을 합산합니다. 통합 메타의 픽률·밴률은 5개 이벤트 동일 비중 평균이며 솔로랭크 통계와 합산하지 않습니다.",
        "competitions": comps,
        "sync": {"successfulSources": success, "errors": errors, "schedule": "every 30 minutes"},
    }
    comparable = dict(data)
    comparable.pop("updatedAt", None)
    comparable.pop("syncedAt", None)
    old_comparable = dict(old)
    old_comparable.pop("updatedAt", None)
    old_comparable.pop("syncedAt", None)
    if comparable == old_comparable:
        print("OP.GG tournament snapshot unchanged; no file write needed.")
        return
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Updated OP.GG {YEAR} full-series meta: {len(success)} sources, {total_games} games in weighted dataset")

if __name__ == "__main__":
    main()
