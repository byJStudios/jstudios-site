#!/usr/bin/env python3
"""Render a reviewable website release-metadata patch. Never publish or write source."""
from __future__ import annotations
import argparse, datetime, difflib, json, os, re, shutil, sys, tempfile
from pathlib import Path
from release_audit import audit, require, BASE, fetch, managed_pwa_source, PWA_ARCHIVE, NATIVE_SOURCE_LINK

ROOT=Path(__file__).resolve().parents[1]
META_KEYS=('skolary_native','skolary_pwa','lenslink')

def load_state(path):
    data=json.loads(path.read_text(encoding='utf-8-sig'))
    require(set(data)==set(META_KEYS),'Unexpected release-state keys')
    return data

def state_of(report):
    return {k:report[k] for k in META_KEYS}

def exact(s,old,new,count=1):
    require(s.count(old)==count,f'Expected {count} occurrences of managed field {old!r}, found {s.count(old)}')
    return s.replace(old,new)

def assets(meta):
    return [a['url'] for a in meta['assets']]

def tag(repo,meta):
    return BASE+repo+'/releases/tag/'+meta['tag']

def size(a,lang,unit='MB'):
    n=a['size']/(1_000_000 if unit=='MB' else 1_000)
    return (f'{n:.2f}'.replace('.',',') if lang=='de' else f'{n:.2f}')+' '+unit

def release_date(meta,lang):
    d=datetime.date.fromisoformat(meta['published_at'][:10])
    months_de='Januar Februar März April Mai Juni Juli August September Oktober November Dezember'.split()
    months_en='January February March April May June July August September October November December'.split()
    return f'{d.day}. {months_de[d.month-1]} {d.year}' if lang=='de' else f'{d.day} {months_en[d.month-1]} {d.year}'

def summary(n,w):
    return f'Android &amp; Windows: v{n["version"]} b{n["build"]} · PWA: v{w["version"]} b{w["build"]}'

def badge(x):
    return f'v{x["version"]} Stable · b{x["build"]}'

def update_urls(s,repo,old,new):
    # Simultaneous exact replacements; do not touch historical /blob/<tag>/ documentation.
    pairs=dict(zip(assets(old)+[old['checksums'],tag(repo,old)],assets(new)+[new['checksums'],tag(repo,new)]))
    require(len(old['assets'])==len(new['assets']),'Unexpected asset count')
    for a in assets(old)+[old['checksums']]:
        require(a in s,'Missing old managed release URL: '+a)
    pat=re.compile('|'.join(re.escape(x) for x in sorted(pairs,key=len,reverse=True)))
    return pat.sub(lambda m:pairs[m[0]],s)

def update_schema(s,project,old,new):
    pattern=r'(<script type="application/ld\+json">)(.*?)(</script>)'
    matches=0
    def sub(m):
        nonlocal matches
        d=json.loads(m[2])
        for node in d.get('@graph',[]):
            if node.get('@type')=='SoftwareApplication' and node.get('name')==project:
                require(node.get('softwareVersion')==old,'Unexpected structured-data softwareVersion')
                node['softwareVersion']=new;matches+=1
        return m[1]+json.dumps(d,ensure_ascii=False,separators=(',',':'))+m[3]
    result=re.sub(pattern,sub,s,flags=re.S)
    require(matches==1,f'Expected one {project} SoftwareApplication node')
    return result

def update_pwa_source(s, old, new, source):
    """Update only the managed PWA anchor; the page itself stores its old URL."""
    m=managed_pwa_source(s)
    require(re.fullmatch(re.escape(PWA_ARCHIVE)+r"[0-9a-f]{40}\.zip", m["url"])
            and m["build"]==old["build"], "Unexpected existing PWA source link")
    # Change only destination and build label, preserving localized text and markup.
    replacement=m[0].replace(m["url"],source["source_archive"],1).replace(
        "(b"+old["build"]+")","(b"+new["build"]+")",1)
    return s[:m.start()]+replacement+s[m.end():]


