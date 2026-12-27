import json,re,os,io,math,datetime as dt,urllib.request as U,pathlib
from html import escape as e
from PIL import Image,ImageOps
R=pathlib.Path(__file__).resolve().parent.parent
C=json.loads((R/'config.json').read_text());A=R/'assets';USER=C['username']
G=['#141c17','#0e4429','#006d32','#26a641','#39d353','#7ee787']
MONO="ui-monospace,SFMono-Regular,Consolas,monospace";SANS="-apple-system,Segoe UI,Helvetica,Arial,sans-serif"

def fetch():
    tok=os.environ.get('GH_TOKEN')
    if not tok: return None
    q='''query($u:String!){user(login:$u){avatarUrl(size:200)
     contributionsCollection{totalCommitContributions totalPullRequestContributions totalIssueContributions
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
     repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){nodes{name stargazerCount primaryLanguage{name}}}}}'''
    req=U.Request('https://api.github.com/graphql',json.dumps({'query':q,'variables':{'u':USER}}).encode(),{'Authorization':'bearer '+tok})
    r=json.load(U.urlopen(req,timeout=30))
    if r.get('errors'): raise SystemExit(r['errors'])
    u=r['data']['user'];c=u['contributionsCollection']
    skip={x.lower() for x in C['exclude']}|{USER.lower()}
    repos=[n for n in u['repositories']['nodes'] if not any(s in n['name'].lower() for s in skip)]
    return dict(avatar=u['avatarUrl'],commits=c['totalCommitContributions'],prs=c['totalPullRequestContributions'],
      issues=c['totalIssueContributions'],total=c['contributionCalendar']['totalContributions'],
      days=[[d['date'],d['contributionCount']] for w in c['contributionCalendar']['weeks'] for d in w['contributionDays']],
      repos={n['name']:[n['stargazerCount'],(n['primaryLanguage'] or {}).get('name')] for n in repos})

DUR=10  # length of the current card's own loop, in seconds
EXIT=1.3  # the exit starts this long before the loop ends

def kt(on,d=.35,off=None):
    off=DUR-EXIT if off is None else off
    f=lambda v:f'{min(v,DUR)/DUR:.4f}'
    return f'keyTimes="0;{f(on)};{f(on+d)};{f(off)};{f(off+d)};1" dur="{DUR}s" repeatCount="indefinite"'

def show(on,d=.35,off=None):
    return f'<animate attributeName="opacity" values="0;0;1;1;0;0" {kt(on,d,off)}/>'

def idle(attr,values,dur,delay=0,extra=''):
    """movement that keeps running while the card is on screen"""
    return f'<animate attributeName="{attr}" values="{values}" dur="{dur}s" begin="{delay:.2f}s" repeatCount="indefinite" {extra}/>'

def lift(dy,dur,delay=0):
    return (f'<animateTransform attributeName="transform" type="translate" values="0 0;0 {-dy};0 0;0 0" '
            f'keyTimes="0;.15;.3;1" dur="{dur}s" begin="{delay:.2f}s" repeatCount="indefinite"/>')

def T(x,y,s,size=13,fill='#e6edf3',font=MONO,extra=''):
    """text rises in one character at a time and leaves in reverse order"""
    s=str(s);n=len(s);cw=size*.6
    if 'anchor="middle"' in extra: x-=n*cw/2
    if 'anchor="end"' in extra: x-=n*cw
    extra=re.sub(r'text-anchor="\w+"','',extra)
    out=''
    for i,ch in enumerate(s):
        if ch==' ': continue
        on=.05+y*.0012+i*min(.025,.6/n);off=DUR-EXIT+(n-1-i)*min(.01,.35/n)
        out+=(f'<text x="{x+i*cw:.1f}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" opacity="0" {extra}>{e(ch)}'
              f'{show(on,.25,off)}<animate attributeName="y" values="{y+9};{y+9};{y};{y};{y+9};{y+9}" {kt(on,.25,off)}/></text>')
    return out

