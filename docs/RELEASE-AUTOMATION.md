# Public release integration — phase 1

2026-12-14. Website baseline Update 09.4, commit `f5ed5746d57e85d315c7b48d9d10500dc07e3948`. Owner reported successful practical validation on S25 Ultra, Z Fold6 inner and outer displays, PC and Tab S10 Ultra. No additional device validation is outstanding for 09.4 within the reported scope. Exact individual gestures were not separately logged by the owner.

## Read-only release contract

`python tools/release_audit.py` compares the latest published stable releases from the public Skolary and LensLink GitHub repositories with actual website versions and download links. Skolary PWA is checked independently via its production version endpoint. LensLink's Android companion version is independent of its Windows version. The script checks required asset names, release state, tag/version consistency and the SHA-256 manifest against the GitHub asset digests. It does not re-download every binary or establish publisher signatures. MetaClear remains personal/private; no private repository or release feed is polled, and no new public download is inferred. Unknown metadata, missing checksums, ambiguity, network errors or drift fail closed. Output contains only public release metadata and issues. Exit 0 = match, 1 = drift, 2 = data/error gate.

The scheduled Actions workflow is read-only, with a manual dispatch option. It never writes source, pushes releases or deploys content. No additional secrets or external infrastructure required. The actual Actions run must be verified before treating the schedule as operational. A future phase can render deterministic changes to version-specific fields using an explicit public release contract and isolated candidate branch. Do not blanket-replace version numbers in prose, changelogs, historical validation or legal text. Gate publication on the website regression and production readback, retaining platform-specific versions and license/distribution policies. Automated production mutations are not enabled in phase 1.

## Evidence

ShadeROG: 12 synthetic tests passed (independent platform versions, missing/duplicate assets, unsafe URL, invalid checksums/digests, draft/prerelease, malformed PWA version, drift). Live audit against 09.4: zero issues, Skolary native 1.0.3 b83, PWA 1.0.4 b84; LensLink Windows 0.1.1, Android companion 0.1.0. MetaClear public presentation remains v1.0.0 personal version; no public release. Public repository homepage URLs for Skolary, LensLink and website already correctly configured. No site/ files are changed by this phase.

## Further work

- English: parallel static /en/ URLs, self-canonical, reciprocal hreflang, language switch with direct links, original German routes retained. Translate actual content and interactive UI, including metadata and accessible labels; keep legal originals authoritative and explicitly label any translations. Check all locale routes and links, screenshot context and design before release.
- LensLink/MetaClear: approved 09.4 interaction concept, but project-specific desktop-window presentation; original full images already available. Prepare isolated visual candidate, preserve all detailed text, links and licensing. Owner visual acceptance remains separate.
- Search Console: live sitemap 200 application/xml, 16 entries, robots permits crawl. Google account access needed to confirm actual index/sitemap processing; do not treat HTTP success as indexing.

## Phase 2 — reviewable update candidates

The daily/manual workflow uses a read-only token and a single cached public release evidence snapshot. It validates stored metadata ownership, platform-specific versions, build numbers, dates, sizes, hashes and release URLs. It creates a reviewable patch for both languages, plus updated release-state.json and JSON evidence, only when public releases change. No-op runs leave source files untouched. An unknown release contract, same-tag asset replacement, rollback or unexpected managed field stops the job. No private repository, deployment credential, automatic commit, merge or deployment is involved.

Run: python tools/release_candidate.py --output <new-directory>. Review the patch and apply it in an isolated branch; repeat browser regression and publication checks before merging. Historical descriptions, screenshots, legal statements and documentation require intentional editorial updates. MetaClear remains excluded from release discovery. The workflow retains patches for seven days. No remote workflow success is assumed before evidence is available.

## Maintenance — corresponding PWA source (A-05 follow-up, 2026-12-15)

Skolary's public `docs/pwa-release.json` is the authoritative source record. The audit checks its live version/build association, published status, full commit SHA and exact commit-pinned public ZIP URL. Both DE/EN product pages must contain exactly one managed PWA source anchor with the corresponding URL and build label. A changed source commit at the same version/build is website drift, not a new binary release. Invalid or inconsistent metadata stops the workflow.

The existing candidate generator uses one cached public snapshot and produces a reviewable patch for the two localized anchors (or the affected locale) without writing the source files. A source-only revision does not change `release-state.json`; the previous URL is read from the website itself. A future PWA build change also updates the managed anchor's build label. Unexpected, missing or ambiguous anchor markup stops patch generation; it is not guessed or globally replaced. Native source links, binary release digests, app deployment, licensing and all design assets remain unchanged. No new workflow, infrastructure, automatic commit, merge or publication. Native source provenance beyond the existing checks is outside this PWA-specific maintenance task.

Initial live evidence: PWA 1.0.4 b84 unchanged; A-05 source `d17afc34673b73837e2b2f409f705a20a3017ee4` replaces `76e580bc373d9378e743592e33f252ce24b9ab96` in the DE/EN website links. The actual source ref was independently verified against public GitHub. Source archive contents and legal compliance are not re-certified by this link audit. Production is gated on explicit owner approval.

## Maintenance — Sourcery review findings (2026-12-16)

PR #2 review comments 4936839426 and 4936848853. The audit now resolves the exact source SHA via the public, anonymous GitHub Git commit API for Skolary; missing, inaccessible, mismatched or unavailable commits fail the audit and candidate generation. No access token is sent to this additional endpoint; the existing cached evidence snapshot avoids redundant requests per generation. This verifies public commit resolution, not the contents or completeness of the ZIP archive.

Semantic HTML anchor discovery precedes the existing exact edit contract. It inspects decoded hrefs, visible/nested labels and accessible/title/alt labels for PWA source links, including Skolary archive/commit/tree URLs and PWA source refs; explicit native platform archive links remain distinct. Missing, differently formatted or ambiguous anchors fail closed; an exact-looking link inside a comment does not count. The renderer edits only a single canonical managed anchor and never guesses at other markup. Arbitrary unrelated URLs with no source/platform indicators are outside this semantic contract. No site content or release-state.json changed. Regression coverage includes non-resolving and mismatched commits, public API failures, same-build source revision, differently formatted duplicates, conflicting links, comment-only anchors and no patch on ambiguity.

### Separate Worker Preview diagnosis

Worker Build aa1b547f-b6d4-4eb2-9414-214fe5f04f9a, 2026-12-15 21:00:46–21:01:28 UTC, branch maintenance/pwa-source-audit, commit f9ee01a7388c458b162d12149e69e512eb216487, outcome fail. Cloudflare Workers Builds invoked npx wrangler preview with Wrangler 4.173.1. The log explicitly reports the missing previews block in wrangler.jsonc; the configuration has preview_urls:false and no previews block. This is separate from the canonical Cloudflare Pages project jstudios, whose production deployment 62fb147c-e263-4c7b-95df-8019f89142ba on de3182745b210f62aeeff8e6c428a716a892e164 was independently confirmed successful. The failed Worker preview is not a Pages production failure. No Worker trigger, Wrangler configuration, Pages allowlist, deployment or infrastructure modification is warranted for this scoped audit maintenance; no retry or paid service initiated. A future requirement for Workers Previews would need a separate explicit decision.

Local regression: 32/32 tests passed, live candidate generator zero issues, no patch. Production approval remains required.
