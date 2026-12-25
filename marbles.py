"""Your GitHub contributions become marbles and set off a chain reaction. Real 2D physics, baked into one SVG."""
import argparse, json, math, os, random, sys, urllib.error, urllib.request
from html import escape
import pymunk as pm
W,H=840,500; T=16.0; FPS=20; SUB=16
GX,GY,P,C=66,52,13.4,10.6            # calendar grid
GREEN=["#F3DDA6","#8FD694","#46B866","#1F8F4A","#0E5C33"]
INK,CORAL,TEAL,SUN="#2B2540","#F2603C","#1FA3A3","#FFC531"
FONT="font-family=\"-apple-system,'Segoe UI',Helvetica,Arial,sans-serif\""
def simulate(days):
    """Try small timing changes until every step of the machine fires."""
    best=None
    for k in range(12):
        r=run(days,k); ev=r[3]
        if best is None or len(ev)>len(best[3]): best=r
        if "bell" in ev and ev["bell"]<T-2.6: return r
    return best
def run(days,k):
    act=[d for d in days if d["n"]>0]
    if len(act)>40: act=[act[round(i*(len(act)-1)/39)] for i in range(40)]
    if not act: act=[dict(days[-1])]
    rnd=random.Random(k)
    s=pm.Space(); s.gravity=(0,1400); s.iterations=30
    static=[]
    def seg(a,b,r=4,f=.25,e=.1):
        q=pm.Segment(s.static_body,a,b,r); q.friction=f; q.elasticity=e; s.add(q); static.append((a,b,r))
    seg((796,150),(118,214)); seg((796,112),(796,150))          # ramp under the calendar
    seg((48,176),(48,262)); seg((48,262),(372,300)); seg((372,300),(402,330))   # turn, second ramp, chute
    seg((402,330),(716,330),f=.9)                                # domino shelf
    seg((796,306),(796,364)); seg((796,364),(300,432))           # big ball ramp
    seg((40,474),(330,474),f=.7); seg((40,440),(40,474)); seg((330,452),(330,474))
    dyn=[]
    def body(b,kind,**k): dyn.append(dict(b=b,kind=kind,tr=[],**k))
    wh=pm.Body(.25,60); wh.position=(236,244); shp=[]
    for j in range(3):
        a=j*math.pi/3+.3; c,q=20*math.cos(a),20*math.sin(a)
        x=pm.Segment(wh,(-c,-q),(c,q),2.5); x.friction=.2; x.elasticity=.1; shp.append(x)
    mot=pm.SimpleMotor(s.static_body,wh,3.2); mot.max_force=9000; s.add(wh,*shp,pm.PivotJoint(s.static_body,wh,(236,244)),mot); body(wh,"wheel")
    for i in range(10):
        b=pm.Body(.14,pm.moment_for_box(.14,(7,42))); b.position=(444+i*25,330-4-21.1); q=pm.Poly.create_box(b,(7,42),.5); q.friction=.45; q.elasticity=.05
        s.add(b,q); body(b,"domino",i=i)
    bb=pm.Body(1.3,pm.moment_for_circle(1.3,0,14)); bb.position=(702,330-4-14); q=pm.Circle(bb,14); q.friction=.5; q.elasticity=.2; s.add(bb,q); body(bb,"big",r=14)
    be=pm.Body(1.2,1200,); be.position=(266,352); q=pm.Poly(be,[(-9,28),(9,28),(24,66),(-24,66)],radius=1); q.friction=.2; q.elasticity=.35
    be.center_of_gravity=(0,46); s.add(be,q,pm.PivotJoint(s.static_body,be,(266,352)),pm.DampedRotarySpring(s.static_body,be,0,0,2500)); body(be,"bell")
    span=min(4.0,.3*len(act)); queue=[(.4+span*i/max(1,len(act)-1)+rnd.uniform(0,.08)*(k>0),d) for i,d in enumerate(act)]
    queue.sort(key=lambda z:z[0]); ev={}; N=int(T*FPS)+1; h=1/FPS/SUB
    for f in range(N):
        now=f/FPS
        while queue and queue[0][0]<=now:
            _,d=queue.pop(0); r=5.5+d["l"]*.75; m=.35+r*r*.009
            b=pm.Body(m,pm.moment_for_circle(m,0,r)); b.position=(GX+d["w"]*P+C/2,GY+d["d"]*P+C/2)
            q=pm.Circle(b,r); q.friction=.3; q.elasticity=.2; s.add(b,q); body(b,"marble",r=r,l=d["l"],d=d,t0=now)
        for o in dyn:
            b=o["b"]; o["tr"].append((now,b.position.x,b.position.y,math.degrees(b.angle)))
        if "dom" not in ev and abs(dyn[1]["b"].angle)>.4: ev["dom"]=now
        if "last" not in ev and abs(dyn[10]["b"].angle)>.4: ev["last"]=now
        if "big" not in ev and bb.position.y>340: ev["big"]=now
        if "bell" not in ev and abs(be.angle)>.12: ev["bell"]=now
        for _ in range(SUB): s.step(h)
    return act,static,dyn,ev