def box(x,y,w,h,f,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{f}" {extra}/>'

def pop(x,y,w,f,on,off,inner='',extra=''):
    """arrives oversized, settles, later shrinks away; inner adds idle movement"""
    k=kt(on,.3,off);h=w/2;B=w*1.6
    def an(a,v): return f'<animate attributeName="{a}" values="{";".join(f"{q:.1f}" for q in v)}" {k}/>'
    out=f'<rect x="{x}" y="{y}" width="{w}" height="{w}" rx="2" fill="{f}" opacity="0" {extra}>'
    for a,p in (('x',x),('y',y)): out+=an(a,[p+h-B/2,p+h-B/2,p,p,p+h,p+h])
    for a in ('width','height'): out+=an(a,[B,B,w,w,0,0])
    return out+show(on,.3,off)+inner+'</rect>'

def group(rects,cx,cy,on,off,inner='',big=1.25):
    """squares that move together share one animation, which is much lighter to draw"""
    k=kt(on,.3,off)
    return (f'<g transform="translate({cx:.1f} {cy:.1f})"><g opacity="0">{show(on,.3,off)}'
            f'<animateTransform attributeName="transform" type="scale" values="{big};{big};1;1;.4;.4" {k}/>'
            f'<g transform="translate({-cx:.1f} {-cy:.1f})"><g>{rects}{inner}</g></g></g></g>')

def sq(x,y,w,f,extra=''):
    return f'<rect class="s" x="{x}" y="{y}" width="{w}" height="{w}" rx="2" fill="{f}" {extra}/>'

def card(name,w,h,body,label,static=False):
    if not static:  # plain shapes fade with this card's own timer
        body=re.sub(r'<rect (?![^>]*class="s")([^>]*?)/>',lambda m:f'<rect {m[1]} opacity="0">{show(.15)}</rect>',body)
    (A/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{e(label)}">'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="#0d120f" stroke="#1f2d24"/>{body}</svg>')

def head(title,sub):
    b=''.join(pop(20+a*7,19+c*7,5,G[2+(a+c)%3],.05+(a+c)*.07,DUR-EXIT+a*.08,idle('fill-opacity','1;.25;1',1.8,(a+c)*.3)) for a in range(3) for c in range(2))
    return b+T(48,31,title,15,extra='font-weight="700"')+T(58+len(title)*9,31,sub,11,'#75847a')

def snake(x,y,count,step,w):
    """progress bar with a bright wave running along it"""
    out=''
    for i in range(0,count,3):
        ids=range(i,min(i+3,count))
        out+=group(''.join(sq(x+j*step,y,w,G[1+j*5//count]) for j in ids),x+(i+1)*step+w/2,y+w/2,.15+i*.8/count,DUR-EXIT+i*.5/count,
                   idle('fill-opacity','.35;1;.35;.35',2,i*2/count/1.6,'keyTimes="0;.15;.3;1"')+lift(4,2,i*2/count/1.6))
    return out

# classic 5x7 font: five column bytes per letter, A-Z then a-z
FONT=bytes.fromhex(
"7E1111117E7F494949363E414141227F4141221C7F494949417F090909013E4149497A7F0808087F00417F41002040413F017F081422417F404040407F020C027F7F0408107F3E4141413E7F090909063E4151215E7F09192946464949493101017F01013F4040403F1F2040201F3F4038403F631408146307087008076151494543"
"20545454787F48444438384444442038444448"+"7F3854545418087E090102"+"0C5252523E7F0804047800447D40002040443D007F1028440000417F40007C041804787C08040478"
"38444444387C14141408081414187C7C08040408485454542004"+"3F4440203C4040207C1C2040201C3C4030403C44281028440C5050503C4464544C44")
def cyc(on,off):
    return (f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{on:.3f};{on+.03:.3f};{off:.3f};{off+.03:.3f};1" '
            f'dur="{DUR}s" repeatCount="indefinite"/>')

def hero(src):
    global DUR
    DUR=14
    im=ImageOps.autocontrast(ImageOps.fit(Image.open(src).convert('L'),(30,30)),cutoff=2)
    b=''.join(sq(25+x*7,25+y*7,6,G[0]) for y in range(30) for x in range(30))
    rings={}
    for y in range(30):
        for x in range(30):
            ring=int(math.hypot(x-14.5,y-14.5)/20.5*12)
            v=min(5,im.getpixel((x,y))*6//256)
            rings.setdefault(ring,'')
            rings[ring]+=sq(25+x*7,25+y*7,6,G[v])
    for ring,rects in rings.items():
        r=ring/12
        b+=f'<g opacity="0">{rects}{cyc(.01+r*.14,.88+(1-r)*.06)}{idle("fill-opacity","1;.6;1",3,r*2)}</g>'
    b+=T(265,55,f'~/{USER} $ whoami',13,'#75847a')
    name=C['name'];p=min(4.4,540/(len(name)*6));white=''
    for i,ch in enumerate(name):
        o=ord(ch);k=o-65 if 65<=o<=90 else o-71 if 97<=o<=122 else None
        for col in range(5):
            x=265+(i*6+col)*p;t=(i*6+col)/(len(name)*6);column=''
            for row in range(7):
                y=75+row*p;on=.03+t*.15;off=.88+t*.05
                if k is not None and FONT[k*5+col]>>row&1:
                    px=f'<rect class="s" x="{x:.1f}" y="{y:.1f}" width="{p-.8:.1f}" height="{p-.8:.1f}"'
                    column+=f'{px} fill="{G[4]}"/>'
                    white+=f'{px} fill="#f0fff0"/>'
                if (col*5+row*3+i*7)%8==0:
                    b+=(f'<rect class="s" x="{x:.1f}" y="{y:.1f}" width="{p-.8:.1f}" height="{p-.8:.1f}" fill="{G[1+(row+i)%3]}" opacity="0">'
                        f'<animate attributeName="opacity" calcMode="discrete" values="0;1;0;1;0" keyTimes="0;{max(.001,on-.025):.3f};{on-.012:.3f};{on-.006:.3f};{on+.01:.3f}" dur="{DUR}s" repeatCount="indefinite"/></rect>')
            if column:
                b+=f'<g opacity="0">{column}{cyc(.03+t*.15,.88+t*.05)}</g>'
    # a glint crosses the finished name twice before it leaves
    b+=(f'<clipPath id="glint"><polygon points="0,70 34,70 18,112 -16,112"><animateTransform attributeName="transform" type="translate" '
        f'values="220 0;220 0;840 0;220 0;840 0;840 0" keyTimes="0;.35;.47;.4701;.59;1" dur="{DUR}s" repeatCount="indefinite"/></polygon></clipPath>'
        f'<g clip-path="url(#glint)">{white}</g>')
    b+=T(265,150,C['role'],18,extra='font-weight="700"')+T(265,178,C['location'],13,'#75847a')+T(265,203,'@'+USER,13,G[4])
    b+=T(652,230,'Less',10,'#75847a')+''.join(pop(684+i*13,221,10,c,.6+i*.1,DUR-EXIT,idle('fill-opacity','1;.3;1',2,i*.25)) for i,c in enumerate(G[:5]))+T(752,230,'More',10,'#75847a')
    card('hero',830,260,b,f"{name}, {C['role']}, {C['location']}",static=True)

def streaks(days):
    best=run=0;end=None;bs=be='';start=''
    today=dt.date.today().isoformat()
    past=[x for x in days if x[0]<=today]
    for date,n in past:
        if n:
            if not run: start=date
            run+=1
            if run>best: best,bs,be=run,start,date
        else: run=0
    cur=0;xs=past[:-1] if past and not past[-1][1] else past
    for _,n in reversed(xs):
        if not n: break
        cur+=1
    return cur,best,(f'{bs} to {be}' if best else 'none yet')

def about(D,best):
    global DUR
    DUR=11
    b=head('About','git log --graph')+T(24,58,'$ git log --graph --oneline --decorate',13,'#75847a')
    b+=box(324,47,8,13,G[4],'class="s" opacity="0"').replace('/>','>'+show(1)+idle('fill-opacity','1;1;0;0',1,0,'calcMode="discrete"')+'</rect>')
    b+=box(29,80,2,64,G[2])
    b+=f'<circle cx="30" cy="80" r="3" fill="{G[5]}" opacity="0">{show(1)}{idle("cy","80;146",1.6)}</circle>'
    for i,t in enumerate((f"(HEAD -> main) Building with {C['stack']}",f"{D['total']} contributions in the last 12 months",f"Longest streak: {best} days")):
        b+=pop(24,76+i*32,12,G[4],.3+i*.2,DUR-EXIT+i*.1,idle('fill-opacity','1;.3;1',1.6,i*.5))+T(50,87+i*32,t)
    card('about',830,165,b,'About')

def stats(D):
    global DUR
    DUR=9
    b=head('Stats','last 12 months')
    vals=[('Commits',D['commits']),('PRs',D['prs']),('Issues',D['issues']),('Stars',sum(v[0] for v in D['repos'].values())),('Repos',len(D['repos']))]
    top=math.log1p(max(v for _,v in vals) or 1)
    for i,(k,v) in enumerate(vals):
        x=22+i*78;n=max(1,round(math.log1p(v)/top*11)) if v else 0
        for j in range(n):
            land=.65+j*.05;off=DUR-EXIT+j*.02;y=195-j*11;hi=y-110-j*13
            ts=[0,.1+i*.04,land,land+.12,land+.22,off,off+.4,DUR]
            k_=(f'keyTimes="{";".join(f"{t/DUR:.4f}" for t in ts)}" calcMode="spline" '
                f'keySplines="0 0 1 1;.55 0 1 .45;0 0 .3 1;.5 0 1 1;0 0 1 1;.6 0 1 .6;0 0 1 1" dur="{DUR}s" repeatCount="indefinite"')
            for c in range(3):
                b+=(f'<rect class="s" x="{x+c*11}" y="{y}" width="9" height="9" rx="2" fill="{G[2+min(3,j//3)]}" opacity="0">'
                    f'<animate attributeName="y" values="{hi};{hi};{y};{y-6};{y};{y};{hi};{hi}" {k_}/>'
                    f'<animate attributeName="opacity" values="0;.2;1;1;1;1;0;0" {k_}/>'
                    f'{idle("fill-opacity",".4;1;.4",1.6,(11-j)*.09+i*.12)}{lift(3,2.4,1.5+j*.04+i*.2)}</rect>')
        b+=T(x+16,194-n*11,v,13,extra='text-anchor="middle" font-weight="700"')+T(x+16,226,k,11,'#75847a',extra='text-anchor="middle"')
    b+=''.join(box(20+i*7,207,5,3,G[1]) for i in range(53))+T(205,248,'log scale',10,'#75847a',extra='text-anchor="middle"')
    card('stats',410,265,b,', '.join(f'{k} {v}' for k,v in vals))

def langs(D):
    global DUR
    DUR=12
    cnt={}
    for _,l in D['repos'].values():
        if l: cnt[l]=cnt.get(l,0)+1
    top=sorted(cnt.items(),key=lambda x:-x[1])[:5];tot=sum(v for _,v in top) or 1
    share=[v*100/tot for _,v in top];n=[int(x) for x in share]
    for i in sorted(range(len(n)),key=lambda i:n[i]-share[i])[:100-sum(n) if n else 0]: n[i]+=1
    col=['#aff5b4','#3fdc5a','#229a3c','#12662b','#0b3d1d']
    b=head('Languages','by repository')
    cells=[col[i] for i,c in enumerate(n) for _ in range(c)] or [G[0]]*100
    for r in range(10):  # colours stay fixed; a ripple lifts the rows
        rects=''.join(sq(20+c*19,52+r*19,16,f) for c,f in enumerate(cells[r*10:r*10+10]))
        b+=group(rects,113,60+r*19,.1+r*.09,DUR-EXIT+r*.05,lift(4,3,1.5+r*.12),1.15)
    for i,((l,_),c) in enumerate(zip(top,n)):
        y=75+i*28
        b+=pop(232,y-10,11,col[i],.3+i*.15,DUR-EXIT+i*.05,lift(3,3,2+i*.15))+T(250,y,l,12)+T(390,y,f'{c}%',12,extra='text-anchor="end" font-weight="700"')
    b+=T(20,252,'1 square = 1%',10,'#75847a')
    card('languages',410,265,b,'Languages: '+', '.join(f'{l} {c}%' for (l,_),c in zip(top,n)))

def contrib(D,cur,best,span):
    global DUR
    DUR=13
    b=head('Contributions','last 12 months')
    mx=max([n for _,n in D['days']]+[1])
    lo,hi=(span.split(' to ') if ' to ' in span else ('9','0'))
    if D['days']:
        first=dt.date.fromisoformat(D['days'][0][0]);first-=dt.timedelta((first.weekday()+1)%7)
        month=None;last=-9;weeks={}
        for date,n in D['days']:
            day=dt.date.fromisoformat(date);w,wd=divmod((day-first).days,7);x=round(52+w*10.4,1)
            if wd==0 and day.month!=month:
                month=day.month
                if w-last>2: b+=T(x,54,day.strftime('%b'),9,'#75847a');last=w
            ring='stroke="#e6edf3" stroke-width="1"' if lo<=date<=hi else ''
            beat=idle('fill-opacity','1;.25;1',1.5,w*.04) if n else idle('fill-opacity','1;1;.35;1;1',3.5,w*.03,'keyTimes="0;.4;.5;.6;1"')
            weeks.setdefault(w,'')
            fill=G[math.ceil(n/mx*5)] if n else '#1d2a21'
            weeks[w]+=sq(x,round(62+wd*10.4,1),8.5,fill,ring)
        for w,rects in weeks.items():
            b+=group(rects,56+w*10.4,98,.1+w*.016,DUR-EXIT+w*.007,idle('fill-opacity','1;.4;1',2,w*.05))
        for name,row in (('Mon',1),('Wed',3),('Fri',5)): b+=T(20,70+row*10.4,name,9,'#75847a')
    b+=''.join(box(610,42+i*8,3,3,G[1]) for i in range(16))
    for i,(k,v,sub,f) in enumerate((('Total contributions',D['total'],'last 12 months','#e6edf3'),('Current streak',f'{cur} days','' if cur else 'no active streak','#e6edf3'),('Longest streak',f'{best} days',span,G[4]))):
        y=40+i*46;b+=T(626,y,k,11,'#75847a')+T(626,y+19,v,18,f,extra='font-weight="700"')+T(626,y+32,sub,9,'#75847a')
    b+=box(52,149,9,9,G[3],'stroke="#e6edf3"')+T(67,157,'longest streak',9,'#75847a')
    b+=T(486,157,'Less',9,'#75847a')+''.join(pop(512+i*12,149,9,c,.6+i*.08,DUR-EXIT,idle('fill-opacity','1;.3;1',2,i*.2)) for i,c in enumerate(G))+T(586,157,'More',9,'#75847a')
    b+=T(52,178,f"{D['total']} contributions in the last year",11)
    card('contributions',830,190,b,f"{D['total']} contributions, longest streak {best} days")

def zoom(body,cx,cy):
    """whole block arrives large, settles, and leaves by shrinking"""
    return (f'<g transform="translate({cx} {cy})"><g opacity="0"><g transform="translate({-cx} {-cy})">{body}</g>{show(.05,.4)}'
            f'<animateTransform attributeName="transform" type="scale" values="1.12;1.12;1;1;.82;.82" {kt(.05,.4)}/></g></g>')

def cards(D):
    global DUR
    DUR=8
    card('projects',830,52,head('Projects','click a card to open it')+snake(450,22,24,15,11),'Projects')
    for i,p in enumerate(C['projects']):
        DUR=10+i
        stars=D['repos'].get(p['repo'],[0])[0]
        b=''.join(pop(20+a*8,20+c*8,6,G[4],.3+(a+c)*.1,DUR-EXIT,idle('fill-opacity','1;.2;1',1.4,(a*2+c)*.25)) for a in (0,1) for c in (0,1))
        b+=T(44,33,p['repo'],14,extra='font-weight="700"')+T(20,62,p['text'],11,'#75847a')
        b+=T(20,82,f"github.com/{USER}/{p['repo']}",10,'#75847a')
        b+=f'<circle cx="25" cy="103" r="5" fill="{G[4]}">{idle("r","5;6.5;5",1.6)}</circle>'+T(36,107,p['lang'],11)+T(390,107,f'★ {stars}',11,'#75847a',extra='text-anchor="end"')
        card(f'project{i+1}',410,125,zoom(b,205,62),p['repo'])
    for i,(k,label) in enumerate((('github','All repos'),('portfolio','My portfolio'),('linkedin','LinkedIn'))):
        DUR=9+i
        b=pop(20,17,10,G[4],.3,DUR-EXIT,idle('fill-opacity','1;.2;1',1.2))+T(130,28,label,15,extra='text-anchor="middle" font-weight="700"')
        card(k,260,44,zoom(b,130,22),label)
    DUR=10
    b=T(24,32,'$ git push origin main')+snake(24,48,46,17,12)
    b+=T(24,90,'Everything up-to-date',12,'#75847a')+T(806,90,f'github.com/{USER}',12,G[4],extra='text-anchor="end"')
    card('footer',830,110,b,'Everything up-to-date')

def readme():
    u=f'https://github.com/{USER}'
    img=lambda n,w,alt:f'<img src="assets/{n}.svg" width="{w}" alt="{e(alt)}">'
    pr=''.join(f'<a href="{u}/{p["repo"]}">{img(f"project{i+1}","49%",p["repo"])}</a>'+('\n' if i%2==0 else '<br>\n') for i,p in enumerate(C['projects']))
    links=''.join(f'<a href="{h}">{img(n,"260",n)}</a><br>\n' for n,h in (('github',u+'?tab=repositories'),('portfolio',C['portfolio']),('linkedin',C['linkedin'])))
    (R/'README.md').write_text(f'''<p align="center">
{img("hero","100%",C["name"])}<br>
{img("about","100%","About")}<br>
{img("stats","49%","Stats")}
{img("languages","49%","Languages")}<br>
{img("contributions","100%","Contributions")}
</p>

<p align="center">
{img("projects","100%","Projects")}<br>
{pr}</p>

<p align="center">
{links}{img("footer","100%","git push origin main")}
</p>
''')

live=fetch()
cache=R/'data.json'
if live: cache.write_text(json.dumps(live))
D=live or json.loads(cache.read_text())
src=C['avatar'] or D.get('avatar')
if src and src.startswith('http'): src=io.BytesIO(U.urlopen(src,timeout=30).read())
elif src: src=R/src
else: src=A/'avatar-seed.png'
cur,best,span=streaks(D['days'])
if not D['days']: best,span=D.get('seed_streak',0),''
hero(src);about(D,best);stats(D);langs(D);contrib(D,cur,best,span);cards(D);readme()
# new file name whenever a card changes, so an old cached image can't be shown
import hashlib
V=A/'v';V.mkdir(exist_ok=True)
for old in V.glob('*.svg'): old.unlink()
page=(R/'README.md').read_text()
for f in A.glob('*.svg'):
    n=f'{f.stem}-{hashlib.md5(f.read_bytes()).hexdigest()[:8]}.svg'
    (V/n).write_bytes(f.read_bytes())
    page=page.replace(f'assets/{f.name}"',f'assets/v/{n}"')
(R/'README.md').write_text(page)