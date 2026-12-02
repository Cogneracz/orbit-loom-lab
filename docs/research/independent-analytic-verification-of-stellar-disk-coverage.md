---
forge_research: 1
topic: independent-analytic-verification-of-stellar-disk-coverage
title: Independent analytic verification of stellar disk coverage
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: Retain the existing Go production implementation and extend its tests with independent analytic expectations for genuine three-disk intersections. Express covered area as area(star intersect planet 1) plus area(star intersect planet 2) minus area(star intersect planet 1 intersect planet 2), considering foreground planets only. Use analytically solvable configurations first; consult the published boundary-integral method and maintainer implementations as references without copying their code or adding them to the visitor runtime. Do not treat agreement with a higher-resolution copy of the production integration as independent verification.
sources:
  - title: "Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star"
    url: https://arxiv.org/pdf/2207.06024
  - title: Reuleaux maintainer repository
    url: https://github.com/hippke/reuleaux
  - title: Gefera maintainer repository
    url: https://github.com/tagordon/gefera
  - title: "Go Wiki: WebAssembly"
    url: https://go.dev/wiki/WebAssembly
---

# Independent analytic verification of stellar disk coverage

Researched by Forge on 2026-12-02 for issue #2 at repository revision `59f026e44c4ab2be90718951d09d70cf7ef88529`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

The checkout already implements Orbit Loom. Its Go kernel calculates clipped foreground-disk union coverage, but the inspected tests lack a fixture where both planets overlap each other and their shared overlap is clipped by the star. Existing circle-lens tests alone do not establish the required accuracy for that configuration.

## Chosen approach

Retain the existing Go production implementation and extend its tests with independent analytic expectations for genuine three-disk intersections. Express covered area as area(star intersect planet 1) plus area(star intersect planet 2) minus area(star intersect planet 1 intersect planet 2), considering foreground planets only. Use analytically solvable configurations first; consult the published boundary-integral method and maintainer implementations as references without copying their code or adding them to the visitor runtime. Do not treat agreement with a higher-resolution copy of the production integration as independent verification.

## Why it fits

This directly addresses the missing coverage case in the inspected implementation without changing its TypeScript interface, Go bridge or deployment architecture. Gordon and Agol address exactly two mutually overlapping occulting bodies. Reuleaux supplies a relevant three-disk reference implementation, but its documented Python/NumPy interface does not directly fit the required standard Go browser kernel. Research supports this verification strategy; it does not establish that the current sample count meets the tolerance throughout the admitted input domain.

## Constraints

- REQ-005 requires uniform-light coverage within 0.001 percentage point, counting overlapping foreground coverage once.
- REQ-003 requires positions, crossing states and light from one deterministic result.
- REQ-009 requires actual standard Go WebAssembly execution with explicit failure.
- Observed pins are Go 1.26.4, Node 24.18.0, TypeScript 5.9.3, Vite 7.3.8 and Playwright 1.65.2; installed versions were not verified.
- Preserve relative hosting, accessible interaction and the account-free static visitor experience.
- Research only: no files changed, commands run, examples executed, packages installed or work delegated.

## Local reuse

- wasm/transit.go:Compute — existing 65,536-strip integration clips both foreground intervals to the star and subtracts their shared interval.
- wasm/transit.go:DecodeRequest — existing required-field, numeric-bound and two-orbit validation.
- wasm/`transit_test`.go:TestUnionFixturesAgainstAnalyticArea — extend the existing independent circle-lens fixtures.
- wasm/`bridge_js`.go:main — existing JSON callback and readiness handshake.
- src/transit.ts:loadTransit — existing real-Wasm loader and scene validation.
- scripts/build-wasm.mjs — pins Go and copies runtime support from the same compiler installation.
- tests/wasm.test.ts — exercises compiled Wasm and recovery after invalid requests.
- docs/research/deterministic-stellar-disk-coverage-in-go-webassembly.md:Verification implications — already recommends independently formulated three-disk checks.

## Trade-offs

