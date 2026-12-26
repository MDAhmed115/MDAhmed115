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

def T(x,y,s,size=13,fill='#e6edf3',font=MONO,extra=''):
    """text that rises in one character at a time and leaves in reverse order"""
    s=str(s);n=len(s);cw=size*.6
    if 'anchor="middle"' in extra: x-=n*cw/2
    if 'anchor="end"' in extra: x-=n*cw
    extra=re.sub(r'text-anchor="\w+"','',extra)
    out=''
    for i,ch in enumerate(s):
        if ch==' ': continue
        on=.02+y*.0004+i*min(.005,.13/n);off=.86+(n-1-i)*min(.002,.05/n)
        k=f'keyTimes="0;{on:.4f};{on+.025:.4f};{off:.4f};{off+.025:.4f};1" dur="16s" repeatCount="indefinite"'
        out+=(f'<text x="{x+i*cw:.1f}" y="{y}" font-family="{MONO}" font-size="{size}" fill="{fill}" opacity="0" {extra}>{e(ch)}'
              f'<animate attributeName="opacity" values="0;0;1;1;0;0" {k}/>'
              f'<animate attributeName="y" values="{y+9};{y+9};{y};{y};{y+9};{y+9}" {k}/></text>')
    return out
def box(x,y,w,h,f,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{f}" {extra}/>'
def save(name,w,h,body,label,wipe=False):
    if wipe:  # whole card content sweeps in, holds, sweeps out, repeats
        body=(f'<clipPath id="w"><rect x="0" y="0" width="{w}" height="{h}"><animate attributeName="width" values="0;{w};{w};0;0" keyTimes="0;.2;.82;.96;1" dur="16s" repeatCount="indefinite"/></rect></clipPath>'
              f'<g clip-path="url(#w)">{body}</g>')
    css='''@keyframes glow{0%,100%{opacity:.45}50%{opacity:1}}
@keyframes rise{0%{opacity:0;transform:translateY(8px)}12%,90%{opacity:1;transform:none}100%{opacity:0}}
@keyframes type{0%{width:0}35%,100%{width:420px}}
.g{animation:glow 3s ease-in-out infinite}.r{animation:rise 14s ease-out infinite both}.t{animation:type 7s steps(40) infinite}
@media (prefers-reduced-motion:reduce){.g,.r,.t{animation:none}.s{display:none}}'''
    k='keyTimes="0;.04;.1;.86;.93;1" dur="16s" repeatCount="indefinite"'
    body=re.sub(r'<rect (?![^>]*class="s")([^>]*?)/>',lambda m:f'<rect {m[1]}><animate attributeName="opacity" values="0;0;1;1;0;0" {k}/></rect>',body)
    (A/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{e(label)}"><style>{css}</style><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="#0d120f" stroke="#1f2d24"/>{body}</svg>')
def d(s): return f'style="animation-delay:{s:.2f}s"'

# classic 5x7 font: five column bytes per letter, A-Z then a-z
FONT=bytes.fromhex(
"7E1111117E7F494949363E414141227F4141221C7F494949417F090909013E4149497A7F0808087F00417F41002040413F017F081422417F404040407F020C027F7F0408107F3E4141413E7F090909063E4151215E7F09192946464949493101017F01013F4040403F1F2040201F3F4038403F631408146307087008076151494543"
"20545454787F48444438384444442038444448"+"7F3854545418087E090102"+"0C5252523E7F0804047800447D40002040443D007F1028440000417F40007C041804787C08040478"
"38444444387C14141408081414187C7C08040408485454542004"+"3F4440203C4040207C1C2040201C3C4030403C44281028440C5050503C4464544C44")
CYCLE=16

def cyc(on,off,dim=0):
    return (f'<animate attributeName="opacity" values="{dim};{dim};1;1;{dim};{dim}" '
            f'keyTimes="0;{on:.3f};{on+.03:.3f};{off:.3f};{off+.03:.3f};1" dur="{CYCLE}s" repeatCount="indefinite"/>')

def hero(src):
    im=ImageOps.autocontrast(ImageOps.fit(Image.open(src).convert('L'),(30,30)),cutoff=2)
    b=''
    for y in range(30):
        for x in range(30):
            r=math.hypot(x-14.5,y-14.5)/20.5
            px=box(25+x*7,25+y*7,6,6,G[min(5,im.getpixel((x,y))*6//256)])
            b+=box(25+x*7,25+y*7,6,6,G[0])+px[:-2]+'>'+cyc(.08+r*.25,.86+(1-r)*.04)+'</rect>'
    b+=T(265,55,f'~/{USER} $ whoami',13,'#75847a')
    name=C['name'];p=min(4.4,540/(len(name)*6))
    for i,ch in enumerate(name):
        o=ord(ch)
        k=o-65 if 65<=o<=90 else o-71 if 97<=o<=122 else None
        for col in range(5):
            x=265+(i*6+col)*p;t=(i*6+col)/(len(name)*6)
            for row in range(7):
                y=75+row*p;on=.1+t*.3;off=.86+t*.04
                if k is not None and FONT[k*5+col]>>row&1:
                    b+=f'<rect x="{x:.1f}" y="{y:.1f}" width="{p-.8:.1f}" height="{p-.8:.1f}" fill="{G[4]}">{cyc(on,off)}</rect>'
                if (col*5+row*3+i*7)%4==0:  # scramble pixels just ahead of the decode front
                    b+=(f'<rect class="s" x="{x:.1f}" y="{y:.1f}" width="{p-.8:.1f}" height="{p-.8:.1f}" fill="{G[1+(row+i)%3]}" opacity="0">'
                        f'<animate attributeName="opacity" calcMode="discrete" values="0;1;0;1;0" keyTimes="0;{max(.001,on-.05):.3f};{on-.025:.3f};{on-.012:.3f};{on+.01:.3f}" dur="{CYCLE}s" repeatCount="indefinite"/></rect>')
    b+=T(265,150,C['role'],18,font=SANS,extra='font-weight="700"')+T(265,178,C['location'],13,'#75847a')+T(265,203,'@'+USER,13,G[4])
    b+=T(652,230,'Less',10,'#75847a')+''.join(box(684+i*13,221,10,10,c) for i,c in enumerate(G[:5]))+T(752,230,'More',10,'#75847a')
    save('hero',830,260,b,f"{name}, {C['role']}, {C['location']}",wipe=False)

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
    b=T(24,30,'About',15,font=SANS,extra='font-weight="700"')
    b+=f'<clipPath id="c"><rect class="t" x="24" y="40" width="420" height="24"/></clipPath><g clip-path="url(#c)">{T(24,56,"$ git log --graph --oneline --decorate",13,"#75847a")}</g>'
    b+=box(29,80,2,64,G[2])
    for i,s in enumerate((f"(HEAD -> main) Building with {C['stack']}",f"{D['total']} contributions in the last 12 months",f"Longest streak: {best} days")):
        b+=f'<g class="r" {d(1+i*.5)}>'+box(24,76+i*32,12,12,G[4])+T(50,87+i*32,s)+'</g>'
    save('about',830,165,b,'About')

def stats(D):
    b=T(20,30,'Stats, last 12 months',15,font=SANS,extra='font-weight="700"')
    vals=[('Commits',D['commits']),('PRs',D['prs']),('Issues',D['issues']),('Stars',sum(v[0] for v in D['repos'].values())),('Repos',len(D['repos']))]
    top=math.log1p(max(v for _,v in vals) or 1)
    for i,(k,v) in enumerate(vals):
        x=28+i*76;n=max(1,round(math.log1p(v)/top*12)) if v else 0
        for j in range(n): b+=box(x,200-j*11,30,9,G[2+min(3,j//3)],f'class="r" {d(j*.09+i*.15)}')
        b+=T(x+15,195-n*11,v,13,extra='text-anchor="middle"')+T(x+15,228,k,11,'#75847a',extra='text-anchor="middle"')
    b+=T(400,250,'log scale',10,'#75847a',extra='text-anchor="end"')
    save('stats',410,265,b,', '.join(f'{k} {v}' for k,v in vals))

def langs(D):
    cnt={}
    for _,l in D['repos'].values():
        if l: cnt[l]=cnt.get(l,0)+1
    top=sorted(cnt.items(),key=lambda x:-x[1])[:5];tot=sum(v for _,v in top) or 1
    share=[v*100/tot for _,v in top];n=[int(s) for s in share]
    for i in sorted(range(len(n)),key=lambda i:n[i]-share[i])[:100-sum(n) if n else 0]: n[i]+=1
    b=T(20,30,'Languages, by repository',15,font=SANS,extra='font-weight="700"')
    cells=[5-i for i,c in enumerate(n) for _ in range(c)] or [0]*100
    for k,c in enumerate(cells): b+=box(20+(k%10)*20,48+(k//10)*20,17,17,G[c],f'class="g" {d((k%10+k//10)*.12)}')
    for i,((l,_),c) in enumerate(zip(top,n)):
        y=75+i*30;b+=box(238,y-10,11,11,G[5-i])+T(256,y,l,12)+T(390,y,f'{c}%',12,'#75847a',extra='text-anchor="end"')
    save('languages',410,265,b,'Languages: '+', '.join(f'{l} {c}%' for (l,_),c in zip(top,n)))

def contrib(D,cur,best,span):
    b=T(20,30,'Contributions',15,font=SANS,extra='font-weight="700"')
    mx=max([n for _,n in D['days']]+[1])
    if D['days']:
        first=dt.date.fromisoformat(D['days'][0][0]);first-=dt.timedelta((first.weekday()+1)%7)
        for date,n in D['days']:
            off=(dt.date.fromisoformat(date)-first).days;w,wd=divmod(off,7)
            b+=box(20+w*11,55+wd*11,9,9,G[math.ceil(n/mx*5)] if n else G[0],f'class="g" {d(w*.08)}' if n else '')
    else: b+=T(20,95,'Run the GitHub Action once to load the heatmap',12,'#75847a')
    for i,(k,v,s) in enumerate((('Total contributions',D['total'],'last 12 months'),('Current streak',f'{cur} days',''),('Longest streak',f'{best} days',span))):
        y=30+i*52;b+=T(626,y,k,11,'#75847a')+T(626,y+20,v,18,font=SANS,extra='font-weight="700"')+T(626,y+34,s,10,'#75847a')
    b+=T(20,160,'Less',10,'#75847a')+''.join(box(52+i*13,151,10,10,c) for i,c in enumerate(G))+T(134,160,'More',10,'#75847a')
    save('contributions',830,185,b,f"{D['total']} contributions, longest streak {best} days")

def cards(D):
    for i,p in enumerate(C['projects']):
        stars=D['repos'].get(p['repo'],[0])[0]
        b=''.join(box(20+a*8,20+c*8,6,6,G[4],f'class="g" {d((a+c)*.4)}') for a in (0,1) for c in (0,1))
        b+=T(44,33,p['repo'],14,extra='font-weight="700"')+T(20,62,p['text'],11,'#75847a',SANS)
        b+=T(20,82,f"github.com/{USER}/{p['repo']}",10,'#75847a')
        b+=f'<circle cx="25" cy="103" r="5" fill="{G[4]}"/>'+T(36,107,p['lang'],11)+T(390,107,f'★ {stars}',11,'#75847a',extra='text-anchor="end"')
        b+=''.join(pop(20+j*12.5,123,9,G[1+j*5//30],.12+i*.02+j*.005,.86+j*.002) for j in range(30))
        save(f'project{i+1}',410,145,zoom(b,205,72,.05+i*.02,.87),p['repo'])
    for k,label in (('github','GitHub'),('portfolio','My portfolio'),('linkedin','LinkedIn')):
        save(k,260,44,zoom(box(20,17,10,10,G[4],'class="g"')+T(130,28,label,15,font=SANS,extra='text-anchor="middle" font-weight="700"'),130,22,.14,.87),label)
    b=fade(T(24,32,'$ git push origin main'),.03,.88)+''.join(pop(24+i*17,48,12,G[1+i*5//46],.07+i*.0045,.86+i*.0014) for i in range(46))
    b+=fade(T(24,90,'Everything up-to-date',12,'#75847a')+T(806,90,f'github.com/{USER}',12,G[4],extra='text-anchor="end"'),.5,.86)
    save('footer',830,110,b,'Everything up-to-date')
    b=head('Projects','click a card to open it')+''.join(pop(450+i*15,22,11,G[1+i*5//24],.05+i*.008,.86+i*.0025) for i in range(24))
    save('projects',830,52,b,'Projects')

def readme():
    u=f'https://github.com/{USER}'
    img=lambda n,w,alt:f'<img src="assets/{n}.svg" width="{w}" alt="{e(alt)}">'
    pr=''.join(f'<a href="{u}/{p["repo"]}">{img(f"project{i+1}","49%",p["repo"])}</a>'+('\n' if i%2==0 else '<br>\n') for i,p in enumerate(C['projects']))
    links=''.join(f'<a href="{h}">{img(n,"260",n)}</a><br>\n' for n,h in (('github',u),('portfolio',C['portfolio']),('linkedin',C['linkedin'])))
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

def kt(on,off,d=.06):
    on=round(on,4);off=round(off,4)
    return (f'keyTimes="0;{on};{on+d*.55:.4f};{on+d:.4f};{off};{off+d:.4f};1" dur="16s" repeatCount="indefinite" '
            'calcMode="spline" keySplines="'+';'.join(['.4 0 .2 1']*6)+'"')

def pop(x,y,w,f,on,off,extra=''):
    """fades in oversized, settles to size; later shrinks and fades in place"""
    k=kt(on,off);h=w/2;B=w*1.6
    def an(a,v): return f'<animate attributeName="{a}" values="{";".join(f"{q:.1f}" for q in v)}" {k}/>'
    c=lambda p:(p+h-B/2, p, p+h)
    out=f'<rect x="{x}" y="{y}" width="{w}" height="{w}" rx="2" fill="{f}" opacity="0" {extra}>'
    for a,p in (('x',x),('y',y)):
        big,norm,mid=c(p);out+=an(a,[big,big,big,norm,norm,mid,mid])
    for a in ('width','height'): out+=an(a,[B,B,B,w,w,0,0])
    return out+f'<animate attributeName="opacity" values="0;0;.55;1;1;0;0" {k}/></rect>'

def drop(x,y,w,h,f,j,col):
    """falls under gravity with a gap between blocks, bounces, later gets pulled up"""
    start=.04+col*.008;land=start+.085+j*.009;off=.86+j*.003
    t=[0,start,land,land+.018,land+.032,off,off+.05,1]
    hi=y-110-j*13
    ease=['0 0 1 1','.55 0 1 .45','0 0 .3 1','.5 0 1 1','0 0 1 1','.6 0 1 .6','0 0 1 1']
    k=(f'keyTimes="{";".join(f"{v:.4f}" for v in t)}" keySplines="{";".join(ease)}" calcMode="spline" dur="16s" repeatCount="indefinite"')
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{f}" opacity="0">'
            f'<animate attributeName="y" values="{hi};{hi};{y};{y-5};{y};{y};{hi};{hi}" {k}/>'
            f'<animate attributeName="opacity" values="0;.2;1;1;1;1;0;0" {k}/></rect>')

def fade(body,on,off):
    return body  # text and shapes animate themselves

def zoom(body,cx,cy,on,off):
    """whole card: arrives large and settles, leaves by shrinking"""
    k=kt(on,off,.1)
    return (f'<g transform="translate({cx} {cy})"><g opacity="0"><g transform="translate({-cx} {-cy})">{body}</g>'
            f'<animate attributeName="opacity" values="0;0;.55;1;1;0;0" {k}/>'
            f'<animateTransform attributeName="transform" type="scale" values="1.12;1.12;1.05;1;1;.82;.82" {k}/></g></g>')

def head(title,sub):
    b=''.join(pop(20+a*7,19+c*7,5,G[2+(a+c)%3],.02+(a+c)*.012,.88+a*.008) for a in range(3) for c in range(2))
    return b+fade(T(48,31,title,15,extra='font-weight="700"'),.03,.91)+fade(T(58+len(title)*9,31,sub,11,'#75847a'),.07,.89)

def about(D,best):
    b=head('About','git log --graph')+fade(T(24,58,'$ git log --graph --oneline --decorate',13,'#75847a'),.08,.90)
    b+=fade(box(29,80,2,64,G[2]),.12,.86)
    for i,t in enumerate((f"(HEAD -> main) Building with {C['stack']}",f"{D['total']} contributions in the last 12 months",f"Longest streak: {best} days")):
        on=.14+i*.07;off=.84-i*.03
        b+=pop(24,76+i*32,12,G[4],.08+i*.04,.86+i*.01)+fade(T(50,87+i*32,t),on+.02,off)
    save('about',830,165,b,'About')

def stats(D):
    b=head('Stats','last 12 months')
    vals=[('Commits',D['commits']),('PRs',D['prs']),('Issues',D['issues']),('Stars',sum(v[0] for v in D['repos'].values())),('Repos',len(D['repos']))]
    top=math.log1p(max(v for _,v in vals) or 1)
    for i,(k,v) in enumerate(vals):
        x=22+i*78;n=max(1,round(math.log1p(v)/top*11)) if v else 0;t=.04+i*.07
        for j in range(n):
            for c in range(3): b+=drop(x+c*11,195-j*11,9,9,G[2+min(3,j//3)],j,i)
        b+=fade(T(x+16,194-n*11,v,13,extra='text-anchor="middle" font-weight="700"'),t+n*.022,.70+i*.04)
        b+=fade(T(x+16,226,k,11,'#75847a',extra='text-anchor="middle"'),t,.89)
    b+=''.join(box(20+i*7,207,5,3,G[1]) for i in range(53))+T(205,248,'log scale',10,'#75847a',extra='text-anchor="middle"')
    save('stats',410,265,b,', '.join(f'{k} {v}' for k,v in vals))

def langs(D):
    cnt={}
    for _,l in D['repos'].values():
        if l: cnt[l]=cnt.get(l,0)+1
    top=sorted(cnt.items(),key=lambda x:-x[1])[:5];tot=sum(v for _,v in top) or 1
    share=[v*100/tot for _,v in top];n=[int(x) for x in share]
    for i in sorted(range(len(n)),key=lambda i:n[i]-share[i])[:100-sum(n) if n else 0]: n[i]+=1
    col=['#aff5b4','#3fdc5a','#229a3c','#12662b','#0b3d1d']
    b=head('Languages','by repository')
    cells=[col[i] for i,c in enumerate(n) for _ in range(c)] or [G[0]]*100
    for k,f in enumerate(cells):
        r,c=divmod(k,10)
        b+=pop(20+c*19,52+r*19,16,f,.03+k*.0022,.86+(r+c)*.0035)
    for i,((l,_),c) in enumerate(zip(top,n)):
        y=75+i*28
        b+=fade(box(232,y-10,11,11,col[i])+T(250,y,l,12)+T(390,y,f'{c}%',12,extra='text-anchor="end" font-weight="700"'),.1+i*.07,.84-i*.04)
    b+=T(20,252,'1 square = 1%',10,'#75847a')
    save('languages',410,265,b,'Languages: '+', '.join(f'{l} {c}%' for (l,_),c in zip(top,n)))

def contrib(D,cur,best,span):
    b=head('Contributions','last 12 months')
    mx=max([n for _,n in D['days']]+[1])
    lo,hi=(span.split(' to ') if ' to ' in span else ('9','0'))
    if D['days']:
        first=dt.date.fromisoformat(D['days'][0][0]);first-=dt.timedelta((first.weekday()+1)%7)
        month=None;last=-9
        for date,n in D['days']:
            day=dt.date.fromisoformat(date);w,wd=divmod((day-first).days,7);x=52+w*10.4
            if wd==0 and day.month!=month:
                month=day.month
                if w-last>2: b+=fade(T(x,54,day.strftime('%b'),9,'#75847a'),.04+w*.004,.9);last=w
            on=.04+w*.004+wd*.003;off=.86+w*.0011
            ring='stroke="#e6edf3" stroke-width="1"' if lo<=date<=hi else ''
            b+=pop(round(x,1),62+wd*10.4,8.5,G[math.ceil(n/mx*5)] if n else G[0],on,off,ring)
        for name,row in (('Mon',1),('Wed',3),('Fri',5)): b+=fade(T(20,70+row*10.4,name,9,'#75847a'),.06,.9)
    b+=''.join(box(610,42+i*8,3,3,G[1]) for i in range(16))
    for i,(k,v,sub,f) in enumerate((('Total contributions',D['total'],'last 12 months','#e6edf3'),('Current streak',f'{cur} days','' if cur else 'no active streak','#e6edf3'),('Longest streak',f'{best} days',span,G[4]))):
        y=40+i*46;b+=fade(T(626,y,k,11,'#75847a')+T(626,y+19,v,18,f,extra='font-weight="700"')+T(626,y+32,sub,9,'#75847a'),.15+i*.08,.86-i*.03)
    b+=box(52,149,9,9,G[3],'stroke="#e6edf3"')+T(67,157,'longest streak',9,'#75847a')
    b+=T(486,157,'Less',9,'#75847a')+''.join(pop(512+i*12,149,9,c,.2+i*.015,.87) for i,c in enumerate(G))+T(586,157,'More',9,'#75847a')
    b+=fade(T(52,178,f"{D['total']} contributions in the last year",11),.45,.8)
    save('contributions',830,190,b,f"{D['total']} contributions, longest streak {best} days")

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