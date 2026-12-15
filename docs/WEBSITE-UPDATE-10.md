# Update 10 — bilingual website and desktop showcases

Date: 2026-12-14. Base: 7f56105a8fcbd3861c235ab3303e9c9e5ab55479 (09.4 approved visuals + release audit phase 1).

## Scope

- Complete static English route tree, 18 HTML pages per language (including error/notice routes). Direct language switch; canonical and reciprocal hreflang, including x-default. Sitemap: 32 indexable URLs. German legal statements preserved; English legal translations are informational. Screenshots remain authentic, including original UI language. English diagram labels are localized without changing geometry.
- LensLink and MetaClear: original screenshots in the shared monitor frame, three selectable features each, pointer zoom and modal with original image, keyboard navigation, touch/pinch controls, no-JS fallback. Existing screenshot assets preserved. No new application functionality or release claim.
- Skolary: accepted 09.4 showcase remains intact; English counterpart and language navigation added. No application repository changes.
- Release automation: deterministic reviewable patch generation only, with public metadata and read-only workflow. No automatic production mutation.
- Future editorial changes: maintain both corresponding static HTML pages, route pairing, alternate links and sitemap. Run offline contract tests and browser checks before release.

## Validation

Local static QA: 36 HTML pages, zero invalid paths/anchors. Browser QA: 90 render runs, zero reported issues or invalid links, including original Skolary interaction regression. Desktop showcase mouse cases: 30 successful. Fresh isolated Chromium processes: nine successful emulated touch/pinch cases across three products and three viewport classes. Earlier repeated CDP sessions dropped all touch events even on the approved baseline; fresh-process tests resolved the harness issue. Physical touch/device acceptance remains separate.

Release audit + candidate tests: 21 passed; live public release snapshot matched the displayed versions, no changes required. Skolary Android/Windows 1.0.3 b83 and PWA 1.0.4 b84; LensLink Windows 0.1.1 and Android 0.1.0; MetaClear personal version 1.0.0, not publicly distributed.

## Gates

Preview branch first. Production main must remain unchanged until owner visual acceptance. Google Search Console authentication is required to establish actual index coverage; valid sitemap and technical SEO do not establish indexing.