def n2(v): return f"{v:.1f}".rstrip("0").rstrip(".") if abs(v)>.04 else "0"
def reduce(p,tol):
    """keep only the frames a straight line cannot replace"""
    keep={0,len(p)-1}; st=[(0,len(p)-1)]
    while st:
        a,b=st.pop()
        if b-a<2: continue
        ta,tb=p[a][0],p[b][0]; m,k=0,None
        for i in range(a+1,b):
            u=(p[i][0]-ta)/(tb-ta); e=max(abs(p[i][j]-p[a][j]-(p[b][j]-p[a][j])*u) for j in range(1,len(p[i])))
            if e>m: m,k=e,i
        if m>tol: keep.add(k); st+=[(a,k),(k,b)]
    return [p[i] for i in sorted(keep)]
def kt(ts): return ";".join(f"{min(1,t/T):.4f}".rstrip("0").rstrip(".") or "0" for t in ts)
def move(tr,typ,tol):
    q=reduce([(t,x,y) if typ=="translate" else (t,a) for t,x,y,a in tr],tol)
    if len(q)<=2 and q[0][1:]==q[-1][1:]: return ""
    if q[0][0]>0: q=[(0,)+q[0][1:]]+q
    if q[-1][0]<T: q=q+[(T,)+q[-1][1:]]
    return f'<animateTransform attributeName="transform" type="{typ}" dur="{T:g}s" repeatCount="indefinite" keyTimes="{kt([z[0] for z in q])}" values="{";".join(" ".join(n2(v) for v in z[1:]) for z in q)}"/>'
def steps(attr,pairs,mode="linear"):
    return f'<animate attributeName="{attr}" dur="{T:g}s" repeatCount="indefinite" calcMode="{mode}" keyTimes="{kt([p[0] for p in pairs])}" values="{";".join(str(p[1]) for p in pairs)}"/>'
