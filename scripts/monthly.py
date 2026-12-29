"""Build compact game records for independent monthly draft samples."""
import csv, io, json, urllib.request, datetime, collections, pathlib, re
from urllib.parse import urljoin
from html import unescape

def read(url):
    return urllib.request.urlopen(url,timeout=45).read().decode()

def download(year):
    filename=f'{year}_LoL_esports_match_data_from_OraclesElixir.csv'
    try:
        base='https://master.d36liwrx5rvjnc.amplifyapp.com/tools/downloads'
        html=read(base)
        print("scripts",re.findall(r'src="([^"]+\\.js)"',html)[:8])
        for src in re.findall(r'src="([^"]+\.js)"',html):
            if not src.startswith(('/static/js/','static/js/')): continue
            js=read(urljoin('https://master.d36liwrx5rvjnc.amplifyapp.com/',src))
            folders=re.findall(r'drive.google.com/drive/(?:u/\d+/)?folders/([\w-]+)',js)
            for folder in set(folders):
                print('Public data folder',folder)
                listing=unescape(read('https://drive.google.com/drive/folders/'+folder)).replace('\\x22','"')
                for hit in re.finditer(re.escape(filename),listing):
                    ids=re.findall(r'(?:data-id="|\[")([\w-]{25,})"',listing[:hit.start()][-2000:])
                    if ids:
                        print('Found public CSV',filename,ids[-1])
                        url='https://drive.usercontent.google.com/download?export=download&confirm=t&id='+ids[-1]
                        res=urllib.request.urlopen(url,timeout=120)
                        if 'html' not in res.headers.get('Content-Type',''): return res
        print('No public file found')
    except Exception as exc: print('Drive unavailable',exc)
    if year==2026:
        print('Trying archived OE mirror')
        return urllib.request.urlopen('https://raw.githubusercontent.com/chrisvu1007/league-of-legends-match-predictor/main/data/'+filename,timeout=100)
    raise ValueError('Season not yet published')

def collect(year):
    games=collections.defaultdict(dict)
    leagues={'LCK':'LCK','LCKCUP':'LCK','LPL':'LPL','MSI':'MSI','WCS':'Worlds','WORLDS':'Worlds','EWC':'EWC'}
    with download(year) as response:
        reader=csv.DictReader(io.TextIOWrapper(response,encoding='utf-8-sig'))
        print(reader.fieldnames[:33])
        for row in reader:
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
