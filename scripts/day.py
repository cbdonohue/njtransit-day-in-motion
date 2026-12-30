#!/usr/bin/env python3
"""usage: python3 -I day.py rail.zip bus.zip YYYYMMDD outdir   (standard library only)"""
import csv,io,json,math,os,sys,zipfile
from collections import defaultdict,Counter
from datetime import date,timedelta
rail,bus,D,out=sys.argv[1:5]
day=date(int(D[:4]),int(D[4:6]),int(D[6:]));os.makedirs(out,exist_ok=True)
KX=math.cos(math.radians(40.2))*111320;KY=110950
def rows(z,n):
    m=[x for x in z.namelist() if x.split('/')[-1]==n]
    if not m:return
    with z.open(m[0]) as f:
        for r in csv.DictReader(io.TextIOWrapper(f,'utf-8-sig',newline='')):
            yield {(k or '').strip():(v.strip() if isinstance(v,str) else '') for k,v in r.items()}
def secs(s):
    if not s:return None
    h,m,x=s.split(':');return int(h)*3600+int(m)*60+int(x)
def fl(s):
    try:return float(s)
    except(ValueError,TypeError):return None
def services(z,d):
    s=d.strftime('%Y%m%d');wd=['monday','tuesday','wednesday','thursday','friday','saturday','sunday'][d.weekday()];a=set()
    for r in rows(z,'calendar.txt'):
        if r.get(wd)=='1' and r['start_date']<=s<=r['end_date']:a.add(r['service_id'])
    for r in rows(z,'calendar_dates.txt'):
        if r['date']==s:(a.add if r['exception_type']=='1' else a.discard)(r['service_id'])
    return a
def dp(p,tol):
    keep={0,len(p)-1};st=[(0,len(p)-1)]
    while st:
        a,b=st.pop();ax,ay=p[a];dx=p[b][0]-ax;dy=p[b][1]-ay;L=dx*dx+dy*dy;bd=-1;bi=0
        for i in range(a+1,b):
            x=p[i][0]-ax;y=p[i][1]-ay;t=max(0,min(1,(x*dx+y*dy)/L)) if L else 0
            d=math.hypot(x-t*dx,y-t*dy)
            if d>bd:bd=d;bi=i
        if bd>tol:keep.add(bi);st+=[(a,bi),(bi,b)]
    return sorted(keep)
def cum(p):
    c=[0.]
    for a,b in zip(p,p[1:]):c.append(c[-1]+math.hypot(b[0]-a[0],b[1]-a[1]))
    return c
def interp(xs,ys,x):
    if x<=xs[0]:return ys[0]
    if x>=xs[-1]:return ys[-1]
    lo,hi=0,len(xs)-1
    while hi-lo>1:
        m=(lo+hi)//2
        if xs[m]<=x:lo=m
        else:hi=m
    w=xs[hi]-xs[lo];return ys[lo]+(ys[hi]-ys[lo])*((x-xs[lo])/w if w else 0)
def project(p,c,stops):
    """best non-decreasing positions of stops along line p"""
    prev=None;back=[];n=len(p)-1
    for sx,sy in stops:
        cost=[];pos=[]
        for i in range(n):
            ax,ay=p[i];dx=p[i+1][0]-ax;dy=p[i+1][1]-ay;L=dx*dx+dy*dy
            t=max(0,min(1,((sx-ax)*dx+(sy-ay)*dy)/L)) if L else 0
            cost.append((sx-ax-t*dx)**2+(sy-ay-t*dy)**2);pos.append(c[i]+t*(c[i+1]-c[i]))
        frm=[0]*n
        if prev:
            b=0
            for i in range(n):
                if prev[i]<prev[b]:b=i
                frm[i]=b;cost[i]+=prev[b]
        back.append((frm,pos));prev=cost
    i=min(range(n),key=lambda k:prev[k]);r=[]
    for frm,pos in reversed(back):r.append(pos[i]);i=frm[i]
    r.reverse()
    for k in range(1,len(r)):r[k]=max(r[k],r[k-1])
    return r