def draw(name,days):
    act,static,dyn,ev=simulate(days); total=sum(d["n"] for d in days); o=[]; a=o.append
    label=f"{name}: {total} contributions in the last year, as a marble machine"
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>')
    a(f'<defs><pattern id="peg" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="11" cy="11" r="1.7" fill="#EBC777"/></pattern></defs>')
    a(f'<rect width="{W}" height="{H}" rx="18" fill="#FFE3A0"/><rect width="{W}" height="{H}" rx="18" fill="url(#peg)"/>')
    a(f'<rect x="{GX-12}" y="{GY-10}" width="{53*P+21}" height="{7*P+17:.1f}" rx="9" fill="#FFF6DC"/>')
    a(f'<text x="{GX-12}" y="30" {FONT} font-size="19" font-weight="800" fill="{INK}">{escape(name)}</text>')
    rel={(o_["d"]["w"],o_["d"]["d"]):o_["t0"] for o_ in dyn if o_["kind"]=="marble"}
    grid={l:[] for l in range(5)}
    for d in days:
        x,y=GX+d["w"]*P,GY+d["d"]*P; k=(d["w"],d["d"])
        if k in rel and d["n"]:
            t=rel[k]; a(f'<rect x="{n2(x)}" y="{n2(y)}" width="{C}" height="{C}" rx="2.5" fill="{GREEN[d["l"]]}">'+steps("opacity",[(0,1),(t,1),(t+.12,.18),(T-.3,.18),(T,1)])+'</rect>')
        else: grid[d["l"]].append(f"M{n2(x)} {n2(y)}h{C}v{C}h-{C}z")
    for l,g in grid.items():
        if g: a(f'<path d="{"".join(g)}" fill="{GREEN[l]}" stroke="{GREEN[l]}" stroke-width="1" stroke-linejoin="round"/>')
    a(f'<g stroke="{INK}" stroke-width="8" stroke-linecap="round" fill="none"><path d="{"".join(f"M{p[0]} {p[1]}L{q[0]} {q[1]}" for p,q,_ in static)}"/><path d="M266 292V352" stroke-width="2.5"/></g>')
    a(f'<g fill="#FFE3A0">'+"".join(f'<circle cx="{x}" cy="{y}" r="1.8"/>' for x,y in((118,214),(796,150),(48,262),(372,300),(716,330),(796,364),(300,432),(48,176),(402,330)))+'</g>')
    tb=ev.get("bell",T-2.5)
    a('<g>'+steps("opacity",[(0,0),(.25,1),(T-.35,1),(T,0)]))
    for z in dyn:
        k=z["kind"]; tr=z["tr"]; _,x,y,an=tr[0]
        if k=="wheel":
            a(f'<g transform="translate({x:g} {y:g})"><g>{move(tr,"rotate",2)}<g stroke="{TEAL}" stroke-width="5.5" stroke-linecap="round">'+"".join(f'<path d="M{-20*math.cos(j*math.pi/3+.3):.1f} {-20*math.sin(j*math.pi/3+.3):.1f}L{20*math.cos(j*math.pi/3+.3):.1f} {20*math.sin(j*math.pi/3+.3):.1f}"/>' for j in range(3))+f'</g><circle r="5" fill="{INK}"/></g></g>')
        elif k=="domino":
            a(f'<g transform="translate({n2(x)} {n2(y)})">{move(tr,"translate",.4)}<g>{move(tr,"rotate",.9)}<rect x="-4" y="-21.5" width="8" height="43" rx="2.2" fill="{CORAL if z["i"]%2 else "#D8452A"}"/></g></g>')
        elif k=="big":
            a(f'<g transform="translate({n2(x)} {n2(y)})">{move(tr,"translate",.4)}<circle r="14" fill="{TEAL}"/><g>{move(tr,"rotate",5)}<path d="M-13 -5A14 14 0 0 1 13 -5A30 30 0 0 1 -13 -5z" fill="#7FD6D0"/></g></g>')
        elif k=="bell":
            a(f'<g transform="translate({x:g} {y:g})"><g>{move(tr,"rotate",.5)}<path d="M0 0V26" stroke="{INK}" stroke-width="2.5"/><circle cy="67" r="6" fill="{INK}"/><path d="M-8 27a8 8 0 0 1 16 0c0 16 5 24 16 36a3 3 0 0 1-2 5H-22a3 3 0 0 1-2-5c11-12 16-20 16-36z" fill="{SUN}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/></g></g>')
        else:
            t=z["t0"]; r=z["r"]
            a(f'<g transform="translate({n2(x)} {n2(y)})" opacity="0">{steps("opacity",[(0,0),(t,1),(T,1)],"discrete")}{move(tr,"translate",.4)}<circle r="{r:g}" fill="{GREEN[max(2,z["l"])] if z["l"]!=1 else "#6CC57A"}"/><circle cx="{-r*.3:.1f}" cy="{-r*.35:.1f}" r="{r*.28:.1f}" fill="#fff" opacity=".75"/></g>')
    # finale
    for j in range(3):
        t=tb+.16*j; a(f'<circle cx="266" cy="402" r="24" fill="none" stroke="{CORAL}" stroke-width="3" opacity="0">{steps("r",[(0,24),(t,24),(t+.7,64+8*j),(T,64+8*j)])}{steps("opacity",[(0,0),(t,0),(t+.05,.9),(t+.7,0),(T,0)])}</circle>')
    rnd=random.Random(3)
    for j in range(26):
        g=rnd.uniform(-2.9,-.25); v=rnd.uniform(60,150); x1=130+v*math.cos(g); y1=385+v*.75*math.sin(g); y2=y1+rnd.uniform(60,120)
        a(f'<g opacity="0">{steps("opacity",[(0,0),(tb+.1,0),(tb+.12,1),(tb+1.2,1),(tb+1.7,0),(T,0)])}<animateTransform attributeName="transform" type="translate" dur="{T:g}s" repeatCount="indefinite" keyTimes="{kt([0,tb+.1,tb+.5,tb+1.7,T])}" values="130 385;130 385;{x1:.0f} {y1:.0f};{x1*1.03:.0f} {y2:.0f};{x1*1.03:.0f} {y2:.0f}"/><rect width="8" height="5" rx="1" transform="rotate({rnd.randrange(180)})" fill="{[CORAL,TEAL,"#46B866","#8A5CF0"][j%4]}"/></g>')
    fs=60 if total<1000 else 50 if total<10000 else 40
    a(f'<g transform="translate(130 392)"><g transform="scale(0)"><animateTransform attributeName="transform" type="scale" dur="{T:g}s" repeatCount="indefinite" keyTimes="{kt([0,tb+.05,tb+.3,tb+.42,tb+.52,T])}" values="0;0;1.18;.95;1;1"/><text text-anchor="middle" {FONT} font-size="{fs}" font-weight="900" fill="{INK}">{total:,}</text><text y="25" text-anchor="middle" {FONT} font-size="18" font-weight="700" fill="{INK}">contribution{"s" if total!=1 else ""}</text></g></g>')
    a('</g></svg>'); return "".join(o),ev
