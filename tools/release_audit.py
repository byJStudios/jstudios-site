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
from urllib.parse import urlsplit, unquote
import unicodedata

BASE = "https://github.com/byJStudios/"
API = "https://api.github.com/repos/byJStudios/"
PWA = "https://skolary-jstudios.pages.dev/private-preview/version.json"
SEMVER = r"\d+\.\d+\.\d+"
PWA_METADATA = API + "Skolary/contents/docs/pwa-release.json?ref=main"
PWA_ARCHIVE = BASE + "Skolary/archive/"
PWA_COMMIT_API = API + "Skolary/git/commits/"
NATIVE_TAG_API = API + "Skolary/git/ref/tags/"
NATIVE_SOURCE_LINK = re.compile(
    r'<a class="text-link" href="(?P<url>[^"]*)">'
    r'Android(?:-/Windows-Quellcode| / Windows source) \(b(?P<build>\d+)\) · ZIP ↓</a>'
)
# Exact edit contract: never rewrite unfamiliar markup. Semantic anchor discovery
# below is independent of formatting and must succeed before using this regex.
PWA_SOURCE_LINK = re.compile(
    r'<a class="text-link" href="(?P<url>[^"]*)">'
    r'PWA(?:-Quellcode| source) \(b(?P<build>\d+)\) · ZIP ↓</a>'
)



def fetch(url, api=False):
    headers = {"User-Agent": "JStudios-release-audit/1.0", "Accept": "application/vnd.github+json" if api else "*/*"}
    if url == PWA_METADATA:
        headers["Accept"] = "application/vnd.github.raw+json"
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
    if repo == "Skolary" and tag.startswith("pilot-b"):
        # GitHub latest can point to the OTA migration channel even when a
        # public Stable release exists. Prefer the highest published stable build.
        stable = []
        page = 1
        while True:
            batch = json.loads(fetcher(API+repo+f"/releases?per_page=100&page={page}", True))
            require(isinstance(batch,list), "Skolary: invalid release list")
            stable.extend(x for x in batch if re.fullmatch(r"stable-b\d+",x.get("tag_name",""))
                          and x.get("draft") is False and x.get("prerelease") is False)
            if len(batch)<100: break
            page += 1
        if stable:
            r = max(stable,key=lambda x:int(x["tag_name"][8:]))
            tag = r["tag_name"]
    require(re.fullmatch(r"(?:v"+SEMVER+r"|(?:pilot|stable)-b\d+)", tag), repo+": unknown release tag format")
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
        if tag.startswith("stable-b") and any(re.fullmatch(r"Skolary-(?:android-arm64|windows-x64)-[0-9a-f]{64}\.(?:apk|exe)", n) for n in assets):
            android=asset(r"Skolary-android-arm64-[0-9a-f]{64}\.apk")
            windows=asset(r"Skolary-windows-x64-[0-9a-f]{64}\.exe")
            for a in (android,windows):
                require(a["name"].rsplit("-",1)[1].split(".")[0]==a["sha256"],
                        "Skolary: content-addressed asset name/digest mismatch")
            m=re.fullmatch(r"Skolary v("+SEMVER+r") b(\d+)\s*[-–—]\s*Stable OTA",r.get("name",""))
            require(m, "Skolary: invalid Stable release version title")
            v,b=m.groups()
        else:
            android=asset(r"Skolary-v"+SEMVER+r"-b\d+-Android-arm64\.apk")
            windows=asset(r"Skolary-v"+SEMVER+r"-b\d+-Windows-x64-Setup\.exe")
            m=re.fullmatch(r"Skolary-v("+SEMVER+r")-b(\d+)-Android-arm64\.apk",android["name"])
            v,b=m.groups()
            require(windows["name"]==f"Skolary-v{v}-b{b}-Windows-x64-Setup.exe", "Skolary native versions differ")
        require(tag in (f"pilot-b{b}",f"stable-b{b}",f"v{v}"), "Skolary tag/build mismatch")
        result=dict(tag=tag, version=v, build=b, assets=[android,windows], checksums=assets["SHA256SUMS.txt"]["url"])
        if tag.startswith("stable-b"):
            ref=json.loads(fetcher(NATIVE_TAG_API+tag,False))
            obj=ref.get("object",{})
            commit=obj.get("sha")
            require(ref.get("ref")=="refs/tags/"+tag and obj.get("type")=="commit"
                    and isinstance(commit,str) and re.fullmatch(r"[0-9a-f]{40}",commit),
                    "Skolary: invalid public Stable source tag")
            resolved=json.loads(fetcher(PWA_COMMIT_API+commit,False))
            require(isinstance(resolved,dict) and resolved.get("sha")==commit,
                    "Public Stable source commit did not resolve exactly")
            result["source_archive"]=PWA_ARCHIVE+commit+".zip"
        return result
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