R=[];S=[];P=[];T=[];H=[];Hi={};stations=[];note=Counter();daycount=defaultdict(dict);Pi={}
def hs(s):
    if s not in Hi:Hi[s]=len(H);H.append(s)
    return Hi[s]
for feed,path in(('rail',rail),('bus',bus)):
    z=zipfile.ZipFile(path);today=services(z,day);yest=services(z,day-timedelta(1))
    print(feed,[i.filename for i in z.infolist()],[(r.get('feed_start_date'),r.get('feed_end_date'),r.get('feed_version')) for r in rows(z,'feed_info.txt')])
    ri={}
    for r in rows(z,'routes.txt'):
        ri[r['route_id']]=len(R);R.append([feed,int(r['route_type']),r.get('route_short_name',''),r.get('route_long_name',''),r.get('route_color','')])
    trips={};sc=Counter()
    for r in rows(z,'trips.txt'):
        sc[r['service_id']]+=1
        if r['service_id'] in today or r['service_id'] in yest:
            trips[r['trip_id']]=(r['service_id'],ri[r['route_id']],r.get('shape_id',''),r.get('trip_headsign',''))
    for k in range(28):
        d=day+timedelta(k-9);daycount[str(d)][feed]=sum(sc[s] for s in services(z,d))
    st={r['stop_id']:(r['stop_name'],float(r['stop_lat']),float(r['stop_lon'])) for r in rows(z,'stops.txt') if fl(r.get('stop_lat'))is not None}
    shp=defaultdict(list);want={t[2] for t in trips.values()}
    for r in rows(z,'shapes.txt'):
        if r['shape_id'] in want:shp[r['shape_id']].append((int(r['shape_pt_sequence']),float(r['shape_pt_lon']),float(r['shape_pt_lat']),fl(r.get('shape_dist_traveled'))))
    times=defaultdict(list)
    for r in rows(z,'stop_times.txt'):
        if r['trip_id'] in trips:times[r['trip_id']].append((int(r['stop_sequence']),r['stop_id'],secs(r.get('arrival_time')),secs(r.get('departure_time')),fl(r.get('shape_dist_traveled'))))
    used={};geo={};pcache={};railstops=set()
    def getgeo(sid,stopids):
        k=sid if len(shp.get(sid,()))>1 else ('s',stopids)
        if k in geo:return geo[k]
        if k==sid:a=sorted(shp[sid]);note[feed+' shapes']+=1
        else:a=[(i,st[s][2],st[s][1],None) for i,s in enumerate(stopids)];note[feed+' no-shape patterns']+=1
        q=[]
        for x in a:
            if not q or (x[1],x[2])!=(q[-1][1],q[-1][2]):q.append(x)
        if len(q)<2:geo[k]=None;return None
        xy=[(x[1]*KX,x[2]*KY) for x in q];c=cum(xy);sd=[x[3] for x in q]
        if None in sd or any(b<a for a,b in zip(sd,sd[1:])) or sd[-1]<=sd[0]:sd=None
        ks=dp(xy,12);ip=[(round(q[i][1]*1e5),round(q[i][2]*1e5)) for i in ks]
        cs=cum([(a/1e5*KX,b/1e5*KY) for a,b in ip])
        geo[k]=dict(xy=xy,c=c,sd=sd,km=[c[i] for i in ks],cs=cs,ip=ip,i=None);return geo[k]
    for tid,l in times.items():
        sv,rt,sid,head=trips[tid];l.sort()
        l=[x for x in l if x[1] in st]
        l=[(s,p,a if a is not None else d,d if d is not None else a,m) for s,p,a,d,m in l]
        while l and l[0][2] is None:l.pop(0)
        while l and l[-1][2] is None:l.pop()
        if len(l)<2:note[feed+' skipped short']+=1;continue
        ids=tuple(x[1] for x in l);g=getgeo(sid,ids)
        if not g or g['cs'][-1]<=0:note[feed+' skipped geometry']+=1;continue
        ck=(sid,ids,tuple(x[4] for x in l))
        if ck not in pcache:
            sxy=[(st[s][2]*KX,st[s][1]*KY) for s in ids];pos=None;ms=ck[2]
            if g['sd'] and None not in ms and all(b>=a for a,b in zip(ms,ms[1:])) and ms[-1]>ms[0]:
                pos=[interp(g['sd'],g['c'],m) for m in ms]
                X=[a[0] for a in g['xy']];Y=[a[1] for a in g['xy']]
                e=sorted(math.hypot(interp(g['c'],X,p)-a,interp(g['c'],Y,p)-b) for p,(a,b) in zip(pos,sxy))
                if e[len(e)*3//4]>150:pos=None
            note[feed+(' patterns by feed distance' if pos else ' patterns by projection')]+=1
            if not pos:pos=project(g['xy'],g['c'],sxy)
            pcache[ck]=[interp(g['km'],g['cs'],p) for p in pos]
        pos=pcache[ck];kn=[]
        for x,p in zip(l,pos):
            if x[2] is None:continue
            kn.append((x[2],p))
            if x[3]>x[2]:kn.append((x[3],p))
        if any(b[0]<a[0] for a,b in zip(kn,kn[1:])):note[feed+' time goes backwards, sorted']+=1;kn=[(t,p) for t,p in zip(sorted(k[0] for k in kn),[k[1] for k in kn])]
        if kn[-1][0]<=kn[0][0]:note[feed+' skipped zero duration']+=1;continue
        # drop knots that a straight line reproduces to within 80 m
        keep={0,len(kn)-1};stack=[(0,len(kn)-1)]
        while stack:
            a,b=stack.pop();bd=-1;bi=0;w=kn[b][0]-kn[a][0]
            for i in range(a+1,b):
                e=abs(kn[a][1]+(kn[b][1]-kn[a][1])*((kn[i][0]-kn[a][0])/w if w else 0)-kn[i][1])
                if e>bd:bd=e;bi=i
            if bd>80:keep.add(bi);stack+=[(a,bi),(bi,b)]
        t0=kn[0][0];L=g['cs'][-1];f=[]
        for i in sorted(keep):f+=[kn[i][0]-t0,round(kn[i][1]/L*1e4)]
        runs=([0] if sv in today else [])+([-86400] if sv in yest else [])
        for off in runs:
            if kn[-1][0]+off<=0 or t0+off>=86400:continue
            if g['i'] is None:
                g['i']=len(S);q=[g['ip'][0][0],g['ip'][0][1]]
                for a,b in zip(g['ip'],g['ip'][1:]):q+=[b[0]-a[0],b[1]-a[1]]
                S.append(q)
            key=(g['i'],rt,hs(head),tuple(f))
            if key not in Pi:Pi[key]=len(P);P.append([key[0],rt,key[2],f])
            T.append([Pi[key],t0+off]);note[feed+(' trips' if off==0 else ' trips carried over from the night before')]+=1
            if feed=='rail':railstops.update((s,R[rt][1]) for s in ids)
    if feed=='rail':
        for s,ty in sorted(railstops):stations.append([st[s][0],round(st[s][2],5),round(st[s][1],5),ty])
T.sort(key=lambda t:t[1])
def dump(n,rs):
    with open(os.path.join(out,n),'w') as f:f.write('[\n'+',\n'.join(json.dumps(r,separators=(',',':')) for r in rs)+'\n]\n')
dump('routes.json',R);dump('shapes.json',S);dump('profiles.json',P);dump('trips.json',T);dump('headsigns.json',H);dump('stations.json',stations)
hr=Counter()
for p,t in T:
    e=t+P[p][3][-2]
    for h in range(24):
        if t<=h*3600<e:hr[h,R[P[p][1]][0]]+=1
print('DATE',day,day.strftime('%A'));print(json.dumps(note,indent=1));print('trips scheduled by date',json.dumps(daycount))
print('moving on the hour',{h:(hr[h,'rail'],hr[h,'bus']) for h in range(24)})
print('trips by route type',Counter((R[P[p][1]][0],R[P[p][1]][1]) for p,_ in T));print('rail routes',[r for r in R if r[0]=='rail'])
for n in sorted(os.listdir(out)):print(n,os.path.getsize(os.path.join(out,n)))
