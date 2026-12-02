---
forge_research: 1
topic: canonical-url-state-and-accessible-instant-selection
title: Canonical URL state and accessible instant selection
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: "Use the browser's existing URL, URLSearchParams, and History implementations. Keep only the resolved preset and finite time as visitor state. Resolve all URL and submitted control inputs through the same small application-specific policy: select the preset first, require a complete decimal/exponent string and finite conversion, apply its default or clamp, then canonicalize negative zero and serialize the resolved number without display rounding. Clone the current URL and set only preset and time, preserving its pathname, fragment, and unrelated query values. Use URLSearchParams.get consistently for first-occurrence input semantics and set to collapse duplicate application keys. Follow the local history policy: replace the current entry during scrubbing and initial recovery, push explicit preset/comparison selections, and restore through the same resolver on popstate. Invoke the render pipeline explicitly after application actions. After Go readiness, compute one scene and publish all outputs from that result. Retain native labeled range and number inputs, direct entry with step='any', and comparison buttons. Keep slider granularity separate from model precision so assigning a fractional instant to the range control cannot round the authoritative state."
sources:
  - title: WHATWG URL Standard
    url: https://url.spec.whatwg.org/
  - title: WHATWG HTML Standard — Navigation and session history APIs
    url: https://html.spec.whatwg.org/multipage/nav-history-apis.html
  - title: WHATWG HTML Standard — Input element
    url: https://html.spec.whatwg.org/multipage/input.html
  - title: W3C WAI-ARIA Authoring Practices — Slider Pattern
    url: https://www.w3.org/WAI/ARIA/apg/patterns/slider/
---

# Canonical URL state and accessible instant selection

Researched by Forge on 2026-12-02 for issue #2 at repository revision `0205c84a43e506f15c3fe5da2de08a434b13e360`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

Orbit Loom must restore the same fictional transit scene from a shared URL, recover invalid inputs consistently, support browser history, and provide exact instant entry alongside a slider. Repository inspection found specifications and research records, but no application implementation, dependency manifests, or tests.

## Chosen approach

Use the browser's existing URL, URLSearchParams, and History implementations. Keep only the resolved preset and finite time as visitor state. Resolve all URL and submitted control inputs through the same small application-specific policy: select the preset first, require a complete decimal/exponent string and finite conversion, apply its default or clamp, then canonicalize negative zero and serialize the resolved number without display rounding. Clone the current URL and set only preset and time, preserving its pathname, fragment, and unrelated query values. Use URLSearchParams.get consistently for first-occurrence input semantics and set to collapse duplicate application keys. Follow the local history policy: replace the current entry during scrubbing and initial recovery, push explicit preset/comparison selections, and restore through the same resolver on popstate. Invoke the render pipeline explicitly after application actions. After Go readiness, compute one scene and publish all outputs from that result. Retain native labeled range and number inputs, direct entry with step='any', and comparison buttons. Keep slider granularity separate from model precision so assigning a fractional instant to the range control cannot round the authoritative state.

## Why it fits

This retains the local proposal while using established platform implementations for URL encoding and history rather than adding a router or query parser. The job reports an empty techStack, and the checkout has no installed framework or dependency versions to match. The opened WHATWG living standards therefore apply directly to the intended browser interface. HTML distinguishes coarse range selection from numeric entry, and W3C documents touch-assistive-technology risks for sliders. The application-specific recovery rules remain engineering policy derived from the local specification.

## Constraints

- Use a static TypeScript interface with the existing specified Go WebAssembly computation boundary.
- Resolve the preset before applying its time default and inclusive bounds.
- Unknown presets select Ember Reach; missing or malformed times select the resolved preset's default; finite out-of-range numbers clamp.
- Preserve fractional instants, unrelated query parameters, the fragment, and the application's relative hosting path.
- Update scene, planet states, light, controls, and shareable state through one resolved state.
- Provide labeled keyboard-operable controls and direct instant entry without requiring slider gestures.
- Require no account, tracking, private data, or paid service.
- Research only: no files changed, commands run, packages installed, examples executed, credentials requested, or work delegated.

## Local reuse

- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/design.md:One resolved state and fixed fixtures — reuse the proposed Preset, ResolvedState, resolveState, canonicalSearch, native controls, and history policy; these are design contracts, not implemented symbols.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/specs/transit-exhibit/spec.md:REQ-002, REQ-003, REQ-006, REQ-007, REQ-008 — defines exact input, synchronized outputs, preset recovery, history, narrow-layout, and reduced-motion behavior.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/tasks.md:1.1, 1.3, 2.1, 2.2, 2.3 — identifies the proposed state implementation and focused state/browser verification.
- docs/research/deterministic-stellar-disk-coverage-in-go-webassembly.md:Chosen approach — retain the separately researched geometry decision and single Go-owned scene result.
- docs/research/deterministic-archives-and-verified-atomic-release.md:Chosen approach — retain the separate release architecture without introducing a second delivery design.

## Trade-offs

