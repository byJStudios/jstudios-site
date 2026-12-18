from pathlib import Path
import copy, json, shutil, tempfile, unittest, re
from release_candidate import render_files, generate, load_state, unified, META_KEYS, update_pwa_source
from release_audit import audit, API, BASE, PWA, PWA_METADATA, PWA_ARCHIVE, PWA_SOURCE_LINK, PWA_COMMIT_API, NATIVE_TAG_API
from test_release_audit import fake_release, fake_pwa_metadata

ROOT=Path(__file__).resolve().parents[1]
SITE=ROOT/'site'
STATE=ROOT/'tools/release-state.json'

def bump(v):
    a,b,c=map(int,v.split('.'));return f'{a}.{b}.{c+1}'

class CandidateTest(unittest.TestCase):
    def setUp(self):
        self.old=load_state(STATE)
    def next_state(self, native=True, web=True, lens=True):
        x=copy.deepcopy(self.old)
        if native:
            n=x['skolary_native'];v,b=bump(n['version']),str(int(n['build'])+1)
            r,_=fake_release('Skolary','pilot-b'+b,[f'Skolary-v{v}-b{b}-Android-arm64.apk',f'Skolary-v{v}-b{b}-Windows-x64-Setup.exe'])
            from release_audit import release
            data,sums=fake_release('Skolary','pilot-b'+b,[a['name'] for a in r['assets'][:-1]])
            n=release('Skolary',lambda u,api=False:b"[]" if "/releases?" in u else json.dumps(data).encode() if api else sums)
            x['skolary_native']=n
        if web:
            w=x['skolary_pwa'];w.update(version=bump(w['version']),build=str(int(w['build'])+1))
        if lens:
            l=x['lenslink'];v,av=bump(l['version']),bump(l['android_version'])
            data,sums=fake_release('LensLink','v'+v,[f'LensLink-{v}-x64-setup.exe',f'LensLink-{v}-windows-x64-portable.zip',f'LensLink-{v}-source.zip',f'LensLink-{av}-android.apk'])
            data['published_at']='2027-01-02T10:00:00Z'
            from release_audit import release
            x['lenslink']=release('LensLink',lambda u,api=False:b"[]" if "/releases?" in u else json.dumps(data).encode() if api else sums)
        return x
    def test_noop_preserves_exact_source(self):
        f=render_files(SITE,self.old,self.old)
        self.assertTrue(all(v==(SITE/k).read_text(encoding='utf8') for k,v in f.items()))
    def test_native_web_split_and_history(self):
        n=self.next_state()
        f=render_files(SITE,self.old,n)
        for k,v in f.items():
            raw=(SITE/k).read_text(encoding='utf8')
            self.assertEqual(re.findall(r'<svg\b.*?</svg>',raw,re.S),re.findall(r'<svg\b.*?</svg>',v,re.S))
            if k.endswith('lenslink/index.html'):
                # Historical validation and chronology remain byte-for-byte unchanged.
                for anchor in ['lenslink-performance','lenslink-development']:
                    pat=r'<section class="section '+anchor+r'">.*?</section>'
                    self.assertEqual(re.findall(pat,raw,re.S),re.findall(pat,v,re.S))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'site';shutil.copytree(SITE,root)
            for k,v in f.items():(root/k).write_text(v,encoding='utf8')
            self.assertEqual(render_files(root,n,n),f)
    def test_independent_web_update(self):
        n=self.next_state(native=False,lens=False)
        f=render_files(SITE,self.old,n)
        for k,v in f.items():
            if k.endswith('lenslink/index.html'):self.assertEqual(v,(SITE/k).read_text(encoding='utf8'))
            else:
                self.assertIn('v'+n['skolary_pwa']['version'],v)
                self.assertIn('v'+self.old['skolary_native']['version'],v)
    def test_equal_old_versions_diverge(self):
        # Build a synthetic state whose native and web badges are identical, then change only web.
        s=copy.deepcopy(self.old)
        s['skolary_pwa']={k:s['skolary_native'][k] for k in ('version','build')}
        # The real renderer rejects rollback; construct the equivalent fixture by moving native forward.
        s=self.next_state(native=True,web=False,lens=False)
        s['skolary_pwa']={k:s['skolary_native'][k] for k in ('version','build')}
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'site';shutil.copytree(SITE,root)
            for k,v in render_files(SITE,self.old,s).items():(root/k).write_text(v,encoding='utf8')
            z=copy.deepcopy(s);z['skolary_pwa']['version']=bump(s['skolary_pwa']['version']);z['skolary_pwa']['build']=str(int(s['skolary_pwa']['build'])+1)
            f=render_files(root,s,z)
            page=f['skolary/index.html']
            self.assertEqual(page.count('v'+s['skolary_native']['version']+' Stable · b'+s['skolary_native']['build']),2)
            self.assertEqual(page.count('v'+z['skolary_pwa']['version']+' Stable · b'+z['skolary_pwa']['build']),1)
    def test_reject_rollback(self):
        s=copy.deepcopy(self.old);s['skolary_pwa']['version']='0.0.1'
        with self.assertRaises(ValueError):render_files(SITE,self.old,s)
    def test_reject_asset_mutation(self):
        s=copy.deepcopy(self.old);s['lenslink']['assets'][0]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'same tag'):render_files(SITE,self.old,s)
    def test_fail_closed_on_stale_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'site';shutil.copytree(SITE,root)
            p=root/'index.html';p.write_text(p.read_text(encoding='utf8').replace('class="skolary-version-note"','class="unexpected-version-note"'),encoding='utf8')
            with self.assertRaises(ValueError):render_files(root,self.old,self.next_state())
    def test_unified_without_trailing_newline(self):
        p=''.join(unified('a','b','site/test.html'))
        self.assertEqual(p.count('\\ No newline at end of file'),2)
    def test_generate_patch_from_public_fixture(self):
        n=self.old['skolary_native'];v,b=bump(n['version']),str(int(n['build'])+1)
        nr,ns=fake_release('Skolary','pilot-b'+b,[f'Skolary-v{v}-b{b}-Android-arm64.apk',f'Skolary-v{v}-b{b}-Windows-x64-Setup.exe'])
        l=self.old['lenslink'];lv,av=bump(l['version']),bump(l['android_version'])
        lr,ls=fake_release('LensLink','v'+lv,[f'LensLink-{lv}-x64-setup.exe',f'LensLink-{lv}-windows-x64-portable.zip',f'LensLink-{lv}-source.zip',f'LensLink-{av}-android.apk'])
        lr['published_at']='2027-01-02T10:00:00Z'
        w=self.old['skolary_pwa'];web={'version':bump(w['version']),'build_number':str(int(w['build'])+1)}
        def fetch(url,api=False):
            if url==API+"Skolary/releases?per_page=100&page=1":return b"[]"
            if url==PWA:return json.dumps(web).encode()
            if url==PWA_METADATA:return json.dumps(fake_pwa_metadata(web)).encode()
            if url==PWA_COMMIT_API+"a"*40:
                self.assertFalse(api)
                return json.dumps({"sha":"a"*40}).encode()
            for repo,r,s in [('Skolary',nr,ns),('LensLink',lr,ls)]:
                if url==API+repo+'/releases/latest':return json.dumps(r).encode()
                if url==BASE+repo+'/releases/download/'+r['tag_name']+'/SHA256SUMS.txt':return s
            raise AssertionError('Unexpected URL '+url)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'candidate'
            result=generate(SITE,STATE,out,fetch)
            self.assertTrue(result['changed']);self.assertTrue(result['review_required'])
            self.assertEqual(len(result['files']),6 if (SITE/'en/index.html').exists() else 3)
            patch=(out/'release-update.patch').read_text(encoding='utf8')
            self.assertIn('+++ b/tools/release-state.json',patch)
            self.assertNotIn('+++ b/site/projects/metaclear/index.html',patch)
            self.assertEqual(load_state(STATE),self.old)

    def test_generate_source_only_patch_no_new_state(self):
        old=self.old
        n,w,l=(old[k] for k in META_KEYS)
        # Reconstruct the public response with exact stored asset sizes/digests.
        def public(meta,repo):
            data={"draft":False,"prerelease":False,"tag_name":meta["tag"],
                  "published_at":meta.get("published_at","2026-12-01T21:13:08Z")}
            if meta["tag"].startswith("stable-b"):
                data["name"]=f'Skolary v{meta["version"]} b{meta["build"]} – Stable OTA'
            sums="".join(a["sha256"]+"  "+a["name"]+"\n" for a in meta["assets"]).encode()
            import hashlib
            data["assets"]=[dict(name=a["name"],size=a["size"],digest=a["digest"],
                    state="uploaded",browser_download_url=a["url"]) for a in meta["assets"]]
            data["assets"].append(dict(name="SHA256SUMS.txt",size=len(sums),
                    digest="sha256:"+hashlib.sha256(sums).hexdigest(),state="uploaded",
                    browser_download_url=meta["checksums"]))
            return data,sums
        nr,ns=public(n,"Skolary");lr,ls=public(l,"LensLink")
        web={"version":w["version"],"build_number":w["build"]}
        commit="f"*40
        native_commit=n.get("source_archive","").removeprefix(PWA_ARCHIVE).removesuffix(".zip")
        source=fake_pwa_metadata(web,commit)
        def fetch(url,api=False):
            if url==API+"Skolary/releases?per_page=100&page=1":return b"[]"
            if url==PWA:return json.dumps(web).encode()
            if url==PWA_METADATA:return json.dumps(source).encode()
            if url==NATIVE_TAG_API+n["tag"]:
                self.assertFalse(api)
                return json.dumps({"ref":"refs/tags/"+n["tag"],"object":{"type":"commit","sha":native_commit}}).encode()
            if native_commit and url==PWA_COMMIT_API+native_commit:
                self.assertFalse(api)
                return json.dumps({"sha":native_commit}).encode()
            if url==PWA_COMMIT_API+commit:
                self.assertFalse(api)
                return json.dumps({"sha":commit}).encode()
            for repo,r,s in [("Skolary",nr,ns),("LensLink",lr,ls)]:
                if url==API+repo+"/releases/latest":return json.dumps(r).encode()
                if url==BASE+repo+"/releases/download/"+r["tag_name"]+"/SHA256SUMS.txt":return s
            raise AssertionError("Unexpected URL "+url)
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"candidate"
            original={k:(SITE/k).read_bytes() for k in ("skolary/index.html","en/skolary/index.html")}
            state=STATE.read_bytes()
            result=generate(SITE,STATE,out,fetch)
            self.assertEqual(result,{"changed":True,"files":["en/skolary/index.html","skolary/index.html"],"review_required":True})
            patch=(out/"release-update.patch").read_text(encoding="utf8")
            self.assertIn(PWA_ARCHIVE+commit+".zip",patch)
            self.assertNotIn("+++ b/tools/release-state.json",patch)
            self.assertEqual(STATE.read_bytes(),state)
            self.assertTrue(all((SITE/k).read_bytes()==v for k,v in original.items()))
            self.assertEqual(len(json.loads((out/"release-report.json").read_text(encoding="utf8"))["issues"]),2)
            staging=Path(d)/"site";shutil.copytree(SITE,staging)
            for k,v in render_files(SITE,old,old,pwa_source=source).items():
                (staging/k).write_text(v,encoding="utf8")
            result=generate(staging,STATE,Path(d)/"noop",fetch)
            self.assertFalse(result["changed"])
            self.assertFalse((Path(d)/"noop/release-update.patch").exists())
            import urllib.error
            def unavailable(url,api=False):
                if url==PWA_COMMIT_API+commit:
                    raise urllib.error.HTTPError(url,404,"Not Found",{},None)
                return fetch(url,api)
            invalid=Path(d)/"invalid"
            with self.assertRaises(urllib.error.HTTPError):
                generate(staging,STATE,invalid,unavailable)
            self.assertFalse(invalid.exists())
            p=staging/"en/skolary/index.html"
            p.write_text(p.read_text(encoding="utf8")+
                '<a href="'+PWA_ARCHIVE+'a'*40+'.zip"><span>Other source</span></a>',encoding="utf8")
            ambiguous=Path(d)/"ambiguous"
            with self.assertRaisesRegex(ValueError,"ambiguous"):
                generate(staging,STATE,ambiguous,fetch)
            self.assertFalse(ambiguous.exists())

    def test_source_renderer_rejects_missing_duplicate_or_unsafe_anchor(self):
        s=(SITE/"skolary/index.html").read_text(encoding="utf8")
        m=PWA_SOURCE_LINK.search(s)
        self.assertIsNotNone(m)
        w=self.old["skolary_pwa"]
        source=fake_pwa_metadata({"version":w["version"],"build_number":w["build"]},"f"*40)
        for replacement in ["",m[0]*2,m[0].replace(PWA_ARCHIVE,"https://example.com/"),
                            m[0]+'<a href="'+PWA_ARCHIVE+'a'*40+'.zip">Download</a>',
                            m[0]+'<a href="https://example.com/other"><b>PWA</b> source</a>',
                            '<!--'+m[0]+'-->',m[0].replace('class="text-link"','class="other"')]:
            with self.subTest(replacement=replacement[:60]):
                with self.assertRaises(ValueError):
                    update_pwa_source(s.replace(m[0],replacement),w,w,source)

if __name__=='__main__':unittest.main()
