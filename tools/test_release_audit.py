import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from release_audit import audit, release, checksums, pwa, pwa_source, API, BASE, PWA, PWA_METADATA, PWA_ARCHIVE, PWA_COMMIT_API, NATIVE_TAG_API, managed_pwa_source

def fake_release(repo, tag, names):
    sums = "".join(hashlib.sha256(n.encode()).hexdigest()+"  "+n+"\n" for n in names).encode()
    assets = [{"name":n,"size":len(n),"state":"uploaded","digest":"sha256:"+hashlib.sha256(n.encode()).hexdigest(),"browser_download_url":BASE+repo+"/releases/download/"+tag+"/"+n} for n in names]
    assets.append({"name":"SHA256SUMS.txt","size":len(sums),"state":"uploaded","digest":"sha256:"+hashlib.sha256(sums).hexdigest(),"browser_download_url":BASE+repo+"/releases/download/"+tag+"/SHA256SUMS.txt"})
    return {"draft":False,"prerelease":False,"tag_name":tag,"assets":assets,"published_at":"2026-12-01T21:13:08Z"},sums
def fake_pwa_metadata(web, commit="a"*40):
    return {"version":web["version"],"build":int(web["build_number"]),
            "source_status":"published","source_commit":commit,
            "source_archive":PWA_ARCHIVE+commit+".zip"}


def source_link(commit="a"*40, build="84", lang="de"):
    label="PWA-Quellcode" if lang=="de" else "PWA source"
    return f'<a class="text-link" href="{PWA_ARCHIVE}{commit}.zip">{label} (b{build}) · ZIP ↓</a>'


