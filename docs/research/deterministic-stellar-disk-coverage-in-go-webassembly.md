---
forge_research: 1
topic: deterministic-stellar-disk-coverage-in-go-webassembly
title: Deterministic stellar disk coverage in Go WebAssembly
status: active
researched_at: 2026-12-02
issue: 2
job: oR-Tt47BwN3c
chosen_approach: Retain the local design’s bounded, serial Go computation using standard-library math and JSON support. For each validated orbit, calculate angle = 2π(time − epoch)/period, x = axis·sin(angle), y = impact·cos(angle), and z = axis·cos(angle). Determine crossing independently from numerical integration using z > 0 and hypot(x,y) < 1 + radius. For coverage, use 65,536 equally spaced midpoint samples across the unit star. At each sample, clip each foreground planet’s vertical interval to the star’s vertical interval, then compute the two clipped intervals’ union length. Integrate in fixed order and calculate light = clamp(100·(1 − area/π), 0, 100), rounded as specified locally. Return exactly 100 when neither planet crosses. Keep one Go-owned scene result and the proposed JSON bridge; do not introduce a second geometry implementation. Compile for js/wasm and distribute wasm_exec.js from the same compiler installation. This is an engineering synthesis supported by established overlap modelling and quadrature APIs, not a published accuracy guarantee for this sample count.
sources:
  - title: "Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star"
    url: https://arxiv.org/pdf/2207.06024
  - title: Gefera maintainer repository
    url: https://github.com/tagordon/gefera
  - title: Gonum integrate/quad package documentation
    url: https://pkg.go.dev/gonum.org/v1/gonum/integrate/quad
  - title: "Go Wiki: WebAssembly"
    url: https://go.dev/wiki/WebAssembly
---

# Deterministic stellar disk coverage in Go WebAssembly

Researched by Forge on 2026-12-02 for issue #2 at repository revision `30a4f4e0d8df0521f9cdebffeda2be513e555693`. Status: active. Reuse this decision instead of researching the topic again; mark it `status: superseded` when its scope no longer applies. Research does not establish implementation, test, acceptance or deployment success.

## Problem

Orbit Loom must compute two planets’ projected positions, crossing states and remaining relative light through real WebAssembly. Covered stellar area must count overlapping foreground planets only once. Repository inspection found specifications and a proposed implementation design, but no application code, dependency manifests or tests.

## Chosen approach

Retain the local design’s bounded, serial Go computation using standard-library math and JSON support. For each validated orbit, calculate angle = 2π(time − epoch)/period, x = axis·sin(angle), y = impact·cos(angle), and z = axis·cos(angle). Determine crossing independently from numerical integration using z \> 0 and hypot(x,y) \< 1 + radius. For coverage, use 65,536 equally spaced midpoint samples across the unit star. At each sample, clip each foreground planet’s vertical interval to the star’s vertical interval, then compute the two clipped intervals’ union length. Integrate in fixed order and calculate light = clamp(100·(1 − area/π), 0, 100), rounded as specified locally. Return exactly 100 when neither planet crosses. Keep one Go-owned scene result and the proposed JSON bridge; do not introduce a second geometry implementation. Compile for js/wasm and distribute `wasm_exec`.js from the same compiler installation. This is an engineering synthesis supported by established overlap modelling and quadrature APIs, not a published accuracy guarantee for this sample count.

## Why it fits

The original mutual-transit paper directly addresses two overlapping occulting bodies, including a uniform-emission term matching this exhibit’s area-based light rule. Its analytic solution and Gefera implementation are broader than the fictional model. Gonum demonstrates an available Go quadrature library, but does not supply the required foreground filtering or disk-union integrand. The official Go documentation supports browser execution and matching runtime assets. Together these sources support retaining the scoped local design while making numerical accuracy and responsiveness explicit implementation tests.

## Constraints