- Production remains dependency-free beyond Go's standard library, with fixed O(N) work and O(1) auxiliary space for two planets.
- Independent expected values improve fault detection but cover selected geometries rather than proving a global numerical error bound.
- The project retains responsibility for numerical accuracy and synchronous computation latency; representative mobile performance remains unmeasured.
- Reuleaux documents GPL-3.0, Python/NumPy requirements and optional Numba acceleration. Its fetched repository does not establish a stable v1 release or significant adoption.
- Gefera documents GPL-3.0 and exposes Python usage with Fortran sources. Adoption would add toolchain, maintenance and licensing considerations.
- No paid service is required. Maintainer benchmark claims were not reproduced and cannot predict Go/Wasm performance.

## Rejected alternatives

- Adopt or port Gefera as the production kernel — Its Python/Fortran integration and broader scientific model exceed the existing standard Go implementation. The retrieved material does not establish a suitable stable Go/Wasm dependency.
- Replace production integration with Reuleaux's analytic boundary walk — It is relevant as an independent reference, but the documented implementation requires Python/NumPy. A Go port would introduce a new algorithm and verification burden without an observed production accuracy or performance failure.
- Validate only by increasing the midpoint sample count — A reference using the same clipping and integration construction can reproduce the same defects and leaves geometric assumptions independently unchecked.

## Verification implications

- Add a derived analytic fixture at time 1 with orbits {axis:2, period:12, epoch:0, impact:0, radius:1} and {axis:1, period:12, epoch:0, impact:1, radius:1}. Their projected centers and the star form an equilateral triangle of side 1, with both planets foreground. Inclusion-exclusion gives expected relative light 100\*(1/6 + sqrt(3)/(2\*pi)); require error at most 0.001 percentage point. This expectation is a mathematical derivation, not an executed result.
- Retain expected-use, edge and error coverage: ordinary crossing; containment, tangency and grazing configurations; malformed or missing bridge fields followed by a valid request.
- Check planet-order symmetry, repeatability, finite bounded light and exactly 100 at geometrically clear instants.
- Include independently justified cases for shared overlap clipped by the stellar limb, empty triple intersection despite pairwise intersections, and near-degenerate boundaries.
- After any authorized changes, run the impacted Go geometry tests and compiled-Wasm integration tests. Browser checks must still establish synchronized outputs, relative asset loading and explicit initialization failure.
- Do not mark REQ-005 complete from source retrieval or existing test declarations; neither establishes a test PASS.

## Evidence

- Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star — <https://arxiv.org/pdf/2207.06024> — retrieved 2026-12-02 — version arXiv:2207.06024v1, July 2022 — supports: Develops a Green's-theorem boundary-integral treatment for two mutually overlapping occulting bodies, including 16 geometric configurations. It supports an independent geometric reference, not the accuracy of Orbit Loom's midpoint count.
- Reuleaux maintainer repository — <https://github.com/hippke/reuleaux> — retrieved 2026-12-02 — supports: Documents three-disk overlap through a directed boundary walk and Green's theorem, Python/NumPy requirements, GPL-3.0 licensing and an independent-quadrature self-test. Its accuracy and speed figures are maintainer reports.
- Gefera maintainer repository — <https://github.com/tagordon/gefera> — retrieved 2026-12-02 — supports: Documents mutual-transit dynamics and photometry through a Python interface, contains Fortran sources and identifies GPL-3.0 licensing. These integration requirements differ from the existing standard Go browser kernel.
- Go Wiki: WebAssembly — <https://go.dev/wiki/WebAssembly> — retrieved 2026-12-02 — version Unversioned official guidance; distinguishes support-file locations before Go 1.24 — supports: Documents js/wasm compilation, browser execution using Go runtime imports, Node execution and matching compiler/runtime support versions. This supports retaining the existing build and integration boundary.

## Limitations

- The exact Go 1.26.4 syscall/js documentation fetch failed. General official guidance and local pins do not establish patch-specific API compatibility.
- Recent-paper PDF fetches failed; search snippets from those pages are excluded from supporting evidence.
- Context7 was unavailable and the documentation catalogs were empty; public web retrieval supplied supporting documents.
- The agent-reach skill file was outside the available linked-worktree read interface and could not be read.
- No correctness, performance, build reproducibility or delivery gate was executed. This focused decision does not reassess release security.
- Prepared on 2026-12-02. The authorized follow-up should persist this decision under docs/research/independent-analytic-verification-of-stellar-disk-coverage.md; this read-only session wrote no file.