def n2(v): return f"{v:.1f}".rstrip("0").rstrip(".") if abs(v)>.04 else "0"
def reduce(p,tol):
    """keep only the frames a straight line cannot replace"""
    keep={0,len(p)-1}; st=[(0,len(p)-1)]
    while st:
        a,b=st.pop()
        if b-a<2: continue
        ta,tb=p[a][0],p[b][0]; m,k=0,None
        for i in range(a+1,b):
            u=(p[i][0]-ta)/(tb-ta); e=max(abs(p[i][j]-p[a][j]-(p[b][j]-p[a][j])*u) for j in range(1,len(p[i])))
            if e>m: m,k=e,i
        if m>tol: keep.add(k); st+=[(a,k),(k,b)]
    return [p[i] for i in sorted(keep)]
def kt(ts): return ";".join(f"{min(1,t/T):.4f}".rstrip("0").rstrip(".") or "0" for t in ts)
def move(tr,typ,tol):
    q=reduce([(t,x,y) if typ=="translate" else (t,a) for t,x,y,a in tr],tol)
    if len(q)<=2 and q[0][1:]==q[-1][1:]: return ""
    if q[0][0]>0: q=[(0,)+q[0][1:]]+q
    if q[-1][0]<T: q=q+[(T,)+q[-1][1:]]
    return f'<animateTransform attributeName="transform" type="{typ}" dur="{T:g}s" repeatCount="indefinite" keyTimes="{kt([z[0] for z in q])}" values="{";".join(" ".join(n2(v) for v in z[1:]) for z in q)}"/>'
def steps(attr,pairs,mode="linear"):
    return f'<animate attributeName="{attr}" dur="{T:g}s" repeatCount="indefinite" calcMode="{mode}" keyTimes="{kt([p[0] for p in pairs])}" values="{";".join(str(p[1]) for p in pairs)}"/>'
