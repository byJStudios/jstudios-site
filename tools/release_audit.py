#!/usr/bin/env python3
"""Read-only public release contract audit for JStudios website.

No app source, private release feeds, write credentials or deployment changes.
A mismatch exits nonzero and prints the public candidate metadata for review.
"""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import urllib.request
from html.parser import HTMLParser

BASE = "https://github.com/byJStudios/"
API = "https://api.github.com/repos/byJStudios/"
PWA = "https://skolary-jstudios.pages.dev/private-preview/version.json"
SEMVER = r"\d+\.\d+\.\d+"
PWA_METADATA = "https://raw.githubusercontent.com/byJStudios/Skolary/main/docs/pwa-release.json"
PWA_ARCHIVE = BASE + "Skolary/archive/"
# Exact managed anchor contract shared by the audit, renderer and offline tests.
# Match the localized link label independently of the destination so stale/unsafe
# URLs, missing links and duplicate managed anchors cannot pass the audit.
PWA_SOURCE_LINK = re.compile(
    r'<a class="text-link" href="(?P<url>[^"]*)">'
    r'PWA(?:-Quellcode| source) \(b(?P<build>\d+)\) · ZIP ↓</a>'
)



def fetch(url, api=False):
    headers = {"User-Agent": "JStudios-release-audit/1.0", "Accept": "application/vnd.github+json" if api else "*/*"}
    if api and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return r.read(2_000_001)

def require(condition, message):
    if not condition:
        raise ValueError(message)

def checksums(raw):
    result = {}
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        m = re.fullmatch(r"([0-9a-fA-F]{64})\s+\*?([^/\\]+)", line.strip())
        require(m and m[2] not in result, "Invalid or duplicate checksum entry")
        result[m[2]] = m[1].lower()
    return result