def render_files(site,old,new,pwa_source=None):
    n,w,l=(old[k] for k in META_KEYS)
    N,W,L=(new[k] for k in META_KEYS)
    # Immutable stable release tags must not silently acquire different binaries.
    for a,z in [(n,N),(l,L)]:
        if a['tag']==z['tag']:
            require(a['assets']==z['assets'] and a['checksums']==z['checksums'] and a.get('source_archive')==z.get('source_archive'),'Published release assets changed under the same tag')
    # Reject unexpected rollback rather than silently promoting an older release.
    for a,z in [(n,N),(w,W),(l,L)]:
        require(tuple(map(int,z['version'].split('.')))>=tuple(map(int,a['version'].split('.'))),'Release version regressed')
        if 'build' in a: require(int(z['build'])>=int(a['build']),'Release build regressed')
    require(tuple(map(int,L['android_version'].split('.')))>=tuple(map(int,l['android_version'].split('.'))),'Companion version regressed')
    files={}
    for lang,prefix in [('de',''),('en','en/')]:
        if prefix and not (site/'en/index.html').is_file():continue
        rel=prefix+'index.html';s=(site/rel).read_text(encoding='utf8')
        s=exact(s,'<p class="skolary-version-note">'+summary(n,w)+'</p>','<p class="skolary-version-note">'+summary(N,W)+'</p>')
        a=f'<small class="lenslink-release-note">v{l["version"]} · Windows 11 x64 · Apache-2.0</small>'
        z=f'<small class="lenslink-release-note">v{L["version"]} · Windows 11 x64 · Apache-2.0</small>'
        files[rel]=exact(s,a,z)
        rel=prefix+'skolary/index.html';s=(site/rel).read_text(encoding='utf8')
        s=exact(s,'<p class="skolary-version-note">'+summary(n,w)+' · Stable</p>','<p class="skolary-version-note">'+summary(N,W)+' · Stable</p>')
        # Map by platform heading; native and web may share the same old version.
        for platform,a,z in [('Android',n,N),('Windows',n,N),('Browser / PWA',w,W)]:
            p=f'<h3>{platform}</h3><p class="skolary-version">'
            s=exact(s,p+badge(a)+'</p>',p+badge(z)+'</p>')
        for i,label in enumerate(['ARM64-APK','x64-Setup'] if lang=='de' else ['ARM64 APK','x64 setup']):
            s=exact(s,label+' · '+size(n['assets'][i],lang),label+' · '+size(N['assets'][i],lang))
        s=exact(s,f'Release Notes v{n["version"]} ↗',f'Release Notes v{N["version"]} ↗')
        s=update_schema(s,'Skolary',f'{n["version"]} (Android, Windows); {w["version"]} (Web)',f'{N["version"]} (Android, Windows); {W["version"]} (Web)')
        s=update_urls(s,'Skolary',n,N)
        if N.get("source_archive"):
            matches=list(NATIVE_SOURCE_LINK.finditer(s))
            require(len(matches)==1,"Missing or ambiguous native source link")
            m=matches[0]
            require(m["build"]==n["build"] and re.fullmatch(re.escape(PWA_ARCHIVE)+r"[0-9a-f]{40}\.zip",m["url"])
                    and (not n.get("source_archive") or m["url"]==n["source_archive"]),
                    "Unexpected existing native source link")
            replacement=m[0].replace(m["url"],N["source_archive"],1).replace(
                "(b"+n["build"]+")","(b"+N["build"]+")",1)
            s=s[:m.start()]+replacement+s[m.end():]
        if pwa_source is not None:
            s=update_pwa_source(s,w,W,pwa_source)
        files[rel]=s
        rel=prefix+'projects/lenslink/index.html';s=(site/rel).read_text(encoding='utf8')
        label='Veröffentlicht am' if lang=='de' else 'Released on'
        a=f'<p class="lenslink-release-note">v{l["version"]} · Stable · {label} {release_date(l,lang)}</p>'
        z=f'<p class="lenslink-release-note">v{L["version"]} · Stable · {label} {release_date(L,lang)}</p>'
        s=exact(s,a,z)
        s=exact(s,f'<p>Version {l["version"]} · Stable · Apache-2.0</p>',f'<p>Version {L["version"]} · Stable · Apache-2.0</p>')
        s=exact(s,'<small>'+size(l['assets'][0],lang)+' · EXE', '<small>'+size(L['assets'][0],lang)+' · EXE')
        # Scope the size changes to the exact release asset's link; no historical metrics.
        for i in [1,2,3]:
            a,z=l['assets'][i],L['assets'][i]
            if i==3:
                old_text=f'APK · v{l["android_version"]} · {size(a,lang,"KB")}'
                new_text=f'APK · v{L["android_version"]} · {size(z,lang,"KB")}'
            else:
                old_text='ZIP · '+size(a,lang);new_text='ZIP · '+size(z,lang)
            pattern=r'(<a href="'+re.escape(a['url'])+r'">.*?<span>)'+re.escape(old_text)+r'( ↗</span></a>)'
            s,count=re.subn(pattern,lambda m:m[1]+new_text+m[2],s,flags=re.S)
            require(count==1,'Missing or ambiguous asset size field: '+a['name'])
        s=update_schema(s,'LensLink',l['version'],L['version'])
        files[rel]=update_urls(s,'LensLink',l,L)
    return files

