"""Build compact game records for independent monthly draft samples."""
import csv, io, json, urllib.request, datetime, collections, pathlib, re
from concurrent.futures import ThreadPoolExecutor

def collect(year):
    url=f"https://oracleselixir-downloadable-match-data.s3.us-east-2.amazonaws.com/{year}_LoL_esports_match_data_from_OraclesElixir.csv"
    games=collections.defaultdict(dict)
    leagues={'LCK':'LCK','LCKCUP':'LCK','LPL':'LPL','MSI':'MSI','WCS':'Worlds','WORLDS':'Worlds','EWC':'EWC'}
    with urllib.request.urlopen(url,timeout=90) as response:
        for row in csv.DictReader(io.TextIOWrapper(response,encoding='utf-8-sig')):
            league=leagues.get(re.sub('[^A-Z]','',row['league'].upper()))
            if not league or not row['gameid']: continue
            games[league,row['gameid']][row['side'].lower(),row['position'].lower()]=row
    out=[]
    for (league,_),rows in games.items():
        try:
            b,r=[rows[s,'team'] for s in ('blue','red')]
            date=(datetime.datetime.fromisoformat(b['date'].replace('Z','+00:00'))+datetime.timedelta(hours=9)).date()
            patch=b['patch'].strip()
            if not re.fullmatch(r'\d+\.\d+(?:\.\d+)?',patch): patch='?'
            teams=[[rows[s,p]['champion'].strip() for p in ('top','jng','mid','bot','sup')] for s in ('blue','red')]
            if len(set(sum(teams,[])))!=10 or not all(sum(teams,[])): continue
            bans=[t.get('ban'+str(i),'').strip() for t in (b,r) for i in range(1,6)]
            bans=[x for x in bans if x and x.lower() not in ('none','nan','no ban','-')]
            first=b.get('pick1','').strip()
            win=int(float(b['result']))
            if win not in (0,1) or win+int(float(r['result']))!=1: continue
            out.append([str(date),league,patch,win,teams,bans,first if first in teams[0] else ''])
        except (KeyError,ValueError): continue
    if not out: raise ValueError(f'No eligible games in {year}')
    print(year,collections.Counter(x[0][:7] for x in out),collections.Counter(x[1] for x in out),sum(bool(x[-1]) for x in out))
    return sorted(out)

if __name__=='__main__':
    path=pathlib.Path('data/monthly.json')
    data=json.loads(path.read_text()) if path.exists() else {}
    now=datetime.date.today().year
    for year in sorted({2026,max(2026,now-1),now}):
        if year<2026 or (year<now-1 and str(year) in data): continue
        try: rows=collect(year)
        except Exception as exc:
            print(year,exc)
            if year==2026 and not data: raise
            if year==now and str(year) in data: raise
            continue
        if len(rows)<len(data.get(str(year),[]))*.95: raise ValueError('Unexpected loss of games')
        data[str(year)]=rows
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