- Use a static TypeScript interface and the locally specified standard Go js/wasm kernel.
- Compute positions, states and light from the same resolved preset and instant without randomness or elapsed-time input.
- A crossing requires positive foreground depth and positive projected overlap; external tangency is clear.
- Measure uniform stellar area covered by the foreground disk union, clipped to the stellar disk.
- The local specification requires light error within 0.001 percentage point and exactly 100% at clear instants.
- Preserve two documented presets, URL recovery, accessible controls, reduced motion and relative-path asset loading.
- Require no account, tracking, private data or paid service.
- Do not add unrelated dependencies; keep files within 500 lines and cover new functionality with expected, edge and error tests.
- Research only: no files changed, commands run, packages installed, examples executed or work delegated.

## Local reuse

- openspec/project.md:Project constraints and Verification — establishes TypeScript/WebAssembly, relative hosting, accessibility and reproducible verification requirements.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/design.md:One resolved state and fixed fixtures — reuse the documented Ember Reach and Veil Harbor parameters and canonical-state contract; these are specifications, not implemented symbols.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/design.md:Go geometry and the narrow bridge — retains the proposed Compute(Request), clipped interval union, fixed sample count and JSON bridge.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/specs/transit-exhibit/spec.md:REQ-003, REQ-005, REQ-009 and REQ-010 — supplies synchronized-output, coverage-tolerance, real-Wasm and relative-hosting acceptance contracts.
- openspec/changes/issue-2-orbit-loom-inspect-and-share-fictional/tasks.md:1.2 and 1.3 — identifies the proposed kernel, bridge and focused verification work.
- docs/research/deterministic-archives-and-verified-atomic-release.md:Chosen approach — preserve the separate release decision; it explicitly leaves transit geometry unvalidated.

## Trade-offs

- The chosen integration costs O(N) time and O(1) auxiliary space for exactly two disks, with N fixed at 65,536. Clear scenes avoid integration.
- Fixed sample order avoids a concurrency strategy and gives repeatable work. Synchronous execution still needs mobile timing checks; bounded work alone does not establish responsive interaction.
- The project owns clipping and numerical verification. Neither the paper nor Gonum certifies the chosen midpoint count against the local tolerance.
- Gefera is documented as GPL-3.0 and exposes a Python interface with Fortran sources. Adopting or porting it would add integration and licensing work. Its fetched page does not establish recent maintenance or a stable v1 release.
- The fetched Gonum documentation identifies BSD-3-Clause licensing and version v0.17.0, while warning that it is not the latest module version. Its generic integration API would leave the application-specific geometry unchanged.
- No paid runtime service or additional scientific dependency is needed. Retain the required notices for the distributed Go support script and verify its license during packaging.
- The paper’s 16 analytic overlap cases offer a more exact alternative, but implementing that decision tree adds geometry branches beyond the planned interval-union approach.

## Rejected alternatives

- Adopt Gefera or port its analytic mutual-transit implementation — It solves the relevant overlap problem, but its documented Python interface and Fortran sources do not fit the specified standard Go browser kernel directly. Limb darkening, derivatives and inference features exceed the exhibit’s needs. A port would require separate correctness and GPL-3.0 distribution review.
- Use Gonum integrate/quad.Fixed for the coverage integral — The documented API provides fixed quadrature with serial evaluation available, but still requires custom stellar clipping and interval union. It adds a pre-v1 dependency without removing the main geometry responsibility or establishing the required error bound. Reconsider if measured accuracy or performance shows a concrete benefit.
- Add the planets’ independently calculated blocked-light fractions — This violates the overlap rule. Two identical foreground disks of radius 0.2 centered on the unit star must leave 96% light; independently subtracting both disks would incorrectly leave 92%.

## Verification implications