- URL parsing and serialization require work proportional to URL length; preset lookup, validation, and clamping are small bounded operations for two presets. Geometry cost remains governed by the existing research record.
- Native APIs add no package, runtime service, subscription cost, or distributed third-party implementation code. Browser vendors maintain their implementations; the project maintains its recovery policy and tests.
- URLSearchParams may normalize unrelated query encoding while preserving decoded values. Preserve unrelated parameter values and the fragment; do not promise byte-identical query spelling.
- A literal plus in a query decodes as a space. Signed values and positive exponent signs must be encoded through URLSearchParams, such as time=1e%2B0.
- Native number controls sanitize invalid input, while range controls enforce their own bounds and step rounding. Neither control should become the authoritative parser or persistence store.
- The standards establish API semantics, not correctness of the proposed application. Browser interoperability, accessibility, and exact state restoration require implementation verification.

## Rejected alternatives

- Implement query splitting, percent decoding, and serialization manually. — The URL Standard already defines these operations, including repeated keys and plus decoding. Custom infrastructure would add maintenance and edge cases without serving a requirement.
- Use the range input's sanitized value as authoritative state and rely on the slider for instant selection. — HTML requires range step rounding, which can discard an exact instant such as 0.125. Slider-only operation also conflicts with the direct-entry criterion and the documented touch-assistive-technology concern.

## Verification implications

- Add expected, boundary, and malformed-input tests through the proposed state resolver: both presets, fractional instants, exact bounds, finite out-of-range values, unknown presets, missing/blank time, partial numbers, NaN, infinity, and overflow.
- Test canonicalization idempotence: resolving the serialized resolved state reproduces the same preset and numeric time. Cover negative zero and duplicate application parameters.
- Test encoded signs and exponent notation. Under strict full-string validation, time=1e%2B0 resolves to 1, whereas time=1e+0 decodes to an invalid string and uses the selected default.
- Verify unrelated query values, repeated unrelated keys, fragment, and /exhibit/orbit/ survive canonicalization. Test semantic preservation rather than original query byte spelling.
- In real browsers, enter 0.125 and confirm scene, direct field, instant text, and URL retain it after rendering the stepped slider. Test empty and browser-sanitized malformed entry through the direct-entry submission path.
- Exercise comparison and preset selections, Back/Forward, reload, and copied URLs in fresh tabs; compare positions, both crossing states, and relative light together.
- Test keyboard, pointer, touch, visible focus, 360-pixel layout, and reduced motion. Touch emulation alone does not establish compatibility with touch assistive technology.
- Retain the specified real-Wasm and explicit loading-failure checks. A successful documentation retrieval proves neither implementation correctness nor test PASS.

## Evidence

- WHATWG URL Standard — <https://url.spec.whatwg.org/> — retrieved 2026-12-02 — version Living Standard; opened page last updated 19 November 2026 — supports: Defines URL parsing, query serialization, first-occurrence get semantics, duplicate-collapsing set semantics, and plus-to-space decoding. These directly support Orbit Loom's shared-state encoding and deterministic repeated-parameter policy.
- WHATWG HTML Standard — Navigation and session history APIs — <https://html.spec.whatwg.org/multipage/nav-history-apis.html> — retrieved 2026-12-02 — version Living Standard; opened page last updated 2 December 2026 — supports: Defines pushState as adding a history entry and replaceState as updating the active entry, including URL-rewrite restrictions and history event interfaces. This supports the proposed distinction between comparison selections and slider scrubbing.
- WHATWG HTML Standard — Input element — <https://html.spec.whatwg.org/multipage/input.html> — retrieved 2026-12-02 — version Living Standard; opened page last updated 2 December 2026 — supports: Defines invalid-number sanitization, numeric step behavior, range bounds and mandatory step rounding, and step='any'. This supports separate exact entry and coarse selection while retaining model precision outside the range control.
- W3C WAI-ARIA Authoring Practices — Slider Pattern — <https://www.w3.org/WAI/ARIA/apg/patterns/slider/> — retrieved 2026-12-02 — supports: Documents slider keyboard interactions, accessible naming and values, and possible difficulty for touch assistive technology users. It supports retaining direct instant entry and testing actual assistive technology; it does not certify the proposed interface.

## Limitations

- Ready covers this visitor-state decision. Geometry accuracy, release security, native Temper/Rivet validation, and deployment remain separate implementation obligations.
- No Context7 tool was available. Public search and direct URL retrieval supplied four supporting documents; no ninth document was opened.
- Candidate toolchain versions named in the local design were not verified or selected by this investigation.
- Browser behavior, performance, assistive-technology compatibility, builds, and tests were not executed.
- The first-occurrence duplicate policy is a recommended deterministic interpretation of previously unspecified duplicate inputs, not an existing acceptance assertion.
- No file was written because the session is read-only. Persist this decision with its exact sources and date 2026-12-02 under docs/research/canonical-url-state-and-accessible-instant-selection.md during authorized implementation.
