# Skolary Stable website refresh — 2026-12-14

Public source of truth: [Skolary public snapshot 29415bccc894](https://github.com/byJStudios/Skolary/tree/29415bccc8949de2634ee07babaa8501eb2b2889); [native release b83](https://github.com/byJStudios/Skolary/releases/tag/pilot-b83); [live PWA version](https://skolary-jstudios.pages.dev/private-preview/version.json). Native downloads remain 1.0.3+83; web reports 1.0.4+84. Do not select archive prereleases by release date.

## Scope

- Retain the four existing product sections, network illustration, grade icon, process cards, local-storage illustration and Classic link. Refresh the device presentation using original published showcase media; add function-specific detail images, download cards and verified release/feature information. Home concept mockup replaced with the original phone showcase.
- All eight original PNGs and their matching WebP previews are vendored unchanged from `docs/media/` at the pinned public commit. They use the separate showcase environment. No private school records, reconstructed UI or remote image embedding. Click targets are original full-resolution local files. The S25 overview is reused only for the homepage summary and the device gallery; all eight images represent different views.
- The version-neutral social share graphic and existing conceptual SVGs remain; the OneDrive diagram label is updated to bidirectional. No published sync/settings or signature-portal-specific screenshot is available in this public media set. Preserve the conceptual sync illustration and link the actual portal instead of fabricating screenshots.
- The old legal website copies are replaced with a semantic HTML mirror of the currently published official terms/privacy bundle, verified against the live canonical legal pages. The wording and original document dates are retained, including historical beta terminology in those texts; the website does not revise the legally operative documents. Product status is separately current.
- Other projects' product pages, shared branding, motion and CSS are unchanged. Only Skolary-scoped CSS added. No changes to application source, deployment, access policy, release artifacts or license.

## Verification

- Published PWA version endpoint returned 1.0.4/84; PWA and signature entry returned HTTP 200. Native release manual APK and EXE returned HTTP 206 with expected lengths; SHA256SUMS retrieved.
- Native license is GPL-3.0-only with the published additional terms and third-party notices. Service admission is separate. Seven languages match public application source. Restore is browser-only per the source's backup panel. No unsupported experimental integrations advertised.
- Browser, local integrity, external-link and production checks must be completed against the website candidate before publication.
