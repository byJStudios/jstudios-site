import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from release_audit import audit, release, checksums, pwa, API, BASE, PWA

def fake_release(repo, tag, names):
    sums = "".join(hashlib.sha256(n.encode()).hexdigest()+"  "+n+"\n" for n in names).encode()
    assets = [{"name":n,"size":len(n),"state":"uploaded","digest":"sha256:"+hashlib.sha256(n.encode()).hexdigest(),"browser_download_url":BASE+repo+"/releases/download/"+tag+"/"+n} for n in names]
    assets.append({"name":"SHA256SUMS.txt","size":len(sums),"state":"uploaded","digest":"sha256:"+hashlib.sha256(sums).hexdigest(),"browser_download_url":BASE+repo+"/releases/download/"+tag+"/SHA256SUMS.txt"})
    return {"draft":False,"prerelease":False,"tag_name":tag,"assets":assets,"published_at":"2026-12-01T21:13:08Z"},sums

class ReleaseAuditTest(unittest.TestCase):
    def setUp(self):
        self.native,self.nsum=fake_release("Skolary","pilot-b83",["Skolary-v1.0.3-b83-Android-arm64.apk","Skolary-v1.0.3-b83-Windows-x64-Setup.exe"])
        self.lens,self.lsum=fake_release("LensLink","v0.1.1",["LensLink-0.1.1-x64-setup.exe","LensLink-0.1.1-windows-x64-portable.zip","LensLink-0.1.1-source.zip","LensLink-0.1.0-android.apk"])
        self.web={"version":"1.0.4","build_number":"84"}
    def fetch(self,url,api=False):
        if url==PWA: return json.dumps(self.web).encode()
        for repo,release_data,sums in [("Skolary",self.native,self.nsum),("LensLink",self.lens,self.lsum)]:
            if url==API+repo+"/releases/latest": return json.dumps(release_data).encode()
            if url==BASE+repo+"/releases/download/"+release_data["tag_name"]+"/SHA256SUMS.txt": return sums
        raise AssertionError("Unexpected network request "+url)
    def test_native_web_split(self):
        self.assertEqual(release("Skolary",self.fetch)["version"],"1.0.3")
        self.assertEqual(pwa(self.fetch),{"version":"1.0.4","build":"84"})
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
            write("skolary/index.html",versions+links(self.native)+'<a href="https://skolary-jstudios.pages.dev/private-preview/">PWA</a>')
            write("projects/lenslink/index.html","v0.1.1 v0.1.0 "+links(self.lens))
            write("projects/metaclear/index.html","Personal project")
            self.assertEqual(audit(root,self.fetch)["issues"],[])
            self.web["build_number"]="85"
            self.assertEqual(len(audit(root,self.fetch)["issues"]),2)
            self.web["build_number"]="84"
            write("projects/lenslink/index.html","v0.1.1 v0.1.0")
            self.assertIn("LensLink: release download links differ",audit(root,self.fetch)["issues"])

if __name__=="__main__":
    unittest.main()