def unified(old,new,path):
    for line in difflib.unified_diff(old.splitlines(keepends=True),new.splitlines(keepends=True),fromfile='a/'+path,tofile='b/'+path):
        yield line
        if not line.endswith('\n'):
            yield '\n\\ No newline at end of file\n'

def generate(site,state_path,output,fetcher=None):
    old=load_state(state_path)
    network=fetcher or fetch
    snapshot={}
    def cached(url,api=False):
        key=(url,api)
        if key not in snapshot:snapshot[key]=network(url,api)
        return snapshot[key]
    report=audit(site,cached)
    new=state_of(report)
    # The existing audit intentionally ignores release dates except validated LensLink timestamp.
    source=report["skolary_pwa_source"]
    files=render_files(site,old,new,pwa_source=source)
    # Enforce metadata-field ownership. If current source doesn't match stored state, fail closed.
    changed={k:v for k,v in files.items() if v!=(site/k).read_text(encoding='utf8')}
    state_changed=old!=new
    output.mkdir(parents=True,exist_ok=False)
    (output/'release-report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    patch=[]
    if changed or state_changed:
        with tempfile.TemporaryDirectory() as d:
            staging=Path(d)/'site';shutil.copytree(site,staging)
            for rel,s in files.items():(staging/rel).write_text(s,encoding='utf8')
            # Idempotence is a strict managed-field validation; audit both locales using fresh public evidence.
            require(render_files(staging,new,new,pwa_source=source)==files,'Candidate is not idempotent')
            for langroot in [staging]+([staging/'en'] if (staging/'en/index.html').exists() else []):
                r=audit(langroot,cached)
                require(not r['issues'] and state_of(r)==new and r['skolary_pwa_source']==source,'Candidate failed release audit or public release changed during generation')
        for rel,s in changed.items():
            path='site/'+rel
            patch.extend(unified((site/rel).read_text(encoding='utf8'),s,path))
        if state_changed:
            new_json=json.dumps(new,indent=2,ensure_ascii=False)+'\n'
            patch.extend(unified(state_path.read_text(encoding='utf-8-sig'),new_json,'tools/release-state.json'))
        (output/'release-update.patch').write_text(''.join(patch),encoding='utf8',newline='\n')
    else:
        require(not report['issues'],'Audit reports drift without renderable changes')
        if (site/'en/index.html').is_file():
            require(not audit(site/'en',cached)['issues'],'English release contract drift')
    result={'changed':bool(changed or state_changed),'files':sorted(changed),'review_required':bool(changed or state_changed)}
    (output/'candidate.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'],'a',encoding='utf8') as f:f.write('changed='+str(result['changed']).lower()+'\n')
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--site',type=Path,default=ROOT/'site');p.add_argument('--state',type=Path,default=ROOT/'tools/release-state.json');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    try:print(json.dumps(generate(a.site,a.state,a.output)));return 0
    except Exception as e:print('Release candidate stopped: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
