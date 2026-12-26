import json,os,io,math,datetime as dt,urllib.request as U,pathlib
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
    return f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" fill="{fill}" {extra}>{e(str(s))}</text>'
def box(x,y,w,h,f,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{f}" {extra}/>'
def save(name,w,h,body,label):
    css='''@keyframes glow{0%,100%{opacity:.45}50%{opacity:1}}
@keyframes rise{0%{opacity:0;transform:translateY(8px)}12%,90%{opacity:1;transform:none}100%{opacity:0}}
@keyframes type{0%{width:0}35%,100%{width:420px}}
.g{animation:glow 3s ease-in-out infinite}.r{animation:rise 8s ease-out infinite both}.t{animation:type 7s steps(40) infinite}
@media (prefers-reduced-motion:reduce){.g,.r,.t{animation:none}.s{display:none}}'''
    (A/f'{name}.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{e(label)}"><style>{css}</style><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="12" fill="#0d120f" stroke="#1f2d24"/>{body}</svg>')
def d(s): return f'style="animation-delay:{s:.2f}s"'

def hero(src):
    im=ImageOps.autocontrast(ImageOps.fit(Image.open(src).convert('L'),(30,30)))
    b=''
    for y in range(30):
        for x in range(30):
            r=math.hypot(x-14.5,y-14.5)
            if r<=15.5: b+=box(590+x*7,25+y*7,6,6,G[1+min(4,im.getpixel((x,y))*5//256)],f'class="g" {d(r*.11)}')
    b+=T(30,55,f'~/{USER} $ whoami',13,'#75847a')
    first,_,rest=C['name'].partition(' ')
    for i,(s,y) in enumerate(((first,105),(rest,147))):
        b+=T(30,y,s,38,font=SANS,extra='font-weight="700"')
        # pixel scramble that sweeps away left to right
        for k in range(int(len(s)*21/9)):
            for j in range(3):
                b+=f'<rect class="s" x="{30+k*9}" y="{y-25+j*9}" width="8" height="8" fill="{G[1+(k*7+j*3+i)%5]}" opacity="0"><animate attributeName="opacity" values="1;1;0;0;1" keyTimes="0;{.05+k*.006:.3f};{.09+k*.006:.3f};.97;1" dur="6s" repeatCount="indefinite"/></rect>'
    b+=T(30,188,C['role'],16,G[5],SANS)+T(30,213,C['location'],13,'#75847a')+T(30,235,'@'+USER,13,G[4])
    save('hero',830,260,b,f"{C['name']}, {C['role']}, {C['location']}")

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
        b+=T(44,33,p['repo'],14,extra='font-weight="700"')+T(20,62,p['text'],12,'#75847a',SANS)
        b+=T(20,82,f"github.com/{USER}/{p['repo']}",10,'#75847a')
        b+=f'<circle cx="25" cy="103" r="5" fill="{G[4]}"/>'+T(36,107,p['lang'],11)+T(390,107,f'★ {stars}',11,'#75847a',extra='text-anchor="end"')
        save(f'project{i+1}',410,125,b,p['repo'])
    for k,label in (('github','GitHub'),('portfolio','My portfolio'),('linkedin','LinkedIn')):
        save(k,260,44,box(20,17,10,10,G[4],'class="g"')+T(130,28,label,15,font=SANS,extra='text-anchor="middle" font-weight="700"'),label)
    b=T(24,32,'$ git push origin main')+''.join(box(24+i*17,48,12,12,G[1+i%5],f'class="g" {d(i*.08)}') for i in range(46))
    b+=T(24,90,'Everything up-to-date',12,'#75847a')+T(806,90,f'github.com/{USER}',12,G[4],extra='text-anchor="end"')
    save('footer',830,110,b,'Everything up-to-date')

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