def draw(name,days):
    act,static,dyn,ev=simulate(days); total=sum(d["n"] for d in days); o=[]; a=o.append
    label=f"{name}: {total} contributions in the last year, as a marble machine"
    a(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>')
    a(f'<defs><pattern id="peg" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="11" cy="11" r="1.7" fill="#EBC777"/></pattern></defs>')
    a(f'<rect width="{W}" height="{H}" rx="18" fill="#FFE3A0"/><rect width="{W}" height="{H}" rx="18" fill="url(#peg)"/>')
    a(f'<rect x="{GX-12}" y="{GY-10}" width="{53*P+21}" height="{7*P+17:.1f}" rx="9" fill="#FFF6DC"/>')
    a(f'<text x="{GX-12}" y="30" {FONT} font-size="19" font-weight="800" fill="{INK}">{escape(name)}</text>')
    rel={(o_["d"]["w"],o_["d"]["d"]):o_["t0"] for o_ in dyn if o_["kind"]=="marble"}
    grid={l:[] for l in range(5)}
    for d in days:
        x,y=GX+d["w"]*P,GY+d["d"]*P; k=(d["w"],d["d"])
        if k in rel and d["n"]:
            t=rel[k]; a(f'<rect x="{n2(x)}" y="{n2(y)}" width="{C}" height="{C}" rx="2.5" fill="{GREEN[d["l"]]}">'+steps("opacity",[(0,1),(t,1),(t+.12,.18),(T-.3,.18),(T,1)])+'</rect>')
        else: grid[d["l"]].append(f"M{n2(x)} {n2(y)}h{C}v{C}h-{C}z")
    for l,g in grid.items():
        if g: a(f'<path d="{"".join(g)}" fill="{GREEN[l]}" stroke="{GREEN[l]}" stroke-width="1" stroke-linejoin="round"/>')
    a(f'<g stroke="{INK}" stroke-width="8" stroke-linecap="round" fill="none"><path d="{"".join(f"M{p[0]} {p[1]}L{q[0]} {q[1]}" for p,q,_ in static)}"/><path d="M266 292V352" stroke-width="2.5"/></g>')
    a(f'<g fill="#FFE3A0">'+"".join(f'<circle cx="{x}" cy="{y}" r="1.8"/>' for x,y in((118,214),(796,150),(48,262),(372,300),(716,330),(796,364),(300,432),(48,176),(402,330)))+'</g>')
    tb=ev.get("bell",T-2.5)
    a('<g>'+steps("opacity",[(0,0),(.25,1),(T-.35,1),(T,0)]))
    for z in dyn:
        k=z["kind"]; tr=z["tr"]; _,x,y,an=tr[0]
        if k=="wheel":
            a(f'<g transform="translate({x:g} {y:g})"><g>{move(tr,"rotate",2)}<g stroke="{TEAL}" stroke-width="5.5" stroke-linecap="round">'+"".join(f'<path d="M{-20*math.cos(j*math.pi/3+.3):.1f} {-20*math.sin(j*math.pi/3+.3):.1f}L{20*math.cos(j*math.pi/3+.3):.1f} {20*math.sin(j*math.pi/3+.3):.1f}"/>' for j in range(3))+f'</g><circle r="5" fill="{INK}"/></g></g>')
        elif k=="domino":
            a(f'<g transform="translate({n2(x)} {n2(y)})">{move(tr,"translate",.4)}<g>{move(tr,"rotate",.9)}<rect x="-4" y="-21.5" width="8" height="43" rx="2.2" fill="{CORAL if z["i"]%2 else "#D8452A"}"/></g></g>')
        elif k=="big":
            a(f'<g transform="translate({n2(x)} {n2(y)})">{move(tr,"translate",.4)}<circle r="14" fill="{TEAL}"/><g>{move(tr,"rotate",5)}<path d="M-13 -5A14 14 0 0 1 13 -5A30 30 0 0 1 -13 -5z" fill="#7FD6D0"/></g></g>')
        elif k=="bell":
            a(f'<g transform="translate({x:g} {y:g})"><g>{move(tr,"rotate",.5)}<path d="M0 0V26" stroke="{INK}" stroke-width="2.5"/><circle cy="67" r="6" fill="{INK}"/><path d="M-8 27a8 8 0 0 1 16 0c0 16 5 24 16 36a3 3 0 0 1-2 5H-22a3 3 0 0 1-2-5c11-12 16-20 16-36z" fill="{SUN}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/></g></g>')
        else:
            t=z["t0"]; r=z["r"]
            a(f'<g transform="translate({n2(x)} {n2(y)})" opacity="0">{steps("opacity",[(0,0),(t,1),(T,1)],"discrete")}{move(tr,"translate",.4)}<circle r="{r:g}" fill="{GREEN[max(2,z["l"])] if z["l"]!=1 else "#6CC57A"}"/><circle cx="{-r*.3:.1f}" cy="{-r*.35:.1f}" r="{r*.28:.1f}" fill="#fff" opacity=".75"/></g>')
    # finale
    for j in range(3):
        t=tb+.16*j; a(f'<circle cx="266" cy="402" r="24" fill="none" stroke="{CORAL}" stroke-width="3" opacity="0">{steps("r",[(0,24),(t,24),(t+.7,64+8*j),(T,64+8*j)])}{steps("opacity",[(0,0),(t,0),(t+.05,.9),(t+.7,0),(T,0)])}</circle>')
    rnd=random.Random(3)
    for j in range(26):
        g=rnd.uniform(-2.9,-.25); v=rnd.uniform(60,150); x1=130+v*math.cos(g); y1=385+v*.75*math.sin(g); y2=y1+rnd.uniform(60,120)
        a(f'<g opacity="0">{steps("opacity",[(0,0),(tb+.1,0),(tb+.12,1),(tb+1.2,1),(tb+1.7,0),(T,0)])}<animateTransform attributeName="transform" type="translate" dur="{T:g}s" repeatCount="indefinite" keyTimes="{kt([0,tb+.1,tb+.5,tb+1.7,T])}" values="130 385;130 385;{x1:.0f} {y1:.0f};{x1*1.03:.0f} {y2:.0f};{x1*1.03:.0f} {y2:.0f}"/><rect width="8" height="5" rx="1" transform="rotate({rnd.randrange(180)})" fill="{[CORAL,TEAL,"#46B866","#8A5CF0"][j%4]}"/></g>')
    fs=60 if total<1000 else 50 if total<10000 else 40
    a(f'<g transform="translate(130 392)"><g transform="scale(0)"><animateTransform attributeName="transform" type="scale" dur="{T:g}s" repeatCount="indefinite" keyTimes="{kt([0,tb+.05,tb+.3,tb+.42,tb+.52,T])}" values="0;0;1.18;.95;1;1"/><text text-anchor="middle" {FONT} font-size="{fs}" font-weight="900" fill="{INK}">{total:,}</text><text y="25" text-anchor="middle" {FONT} font-size="18" font-weight="700" fill="{INK}">contribution{"s" if total!=1 else ""}</text></g></g>')
    a('</g></svg>'); return "".join(o),ev
def full_year(seed=4):
    r=random.Random(seed); out=[]; m=.5
    for i in range(370):
        if i%19==0: m=r.uniform(.15,.95)
        out.append(dict(w=i//7,d=i%7,n=int(r.expovariate(.28))+1 if r.random()<m*(.35 if i%7 in(0,6) else 1) else 0))
    return out
def maia():
    s=dt.date(2025,12,21); c={"12-18":27,"12-19":1,"12-20":2,"12-21":4,"12-22":1,"12-23":5}; o=[]
    for i in range(370):
        d=s+dt.timedelta(i); o.append(dict(w=i//7,d=i%7,n=c.get(d.strftime("%m-%d"),0) if d.year==2026 else 0))
    return o

QUERY="""query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
weeks{contributionDays{contributionCount weekday contributionLevel}}}}}}"""
LEVELS={"NONE":0,"FIRST_QUARTILE":1,"SECOND_QUARTILE":2,"THIRD_QUARTILE":3,"FOURTH_QUARTILE":4}
def parse(reply,user):
    """turn GitHub's answer into a list of days: w=week, d=weekday, n=contributions, l=color level"""
    if not (reply.get("data") or {}).get("user"): sys.exit(f"GitHub user not found: {user}")
    weeks=reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][-53:]
    return [dict(w=w,d=x["weekday"],n=x["contributionCount"],l=LEVELS[x["contributionLevel"]]) for w,week in enumerate(weeks) for x in week["contributionDays"]]
def fetch(user,token):
    q=urllib.request.Request("https://api.github.com/graphql",json.dumps({"query":QUERY,"variables":{"login":user}}).encode(),{"Authorization":"Bearer "+token,"User-Agent":"marble-machine"})
    try:
        with urllib.request.urlopen(q,timeout=30) as r: return parse(json.load(r),user)
    except urllib.error.URLError as e: sys.exit(f"Could not read contributions from GitHub: {e}")
def demo(seed=4):
    """one invented year, for trying the machine without a token"""
    r=random.Random(seed); out=[]; m=.5
    for i in range(370):
        if i%19==0: m=r.uniform(.15,.95)
        n=int(r.expovariate(.28))+1 if r.random()<m*(.35 if i%7 in(0,6) else 1) else 0
        out.append(dict(w=i//7,d=i%7,n=n,l=0 if n<1 else 1 if n<2 else 2 if n<4 else 3 if n<8 else 4))
    return out
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("user",help="GitHub username"); p.add_argument("-o","--output",default="marbles.svg")
    p.add_argument("--demo",action="store_true",help="use invented data, no token needed"); a=p.parse_args()
    token=os.environ.get("GITHUB_TOKEN","")
    if not a.demo and not token: sys.exit("Set GITHUB_TOKEN, or use --demo")
    svg,ev=draw(a.user,demo() if a.demo else fetch(a.user,token))
    os.makedirs(os.path.dirname(a.output) or ".",exist_ok=True)
    with open(a.output,"w",encoding="utf-8") as f: f.write(svg)
    print(f"Saved {a.output} ({len(svg)//1024} KB)"+(f", the bell rings at {ev['bell']:.1f}s" if "bell" in ev else ""))
if __name__=="__main__": main()
