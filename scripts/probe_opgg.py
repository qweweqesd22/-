import json, re, urllib.request
url = "https://esports.op.gg/worlds/stats/champion?hl=en_US"
headers = {
 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
 "Accept-Language": "en-US,en;q=0.9,ko;q=0.8",
 "Cache-Control": "no-cache",
 "Referer": "https://esports.op.gg/",
}
def fetch(url):
 req=urllib.request.Request(url,headers=headers)
 with urllib.request.urlopen(req,timeout=25) as r:
  return r.read().decode("utf-8","replace")
html=fetch(url)
m=re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',html,re.S)
if m:
 data=json.loads(m.group(1))
 props=data.get("props",{}).get("pageProps",{})
 for league in props.get("leagues",[]):
  if league.get("shortName") in ("EWC","Worlds","MSI","LCK","LPL"):
   series=[]
   for ser in league.get("series",[]):
    if ser.get("year")==2026:
     series.append({"serieId":ser.get("id"),"season":ser.get("season"),"tournaments":[{"id":t.get("id"),"name":t.get("name")} for t in ser.get("tournaments",[])]})
   print("[LEAGUE_STAGES]",league.get("shortName"),json.dumps(series,ensure_ascii=False))
srcs=re.findall(r'<script[^>]+src="([^"]+)"',html)
print("[SCRIPT_COUNT]",len(srcs))
for src in srcs:
 if src.startswith("/"): src="https://esports.op.gg"+src
 try:
  js=fetch(src)
  names=re.findall(r"\bquery\s+([A-Za-z][A-Za-z0-9_]*)",js)
  interesting=[n for n in names if any(k in n.lower() for k in ["champ","stat","tournament","league","match"])]
  if interesting or "stats/champion" in js:
   print("[CHUNK]",src,"bytes",len(js),"queryNames",interesting)
   for term in ["championStatisticsByTournament","championStatsByTournament","championStatistics","ChampionStats","championStats"]:
    pos=0;count=0
    while (pos:=js.find(term,pos))>=0 and count<8:
     print("[SNIP]",term,js[max(0,pos-500):pos+1500])
     pos+=len(term);count+=1
 except Exception as e:
  print("[CHUNK_ERROR]",src,str(e))