class SourceAnchors(HTMLParser):
    """Discover actual anchors, including nested text, alternate labels and URLs."""
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.offsets=[0]+[m.end() for m in re.finditer("\n",html)]
        self.current=None
        self.found=[]
        self.feed(html)
        self.close()
        self.finish()

    def handle_starttag(self, tag, attrs):
        if tag=="a":
            self.finish()
            line,col=self.getpos()
            self.current=(self.offsets[line-1]+col,attrs,[])
        if self.current is not None:
            self.current[2].extend(v for k,v in attrs if k in ("aria-label","title","alt") and v)

    def handle_data(self,data):
        if self.current is not None:self.current[2].append(data)

    def handle_endtag(self,tag):
        if tag=="a":self.finish()

    def finish(self):
        if self.current is None:return
        offset,attrs,parts=self.current
        self.current=None
        label=unicodedata.normalize("NFKC"," ".join(parts)).casefold()
        hrefs=[v or "" for k,v in attrs if k=="href"]
        platform=bool(re.search(r"\b(?:pwa|web(?:app|[- ]app)?|browser)\b",label))
        source=bool(re.search(r"quell\s*code|source|quelltext|zip|archive",label))
        native=bool(re.fullmatch(
            r"\s*(?:android\s*[-/]?\s*/?\s*windows[- ]quellcode|android\s*/\s*windows source)\s*\(b\d+\)\s*·\s*zip\s*↓\s*",label))
        candidate=platform and source
        for href in hrefs:
            try:u=urlsplit(unquote(href.strip()))
            except ValueError:continue
            path=u.path.casefold()
            repo=path.startswith("/byjstudios/skolary/")
            github=(u.hostname or "").casefold() in ("github.com","www.github.com","codeload.github.com","api.github.com")
            archive=github and (repo and re.search(r"/(?:archive|zip|zipball|tarball|legacy\.zip|tree|commit|commits)/",path)
                or path.startswith("/repos/byjstudios/skolary/") and re.search(r"/(?:zipball|tarball|commits|git/commits)/",path))
            pwa_ref=github and repo and bool(re.search(r"(?:pwa|web|browser|release/b\d+-source)",path))
            if pwa_ref or (archive and not native):candidate=True
        if candidate:self.found.append((offset,hrefs))


def managed_pwa_source(html):
    """Fail closed for missing, ambiguous or noncanonical actual source anchors."""
    candidates=SourceAnchors(html).found
    require(len(candidates)==1,"Missing or ambiguous PWA source link")
    offset,hrefs=candidates[0]
    m=PWA_SOURCE_LINK.match(html,offset)
    require(m is not None and hrefs==[m["url"]],"Unexpected PWA source link markup")
    return m


def pwa(fetcher=fetch):
    r=json.loads(fetcher(PWA))
    v,b=r["version"],str(r["build_number"])
    require(re.fullmatch(SEMVER,v) and re.fullmatch(r"\d+",b),"Invalid PWA version/build")
    return dict(version=v,build=b)

def pwa_source(web, fetcher=fetch):
    """Read the authoritative public source record; never infer it from a tag."""
    meta=json.loads(fetcher(PWA_METADATA,True))
    require(isinstance(meta,dict), "Invalid PWA source metadata")
    require(meta.get("version")==web["version"] and str(meta.get("build"))==web["build"],
            "PWA source metadata does not match live version/build")
    require(meta.get("source_status")=="published", "PWA corresponding source is not published")
    commit=meta.get("source_commit")
    require(isinstance(commit,str) and re.fullmatch(r"[0-9a-f]{40}",commit),
            "Invalid PWA source commit")
    archive=PWA_ARCHIVE+commit+".zip"
    require(meta.get("source_archive")==archive, "PWA source archive does not match commit")
    # Deliberately anonymous: a token with private access must not make a
    # non-public commit appear downloadable. GitHub must resolve the exact SHA.
    resolved=json.loads(fetcher(PWA_COMMIT_API+commit,False))
    require(isinstance(resolved,dict) and resolved.get("sha")==commit,
            "Public PWA source commit did not resolve exactly")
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
    if native["tag"].startswith("stable-b"):
        expect(BASE+"Skolary/releases/tag/"+native["tag"] in sk.links,"Skolary: missing Stable release notes")
        matches=list(NATIVE_SOURCE_LINK.finditer((site/"skolary/index.html").read_text(encoding="utf-8")))
        expect(len(matches)==1 and matches[0]["url"]==native["source_archive"] and matches[0]["build"]==native["build"],
               "Skolary: Stable native source link differs")
    expect("https://skolary-jstudios.pages.dev/private-preview/" in sk.links,"Skolary: missing PWA link")
    expect(not any("/MetaClear/releases/" in x or "/Skolary-Private" in x for p in (home,sk,ll,mc) for x in p.links),"Private release link in public pages")
    for rel in ["skolary/index.html"]+(["en/skolary/index.html"] if (site/"en/index.html").is_file() else []):
        try:
            match=managed_pwa_source((site/rel).read_text(encoding="utf-8"))
            ok=match["url"]==source["source_archive"] and match["build"]==web["build"]
        except ValueError:
            ok=False
        expect(ok,rel+": PWA corresponding source link differs")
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
