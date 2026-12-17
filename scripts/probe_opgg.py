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
print("[HTML]",len(html),"Seraphine",("Seraphine" in html))
m=re.search(r'<script[^>]*id="__NEXT_DATA__"[^>]*>(.*?)</script>',html,re.S)
if m:
 try:
  data=json.loads(m.group(1))
  print("[NEXT_KEYS]",list(data.keys()))
  props=data.get("props",{}).get("pageProps",{})
  print("[PAGEPROPS_KEYS]",list(props.keys()))
  print("[PAGEPROPS]",json.dumps(props,ensure_ascii=False)[:6000])
 except Exception as e: print("[NEXT_ERROR]",e,m.group(1)[:1000])
else: print("[NO_NEXT_DATA]")
srcs=re.findall(r'<script[^>]+src="([^"]+)"',html)
print("[SCRIPT_COUNT]",len(srcs))
for src in srcs[:30]:
 if src.startswith("/"): src="https://esports.op.gg"+src
 try:
  js=fetch(src)
  hits=[]
  for term in ["graphql","tournamentId","championStats","ChampionStats","stats/champion","__query__"]:
   if term.lower() in js.lower(): hits.append(term)
  if hits:
   print("[CHUNK]",src,"bytes",len(js),"hits",hits)
   for term in ["__query__","tournamentId","championStats","stats/champion"]:
    i=js.lower().find(term.lower())
    if i>=0: print("[SNIP]",term,js[max(0,i-250):i+700])
 except Exception as e: print("[CHUNK_ERROR]",src,str(e))
