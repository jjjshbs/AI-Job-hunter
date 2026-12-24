import subprocess,shutil
import argparse, datetime, html, json, os, re, webbrowser
from pathlib import Path
from urllib.request import urlopen

from concurrent.futures import ThreadPoolExecutor
SOURCES = ['rws','weloglobal','OneForma','Meridial','TERRA']
URLS = {'OneForma':'https://www.oneforma.com/jobs/',
        'Meridial':'https://boards-api.greenhouse.io/v1/boards/agency/jobs?content=true',
        'TERRA':'https://api.ashbyhq.com/posting-api/job-board/terra'}
PREFIX={'OneForma':('https://www.oneforma.com/projects/',),
        'Meridial':('https://job-boards.eu.greenhouse.io/agency/jobs/','https://job-boards.greenhouse.io/agency/jobs/'),
        'TERRA':('https://jobs.ashbyhq.com/terra/',)}
from urllib.parse import urljoin, urlsplit

SOURCES += ['DataForce','Mindrift']
URLS.update(DataForce='https://dataforcecommunity.transperfect.com/projects?country%5B%5D=28',
            Mindrift='https://apply.workable.com/api/v1/widget/accounts/toloka-ai')
PREFIX.update(DataForce=('https://dataforcecommunity.transperfect.com/project/',),
              Mindrift=('https://apply.workable.com/toloka-ai/j/',))
def clean(text):
    return ' '.join(html.unescape(re.sub('<[^>]*>',' ',html.unescape(text))).split())

def job(title,place,body,link,kind='',remote=''):
    return dict(text=title.strip(),categories=dict(location=place,commitment=kind),
                descriptionPlain=body,hostedUrl=link,workplaceType=remote)

def parse_feed(org,raw):
    if org=='DataForce':
        if not re.search(r'<option[^>]*selected[^>]*>Singapore</option>',raw,re.I):
            raise ValueError('未确认新加坡筛选条件')
        if 'any active projects for this location' in raw:return []
        rows=[]
        for block in raw.split('<div class="views-row">')[1:]:
            h=re.search(r'<h2[^>]*>(.*?)</h2>',block,re.S)
            a=re.search(r'href="([^"]+)"[^>]*class="button2"',block)
            if not h or not a:continue
            link=urljoin(URLS[org],html.unescape(a[1]))
            if link.startswith(PREFIX[org]):rows.append(job(clean(h[1]),'Singapore',clean(block)[:2500],link))
        if not rows:raise ValueError('未识别项目链接，请查看官网')
        return rows
    if org=='Mindrift':
        data=json.loads(raw)
        if data.get('name')!='Mindrift':raise ValueError('招聘页名称变化')
        rows=[]
        for x in data['jobs']:
            loc=' / '.join(dict.fromkeys([x.get('country') or '']+[a.get('country') or '' for a in x.get('locations') or []]))
            code=x['shortcode']
            if not re.fullmatch('[A-Za-z0-9]+',code):continue
            rows.append(job(x['title'],loc,'公开列表仅提供岗位元数据，请查看原文。 '+str(x.get('department') or ''),
                         PREFIX[org][0]+code+'/',x.get('employment_type') or '', 'remote' if x.get('telecommuting') else ''))
        return rows
    if org=='OneForma':
        rows=[]
        for card in re.findall(r'<article\b[^>]*job-card[^>]*>.*?</article>',raw,re.S|re.I):
            head=re.search(r'<h3[^>]*>.*?href="([^"]+)"[^>]*>(.*?)</a>',card,re.S)
            desc=re.search(r'<p class="jc-desc">(.*?)</p>',card,re.S)
            if not head:continue
            place=' / '.join(x.replace('-',' ').title() for x in re.findall(r'country-([a-z-]+)',card.split('>',1)[0]))
            rows.append(job(clean(head[2]),place,clean(desc[1]) if desc else '',html.unescape(head[1])))
        if not rows:raise ValueError('公开首页无可识别卡片，可能改版')
        return rows
    data=json.loads(raw)
    if org=='TERRA':
        return [job(x['title'],x['location'],x['descriptionPlain'],x['jobUrl'],x.get('employmentType') or '',
                    'remote' if x.get('isRemote') else '') for x in data['jobs'] if x.get('isListed',True)]
    if org=='Meridial':
        return [job(x['title'],x['location']['name'],clean(x['content']),x['absolute_url'],
                    'Freelance' if 'freelance' in x['title'].lower() else '')
                for x in data['jobs'] if 'meridial' in (x.get('company_name') or '').lower()]
    if not isinstance(data,list):raise ValueError('接口格式变化')
    return data

def fetch(org):
    url=URLS.get(org,'https://api.lever.co/v0/postings/'+org+'?mode=json')
    if org in ('TERRA','OneForma','Mindrift','DataForce') and shutil.which('curl.exe' if os.name=='nt' else 'curl'):
        exe=shutil.which('curl.exe' if os.name=='nt' else 'curl')
        res=subprocess.run([exe,'-q','-fLsS','--proto','=https','--max-time','45',url],capture_output=True,timeout=50)
        if res.returncode:raise ValueError('公开页读取失败 '+res.stderr.decode('utf8','replace')[:130])
        return parse_feed(org,res.stdout.decode('utf-8-sig'))
    with urlopen(url,timeout=45) as r:
        return parse_feed(org,r.read().decode('utf-8-sig'))

def collect(o):
    result={}
    for j in fetch(o):
        link=j.get('hostedUrl','')
        if not link.startswith(PREFIX.get(o,('https://jobs.lever.co/'+o+'/',))):continue
        t=j['text'].strip()
        c=j.get('categories') or {}
        loc=' / '.join(c.get('allLocations') or [c.get('location','')])
        kind=c.get('commitment') or ''
        body=j.get('descriptionPlain') or ''
        place=j.get('workplaceType') or ''
        if re.search('on[ -]?site|hybrid|full[ -]?time',t+' '+place+' '+kind,re.I):continue
        if re.search('onsite in Singapore|on-site required',body,re.I):continue
        remote='remote' in (place+loc+kind+body).lower()
        if not remote and o not in ('DataForce','OneForma'):continue
        if not loc:continue
        result[link]=[o,t,loc,kind,link,remote,bool(re.search('talent pool|general application|trainers network|future projects|upcoming|global network',t+' '+body[:220],re.I)),bool(re.search('chinese|mandarin|cantonese',t+' '+body,re.I))]
    return list(result.values())

if __name__=='__main__':
    dest=Path(__file__).parent/'dist'/'data.js'
    old=json.loads(dest.read_text('utf8').split('=',1)[1]) if dest.exists() else {}
    data={}
    with ThreadPoolExecutor(max_workers=5) as pool:
        tasks={o:pool.submit(collect,o) for o in SOURCES}
        for o,f in tasks.items():
            try:
                data[o]=dict(jobs=f.result(),date=datetime.datetime.now(datetime.timezone.utc).date().isoformat(),error=False)
            except Exception as e:
                print(o,str(e))
                data[o]=dict(old.get(o,dict(jobs=[],date='')),error=True)
            print(o,len(data[o]['jobs']))
    if not any(x['jobs'] for x in data.values()):raise SystemExit('No usable results')
    dest.write_text('window.feeds='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c'),'utf8')
