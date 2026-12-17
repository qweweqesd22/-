import urllib.request
urls = [
 "https://esports.op.gg/worlds/stats/champion?hl=en_US",
 "https://esports.op.gg/ewc/stats/champion?hl=en_US",
 "https://esports.op.gg/leagues/Worlds/2026?hl=en_US",
]
headers = {
 "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
 "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
 "Accept-Language": "en-US,en;q=0.9,ko;q=0.8",
 "Cache-Control": "no-cache",
 "Referer": "https://esports.op.gg/",
}
for url in urls:
 try:
  req=urllib.request.Request(url,headers=headers)
  with urllib.request.urlopen(req,timeout=20) as r:
   body=r.read()
   text=body.decode("utf-8","replace")
   print(f"[DIRECT] {r.status} {r.headers.get('Content-Type')} bytes={len(body)} url={url}")
   print(f"[MARKERS] Seraphine={('Seraphine' in text)} tournamentId={('tournamentId' in text)} nextData={('__NEXT_DATA__' in text)} graphql={('graphql' in text)}")
   print("[PREFIX]",text[:1200].replace("\n"," ")[:1200])
 except Exception as e:
  print(f"[DIRECT ERROR] {url}: {type(e).__name__}: {e}")
