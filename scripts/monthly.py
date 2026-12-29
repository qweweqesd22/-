"""Build compact game records for independent monthly draft samples."""
import csv, io, json, urllib.request, datetime, collections, pathlib, re
from urllib.parse import urlencode
from html import unescape
from http.cookiejar import CookieJar

def drive(year):
    filename=f'{year}_LoL_esports_match_data_from_OraclesElixir.csv'
    folder='1gLSw0RLjBbtaNy0dgnGQDAZOHIgCe-HH'
    opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
    listing=unescape(opener.open('https://drive.google.com/drive/folders/'+folder,timeout=40).read().decode()).replace('\\x22','"')
    ids=[]
    for hit in re.finditer(re.escape(filename),listing):
        matches=re.findall(r'(?:data-id="|\[")([\w-]{25,})"',listing[:hit.start()][-2000:])
        if matches and matches[-1] not in ids: ids.append(matches[-1])
    for file_id in ids:
        url='https://drive.usercontent.google.com/download?export=download&id='+file_id
        res=opener.open(url,timeout=120)
        if 'html' in res.headers.get('Content-Type',''):
            html=res.read().decode()
            fields=dict(re.findall(r'name="([\w-]+)" value="([^"]*)"',html))
            if filename not in html or 'confirm' not in fields:
                print('No matching CSV in form',file_id,re.findall('<title>(.*?)</title>',html))
                continue
            res=opener.open('https://drive.usercontent.google.com/download?'+urlencode(fields),timeout=120)
        if 'html' not in res.headers.get('Content-Type','') and filename in res.headers.get('Content-Disposition',''):
            print('Found public CSV',filename,file_id)
            return res
    raise ValueError('Season not available')

def download(year):
    try:
        return drive(year)
    except Exception as exc:
        if year!=2026: raise
        print('Using archived 2026 CSV:',exc)
        return urllib.request.urlopen('https://raw.githubusercontent.com/BOLINAKT/gabinete-lol/91473e3e1662c1b8b8ce4ebd716c8691659fb9e9/CSV_DIARIO/2026_LoL_esports_match_data_from_OraclesElixir.csv',timeout=120)

def collect(year):
    games=collections.defaultdict(dict)
    leagues={'LCK':'LCK','LCKCUP':'LCK','LPL':'LPL','MSI':'MSI','WLD':'Worlds','WLDS':'Worlds','WCS':'Worlds','WC':'Worlds','WORLDSMAIN':'Worlds','WORLDS':'Worlds','EWC':'EWC'}
    with download(year) as response:
        reader=csv.DictReader(io.TextIOWrapper(response,encoding='utf-8-sig'))
        if 'gameid' not in reader.fieldnames: raise ValueError('Invalid CSV')
        events=collections.Counter()
        for row in reader:
            if row['position']=='team' and row['side']=='Blue' and row['date'][5:7]>='09': events[row['league']]+=1
            league=leagues.get(re.sub('[^A-Z]','',row['league'].upper()))
            if not league or not row['gameid']: continue
            games[league,row['gameid']][row['side'].lower(),row['position'].lower()]=row
    print('Fall events',events)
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
        if rows and (not data.get(str(year)) or rows[-1][0]>=data[str(year)][-1][0]): data[str(year)]=rows
    path.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')))