- Test expected, edge and error behavior through the proposed Compute interface: ordinary crossing; tangency, containment and partial overlap; and invalid or missing orbit fields.
- Use independent analytic references for a centered disk, identical disks, contained disks, disjoint disks, partial planet overlap wholly inside the star and partial star overlap. Two identical centered radius-0.2 disks must produce 96% within 0.001 percentage point.
- Test genuine three-disk intersections against an independently formulated reference, such as uniform boundary integration. Increasing the production midpoint count alone is insufficient independent evidence.
- Exercise grazing intersections, sample-grid offsets, very small disks, large covering disks and the documented numeric bounds. Check error within tolerance, finite output in \[0,100\], planet-order symmetry and repeatability.
- Validate both presets’ advertised crossing and clear instants before publishing. Geometrically clear scenes must return exactly 100, independently of display rounding.
- Run the actual compiled Wasm with its matching support script. Verify crossing, clear and malformed requests, followed by a valid request proving that an error did not terminate the kernel.
- Verify synchronized scene, states, light and URL after fractional input, preset changes, history navigation and fresh-tab restoration.
- Serve the built site under /exhibit/orbit/ and verify actual browser computation, application-relative assets, correct Wasm MIME type and visible initialization failure.
- Measure repeated slider calculations on representative mobile hardware. Check keyboard, touch, direct entry, 360-pixel layout and reduced motion.
- During implementation, run tests impacted by changed paths before submitting the patch. No verification result or acceptance PASS is established by this research.

## Evidence

- Gordon and Agol: Analytic Light Curve for Mutual Transits of Two Bodies Across a Limb-darkened Star — <https://arxiv.org/pdf/2207.06024> — retrieved 2026-12-02 — version arXiv:2207.06024v1, July 2022 — supports: Develops analytic coverage for two mutually overlapping occulting bodies, including uniform emission, and enumerates 16 overlap configurations. This directly supports the exhibit’s combined-coverage model, but does not validate its proposed midpoint quadrature.
- Gefera maintainer repository — <https://github.com/tagordon/gefera> — retrieved 2026-12-02 — supports: Documents a Python interface for mutual-transit dynamics and photometry, contains Fortran sources, and identifies GPL-3.0 licensing. It is an existing relevant implementation, but the fetched material does not demonstrate a direct standard-Go js/wasm integration.
- Gonum integrate/quad package documentation — <https://pkg.go.dev/gonum.org/v1/gonum/integrate/quad> — retrieved 2026-12-02 — version v0.17.0 as rendered; page warns it is not the latest module version — supports: Documents fixed-point numerical integration, quadrature-rule interfaces and serial evaluation when concurrent \<= 0. The rendered package identifies BSD-3-Clause licensing and v0.17.0; it supplies integration machinery rather than stellar disk-union geometry.
- Go Wiki: WebAssembly — <https://go.dev/wiki/WebAssembly> — retrieved 2026-12-02 — version Unversioned official guidance; distinguishes support-file paths before and after Go 1.24 — supports: Documents GOOS=js GOARCH=wasm, browser instantiation with Go.importObject, Node-based execution and the compiler/support-script version matching requirement. This supports Orbit Loom’s real browser-Wasm boundary and integration tests.

## Limitations

- The detected techStack is empty. The local design names candidate toolchain versions, but no installed runtime or dependency pin was established.
- An exact Go 1.26.4 syscall/js documentation fetch failed. The successful official Go wiki retrieval supports the general architecture, not patch-specific API verification.
- Context7 and a documentation catalog were unavailable. Four supporting documents were successfully opened through direct public URLs.
- The search did not establish a suitable stable, actively maintained Go transit library; this is a bounded assessment of the inspected candidates, not an exhaustive absence claim.
- Accuracy across the admitted numeric domain, cross-browser reproduction, download size and mobile latency remain unmeasured.
- This decision covers transit computation and its Wasm boundary. It does not replace the separate release research or establish implementation correctness.
- No research file was written because the session is read-only. Persist this decision with its exact sources and date 2026-12-02 under docs/research/deterministic-stellar-disk-coverage-in-go-webassembly.md during authorized implementation.