class ReleaseAuditTest(unittest.TestCase):
    def setUp(self):
        self.native,self.nsum=fake_release("Skolary","pilot-b83",["Skolary-v1.0.3-b83-Android-arm64.apk","Skolary-v1.0.3-b83-Windows-x64-Setup.exe"])
        self.lens,self.lsum=fake_release("LensLink","v0.1.1",["LensLink-0.1.1-x64-setup.exe","LensLink-0.1.1-windows-x64-portable.zip","LensLink-0.1.1-source.zip","LensLink-0.1.0-android.apk"])
        self.stable=[]
        self.web={"version":"1.0.4","build_number":"84"}
        self.source=fake_pwa_metadata(self.web)
    def fetch(self,url,api=False):
        if url==API+"Skolary/releases?per_page=100&page=1":return json.dumps(self.stable).encode()
        if url.startswith(NATIVE_TAG_API):
            return json.dumps({"ref":"refs/tags/"+url.removeprefix(NATIVE_TAG_API),"object":{"type":"commit","sha":self.source["source_commit"]}}).encode()
        if url==PWA: return json.dumps(self.web).encode()
        if url==PWA_METADATA: return json.dumps(self.source).encode()
        if url==PWA_COMMIT_API+self.source.get("source_commit",""):
            self.assertFalse(api)
            return json.dumps({"sha":self.source["source_commit"]}).encode()
        for repo,release_data,sums in [("Skolary",self.native,self.nsum),("LensLink",self.lens,self.lsum)]:
            if url==API+repo+"/releases/latest": return json.dumps(release_data).encode()
            if url==BASE+repo+"/releases/download/"+release_data["tag_name"]+"/SHA256SUMS.txt": return sums
        if self.stable and url==BASE+"Skolary/releases/download/"+self.stable[0]["tag_name"]+"/SHA256SUMS.txt":return self.stable_sums
        raise AssertionError("Unexpected network request "+url)
    def test_native_web_split(self):
        self.assertEqual(release("Skolary",self.fetch)["version"],"1.0.3")
        self.assertEqual(pwa(self.fetch),{"version":"1.0.4","build":"84"})
    def test_stable_preferred_over_latest_pilot(self):
        stable,sums=fake_release("Skolary","stable-b83",["Skolary-v1.0.3-b83-Android-arm64.apk","Skolary-v1.0.3-b83-Windows-x64-Setup.exe"])
        self.stable=[stable];self.stable_sums=sums
        actual=release("Skolary",self.fetch)
        self.assertEqual(actual["tag"],"stable-b83")
        self.assertEqual(actual["source_archive"],PWA_ARCHIVE+"a"*40+".zip")
        stable["draft"]=True
        self.assertEqual(release("Skolary",self.fetch)["tag"],"pilot-b83")

    def test_content_addressed_stable_assets(self):
        import hashlib
        names=["Skolary-android-arm64-"+"a"*64+".apk","Skolary-windows-x64-"+"b"*64+".exe"]
        stable,_=fake_release("Skolary","stable-b96",names)
        stable["name"]="Skolary v1.1.0 b96 – Stable OTA"
        sums="".join(h*64+"  "+n+"\n" for h,n in zip("ab",names)).encode()
        for a,h in zip(stable["assets"],"ab"):a["digest"]="sha256:"+h*64
        stable["assets"][-1]["digest"]="sha256:"+hashlib.sha256(sums).hexdigest()
        self.stable=[stable];self.stable_sums=sums
        result=release("Skolary",self.fetch)
        self.assertEqual((result["version"],result["build"],result["tag"]),("1.1.0","96","stable-b96"))
        stable["name"]="Skolary v1.1.0 b95 – Stable OTA"
        with self.assertRaisesRegex(ValueError,"tag/build"):release("Skolary",self.fetch)
        stable["name"]="Skolary v1.1.0 b96 – Stable OTA"
        bad=sums.replace(b"a"*64,b"c"*64,1)
        self.stable_sums=bad
        stable["assets"][0]["digest"]="sha256:"+"c"*64
        stable["assets"][-1]["digest"]="sha256:"+hashlib.sha256(bad).hexdigest()
        with self.assertRaisesRegex(ValueError,"name/digest"):release("Skolary",self.fetch)

    def test_companion_independent(self):
        self.assertEqual(release("LensLink",self.fetch)["android_version"],"0.1.0")
    def test_reject_prerelease(self):
        self.native["prerelease"]=True
        with self.assertRaises(ValueError): release("Skolary",self.fetch)
    def test_reject_draft(self):
        self.native["draft"]=True
        with self.assertRaises(ValueError): release("Skolary",self.fetch)
    def test_reject_bad_digest(self):
        self.native["assets"][0]["digest"]="sha256:"+"0"*64
        with self.assertRaises(ValueError): release("Skolary",self.fetch)
    def test_reject_bad_checksum_file(self):
        self.nsum+=b"\n"
        with self.assertRaises(ValueError): release("Skolary",self.fetch)
    def test_reject_missing_asset(self):
        self.native["assets"].pop(0)
        with self.assertRaises(ValueError): release("Skolary",self.fetch)
    def test_reject_duplicate_asset(self):
        self.native["assets"].append(self.native["assets"][0])
        with self.assertRaises(ValueError): release("Skolary",self.fetch)
    def test_reject_bad_asset_url(self):
        self.native["assets"][0]["browser_download_url"]="https://example.com/a.apk"
        with self.assertRaises(ValueError): release("Skolary",self.fetch)
    def test_reject_bad_web_version(self):
        self.web["version"]="1.0.4-rc"
        with self.assertRaises(ValueError): pwa(self.fetch)
    def test_reject_checksum_duplicate(self):
        raw=b"a"*64+b"  a.apk\n"
        with self.assertRaises(ValueError): checksums(raw+raw)
    def test_website_drift(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def write(rel,text):
                f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text,encoding="utf-8")
            def links(r):
                return "".join('<a href="'+a["browser_download_url"]+'">download</a>' for a in r["assets"])
            versions="v1.0.3 b83 v1.0.4 b84 v0.1.1"
            write("index.html",versions)
            write("skolary/index.html",versions+links(self.native)+'<a href="https://skolary-jstudios.pages.dev/private-preview/">PWA</a>'+source_link())
            write("projects/lenslink/index.html","v0.1.1 v0.1.0 "+links(self.lens))
            write("projects/metaclear/index.html","Personal project")
            self.assertEqual(audit(root,self.fetch)["issues"],[])
            self.web["build_number"]="85"
            self.source=fake_pwa_metadata(self.web)
            self.assertEqual(len(audit(root,self.fetch)["issues"]),3)
            self.web["build_number"]="84"
            self.source=fake_pwa_metadata(self.web)
            write("projects/lenslink/index.html","v0.1.1 v0.1.0")
            self.assertIn("LensLink: release download links differ",audit(root,self.fetch)["issues"])
    def test_pwa_metadata_validates_live_pair_and_archive(self):
        web=pwa(self.fetch)
        self.assertEqual(pwa_source(web,self.fetch),{
            "source_commit":"a"*40,"source_archive":PWA_ARCHIVE+"a"*40+".zip"})
        for key,bad in [("version","1.0.5"),("build",85),("source_status","draft"),
                        ("source_commit","main"),("source_commit","a"*39),
                        ("source_archive","https://example.com/archive.zip"),
                        ("source_archive",PWA_ARCHIVE+"b"*40+".zip")]:
            with self.subTest(key=key,bad=bad):
                self.source=fake_pwa_metadata(self.web)
                self.source[key]=bad
                with self.assertRaises(ValueError):pwa_source(web,self.fetch)
        self.source=fake_pwa_metadata(self.web)
        del self.source["source_commit"]
        with self.assertRaises(ValueError):pwa_source(web,self.fetch)

    def test_public_commit_resolution_required(self):
        import urllib.error
        web=pwa(self.fetch)
        commit=self.source["source_commit"]
        for code in (404,403,429,503):
            def unavailable(url,api=False):
                if url==PWA_COMMIT_API+commit:
                    self.assertFalse(api)
                    raise urllib.error.HTTPError(url,code,"unavailable",{},None)
                return self.fetch(url,api)
            with self.subTest(code=code):
                with self.assertRaises(urllib.error.HTTPError):pwa_source(web,unavailable)
        for response in ({"sha":"b"*40},{"message":"Not Found"},[]):
            def wrong(url,api=False):
                if url==PWA_COMMIT_API+commit:return json.dumps(response).encode()
                return self.fetch(url,api)
            with self.subTest(response=response):
                with self.assertRaises(ValueError):pwa_source(web,wrong)

    def test_pwa_source_drift_both_locales_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            def write(rel,text):
                f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(text,encoding="utf-8")
            def links(r):
                return "".join('<a href="'+a["browser_download_url"]+'">download</a>' for a in r["assets"])
            versions="v1.0.3 b83 v1.0.4 b84 v0.1.1"
            fixed=versions+links(self.native)+'<a href="https://skolary-jstudios.pages.dev/private-preview/">PWA</a>'
            write("index.html",versions)
            write("en/index.html",versions)
            write("projects/lenslink/index.html","v0.1.1 v0.1.0 "+links(self.lens))
            write("projects/metaclear/index.html","Personal project")
            de="skolary/index.html";en="en/skolary/index.html"
            write(de,fixed+source_link())
            write(en,fixed+source_link(lang="en"))
            self.assertEqual(audit(root,self.fetch)["issues"],[])
            # Same version and build, new corresponding source commit.
            self.source=fake_pwa_metadata(self.web,"b"*40)
            expected=lambda rel:rel+": PWA corresponding source link differs"
            self.assertEqual(audit(root,self.fetch)["issues"],[expected(de),expected(en)])
            write(de,fixed+source_link("b"*40))
            self.assertEqual(audit(root,self.fetch)["issues"],[expected(en)])
            write(en,fixed+source_link("b"*40,lang="en"))
            self.assertEqual(audit(root,self.fetch)["issues"],[])
            for bad in ["",source_link("b"*40,lang="en")*2,source_link("b"*40,"83","en"),
                        source_link("b"*40,lang="en").replace(PWA_ARCHIVE,"https://example.com/"),
                        source_link("b"*40,lang="en")+source_link("a"*40,lang="en").replace('class="text-link"','title="Other"'),
                        source_link("b"*40,lang="en")+'<A HREF="'+PWA_ARCHIVE+'a'*40+'.zip"><span>Download</span></A>',
                        source_link("b"*40,lang="en")+'<a href="https://github.com/byJStudios/Skolary/tree/release/b84-source">Old source</a>',
                        source_link("b"*40,lang="en")+'<a href="https://example.com/old"><span>Web</span> source code</a>',
                        '<!--'+source_link("b"*40,lang="en")+'-->']:
                with self.subTest(bad=bad):
                    write(en,fixed+bad)
                    self.assertEqual(audit(root,self.fetch)["issues"],[expected(en)])


if __name__=="__main__":
    unittest.main()
