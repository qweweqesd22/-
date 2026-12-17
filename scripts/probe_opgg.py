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
print("[SCRIPT_URLS]",json.dumps(srcs))
for src in srcs:
 if src.startswith("/"): src="https://esports.op.gg"+src
 try:
  js=fetch(src)
  names=re.findall(r"\bquery\s+([A-Za-z][A-Za-z0-9_]*)",js)
  if names:
   print("[QUERIES]",src,json.dumps(names))
  terms=["CoreChampionStatistic","championStatisticsByTournament","championStatsByTournament","championStatistics","ChampionStats","championStats","statisticsByTournament","matches/graphql","__query__"]
  for term in terms:
   pos=0;count=0
   while (pos:=js.find(term,pos))>=0 and count<12:
    print("[SNIP]",src,term,js[max(0,pos-450):pos+1300])
    pos+=len(term);count+=1
 except Exception as e:
  print("[CHUNK_ERROR]",src,str(e))

query = """
query ListChampionStatisticsBySerieId($serieId: ID!, $teamId: ID, $championId: ID, $playerId: ID) {
  championStatisticsBySerie(serieId: $serieId, teamId: $teamId, championId: $championId, playerId: $playerId) {
    tournamentId championId bans presence position games wins loses winRate kda kills deaths assists
    wardsPlaced wardsKilled dpm dtpm gpm cspm dpgr firstBlood firstTower
  }
}
"""
body=json.dumps({"operationName":"ListChampionStatisticsBySerieId","variables":{"serieId":"741"},"query":query}).encode()
req=urllib.request.Request("https://esports.op.gg/matches/graphql",data=body,headers={
 **headers,"Content-Type":"application/json","Origin":"https://esports.op.gg",
 "Referer":"https://esports.op.gg/worlds/stats/champion?hl=en_US"
})
try:
 with urllib.request.urlopen(req,timeout=30) as r:
  result=r.read().decode("utf-8","replace")
  print("[GRAPHQL]",r.status,r.headers.get("Content-Type"),len(result),result[:6000])
except Exception as e:
 print("[GRAPHQL_ERROR]",type(e).__name__,str(e))
