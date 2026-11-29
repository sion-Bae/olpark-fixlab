import csv,collections,datetime as dt,os,json,re,sys
"""
공공데이터 원본(CSV, CP949)으로 데모에 내장한 data.json을 다시 만드는 스크립트.
사용법: python build_data.py 수영장강좌.csv 스포츠센터강좌.csv 입출차정보.csv 주차장혼잡도.csv data.json
  1) 한국체육산업개발주식회사_올림픽수영장 강좌정보
  2) 한국체육산업개발주식회사_올림픽공원스포츠센터 강좌정보
  3) 한국체육산업개발주식회사_올림픽공원 입출차정보 (2024-07)
  4) 한국체육산업개발주식회사_주차장 혼잡도 정보
"""
FILES=dict(zip(['pool','center','inout','cong'],sys.argv[1:5])); out=sys.argv[5]
rd=lambda k:list(csv.reader(open(FILES[k],encoding='cp949')))
TODAY='2026-11-29'
L=[]
# 올림픽수영장 강좌정보
A=rd('pool')[1:]; best={}
for r in A:
    s,e=r[11].split('~')
    if e<TODAY or s>'2026-12-31': continue
    k=r[1]
    if k not in best or r[3]>best[k][3]: best[k]=r
for r in best.values():
    t=r[6].replace('~','-')
    L.append(dict(c='올림픽수영장',s=r[4].strip(),n=re.sub(r'\s+',' ',r[5]).strip(),t=t,cap=int(r[7] or 0),d=r[8],g=r[9].strip(),fee=int(r[10] or 0)))
# 올림픽공원스포츠센터 강좌정보
B=rd('center')[1:]; best={}
for r in B:
    if r[12]<TODAY or r[11]>'2026-12-31' or not r[4]: continue
    k=r[1]
    if k not in best or r[3]>best[k][3]: best[k]=r
for r in best.values():
    L.append(dict(c='올림픽공원스포츠센터',s=r[4].strip(),n=re.sub(r'\s+',' ',r[5]).strip(),t=r[6].strip(),cap=int(r[7] or 0),d=r[8].replace('(','').replace(')',''),g=r[9].strip(),fee=int(re.sub(r'\D','',r[10]) or 0)))
L=[x for x in L if re.match(r'\d\d:\d\d-\d\d:\d\d',x['t'])]
seen=set(); L2=[]
for x in sorted(L,key=lambda x:(x['c'],x['s'],x['t'],x['n'])):
    k=(x['c'],x['n'],x['t'],x['d'])
    if k in seen: continue
    seen.add(k); L2.append(x)
print('lessons',len(L2),collections.Counter(x['c'] for x in L2))
# 입출차 2024-07 -> 시간대별 주차 중 차량 수
P=lambda s:dt.datetime.strptime(s,'%Y-%m-%d %H:%M')
occ=collections.Counter(); 
for r in rd('inout')[1:]:
    try: a,b=P(r[1]),P(r[2])
    except: continue
    if b<a or (b-a).total_seconds()>86400: continue
    t=a.replace(minute=30)
    if t<a: t+=dt.timedelta(hours=1)
    while t<=b:
        if t.month==7 and t.year==2024: occ[(t.date(),t.hour)]+=1
        t+=dt.timedelta(hours=1)
days=[dt.date(2024,7,d) for d in range(1,32)]
prof={}
for nm,sel in (('weekday',lambda d:d.weekday()<5),('weekend',lambda d:d.weekday()>=5)):
    ds=[d for d in days if sel(d)]
    prof[nm]=dict(days=len(ds),h=[[h,round(sum(occ[(d,h)] for d in ds)/len(ds))] for h in range(9,23)])
# 주차장 혼잡도
Z=rd('cong')[1:]; zc=collections.defaultdict(collections.Counter)
for r in Z: zc[r[2]][r[3]]+=1
zones=[dict(z=z,calm=round(c['원활']/sum(c.values()),2),full=round(c['만차']/sum(c.values()),2),n=sum(c.values())) for z,c in zc.items() if sum(c.values())>=20]
zones.sort(key=lambda x:-x['calm'])
print(zones)
print(prof)
json.dump(dict(lessons=L2,profile=prof,zones=zones,zoneRange=[min(r[4] for r in Z),max(r[4] for r in Z)]),open(out,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(os.path.getsize(out))