def release(repo, fetcher=fetch):
    r = json.loads(fetcher(API+repo+"/releases/latest", True))
    require(r.get("draft") is False and r.get("prerelease") is False, repo+": not a published stable release")
    tag = r["tag_name"]
    require(re.fullmatch(r"(?:v"+SEMVER+r"|pilot-b\d+)", tag), repo+": unknown release tag format")
    require(repo == "Skolary" or tag.startswith("v"), repo+": unexpected tag")
    assets = {}
    for a in r["assets"]:
        name = a["name"]
        url = BASE+repo+"/releases/download/"+tag+"/"+name
        require(a.get("browser_download_url") == url and a.get("state") == "uploaded", repo+": unexpected asset URL or state: "+name)
        require(name not in assets and a["size"] > 0, repo+": duplicate or empty asset")
        assets[name] = dict(url=url, size=a["size"], digest=a.get("digest"))
    require("SHA256SUMS.txt" in assets, repo+": missing checksum list")
    raw = fetcher(assets["SHA256SUMS.txt"]["url"])
    require(len(raw)<=100_000, repo+": checksum list too large")
    import hashlib
    require(assets["SHA256SUMS.txt"]["digest"] == "sha256:"+hashlib.sha256(raw).hexdigest(), repo+": checksum list digest mismatch")
    sums = checksums(raw)
    def asset(pattern):
        found = [n for n in assets if re.fullmatch(pattern, n)]
        require(len(found)==1, repo+": missing or ambiguous asset: "+pattern)
        n = found[0]
        a = assets[n]
        require(n in sums and a["digest"]=="sha256:"+sums[n], repo+": digest mismatch: "+n)
        return dict(name=n, sha256=sums[n], **a)
    if repo == "Skolary":
        android=asset(r"Skolary-v"+SEMVER+r"-b\d+-Android-arm64\.apk")
        windows=asset(r"Skolary-v"+SEMVER+r"-b\d+-Windows-x64-Setup\.exe")
        m=re.fullmatch(r"Skolary-v("+SEMVER+r")-b(\d+)-Android-arm64\.apk",android["name"])
        v,b=m.groups()
        require(windows["name"]==f"Skolary-v{v}-b{b}-Windows-x64-Setup.exe", "Skolary native versions differ")
        require(tag in (f"pilot-b{b}",f"v{v}"), "Skolary tag/build mismatch")
        return dict(tag=tag, version=v, build=b, assets=[android,windows], checksums=assets["SHA256SUMS.txt"]["url"])
    require(re.fullmatch(r"v"+SEMVER,tag), "LensLink tag invalid")
    v=tag[1:]
    escaped=re.escape(v)
    installer=asset(r"LensLink-"+escaped+r"-x64-setup\.exe")
    portable=asset(r"LensLink-"+escaped+r"-windows-x64-portable\.zip")
    source=asset(r"LensLink-"+escaped+r"-source\.zip")
    android=asset(r"LensLink-"+SEMVER+r"-android\.apk")
    av=re.fullmatch(r"LensLink-("+SEMVER+r")-android\.apk",android["name"])[1]
    published=r.get("published_at")
    require(isinstance(published,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",published),"LensLink: invalid release timestamp")
    import datetime
    datetime.datetime.fromisoformat(published.replace("Z","+00:00"))
    return dict(tag=tag,version=v,android_version=av,assets=[installer,portable,source,android],checksums=assets["SHA256SUMS.txt"]["url"],published_at=published)

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.links=set()
        self.parts=[]
        self.feed(path.read_text(encoding="utf-8"))
    def handle_starttag(self,tag,attrs):
        if tag=="a":
            href=dict(attrs).get("href")
            if href: self.links.add(href)
    def handle_data(self,data):
        self.parts.append(data)
    @property
    def text(self):
        return " ".join(" ".join(self.parts).split())

def pwa(fetcher=fetch):
    r=json.loads(fetcher(PWA))
    v,b=r["version"],str(r["build_number"])
    require(re.fullmatch(SEMVER,v) and re.fullmatch(r"\d+",b),"Invalid PWA version/build")
    return dict(version=v,build=b)

def pwa_source(web, fetcher=fetch):
    """Read the authoritative public source record; never infer it from a tag."""
    meta=json.loads(fetcher(PWA_METADATA))
    require(isinstance(meta,dict), "Invalid PWA source metadata")
    require(meta.get("version")==web["version"] and str(meta.get("build"))==web["build"],
            "PWA source metadata does not match live version/build")
    require(meta.get("source_status")=="published", "PWA corresponding source is not published")
    commit=meta.get("source_commit")
    require(isinstance(commit,str) and re.fullmatch(r"[0-9a-f]{40}",commit),
            "Invalid PWA source commit")
    archive=PWA_ARCHIVE+commit+".zip"
    require(meta.get("source_archive")==archive, "PWA source archive does not match commit")
    return dict(source_commit=commit, source_archive=archive)


def audit(site, fetcher=fetch):
    native=release("Skolary",fetcher)
    web=pwa(fetcher)
    source=pwa_source(web,fetcher)
    lens=release("LensLink",fetcher)
    report=dict(skolary_native=native,skolary_pwa=web,skolary_pwa_source=source,lenslink=lens,metaclear={"policy":"manual/private; no release polling"})
    errors=[]
    def expect(ok,msg):
        if not ok: errors.append(msg)
    def page(rel):
        return Page(site/rel)
    home,sk,ll,mc=map(page,["index.html","skolary/index.html","projects/lenslink/index.html","projects/metaclear/index.html"])
    for p,label in [(home,"homepage"),(sk,"Skolary")]:
        for rel,key in [(native,"native"),(web,"PWA")]:
            expect(re.search(r"v"+re.escape(rel["version"])+r"(?:\s+Stable\s*[·•]?\s*|\s+)b"+rel["build"]+r"\b",p.text),label+": stale "+key+" version")
    for p,label,meta,repo in [(sk,"Skolary",native,"Skolary"),(ll,"LensLink",lens,"LensLink")]:
        expected={a["url"] for a in meta["assets"]}|{meta["checksums"]}
        actual={x for x in p.links if x.startswith(BASE+repo+"/releases/download/")}
        expect(expected==actual,label+": release download links differ")
    for p,label in [(home,"homepage"),(ll,"LensLink")]:
        expect("v"+lens["version"] in p.text,label+": stale LensLink version")
    expect("v"+lens["android_version"] in ll.text,"LensLink: stale Android companion version")
    expect("https://skolary-jstudios.pages.dev/private-preview/" in sk.links,"Skolary: missing PWA link")
    expect(not any("/MetaClear/releases/" in x or "/Skolary-Private" in x for p in (home,sk,ll,mc) for x in p.links),"Private release link in public pages")
    for rel in ["skolary/index.html"]+(["en/skolary/index.html"] if (site/"en/index.html").is_file() else []):
        matches=list(PWA_SOURCE_LINK.finditer((site/rel).read_text(encoding="utf-8")))
        expect(len(matches)==1 and matches[0]["url"]==source["source_archive"]
               and matches[0]["build"]==web["build"],
               rel+": PWA corresponding source link differs")
    report["issues"]=errors
    return report

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site",type=Path,default=Path(__file__).resolve().parents[1]/"site")
    args=parser.parse_args()
    try:
        report=audit(args.site)
        print(json.dumps(report,indent=2,ensure_ascii=True))
        return 1 if report["issues"] else 0
    except Exception as e:
        print("Release audit stopped: "+str(e),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
