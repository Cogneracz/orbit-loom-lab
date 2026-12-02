## Purpose

Let visitors inspect, compare and share deterministic fictional planetary transits in an accessible static exhibit using a real Go WebAssembly calculation.

## ADDED Requirements

### Requirement: REQ-001 — Paused identified exhibit
WHEN a visitor opens the exhibit, the site SHALL present a paused scene identifying the selected system, instant and both named planets with text crossing states and a non-color legend.
Covers: AC-001, AC-002

#### Scenario: Opening view names the paused scene
- **GIVEN** the default Ember Reach preset at instant 0
- **WHEN** the visitor opens the bundled exhibit
- **THEN** Orbit Loom, Paused, Ember Reach, instant 0, Luma and Neri are visible with one crossing/clear state for each planet and stripe/dot legend markers
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-002 — Direct and accessible instant selection
WHEN a visitor operates an instant control, the site SHALL accept pointer, touch, keyboard and direct numeric entry through explicitly labeled controls with visible keyboard focus.
Covers: AC-003, AC-011

#### Scenario: Keyboard entry selects an exact instant
- **GIVEN** the ready Ember Reach exhibit and a keyboard-only visitor
- **WHEN** the visitor tabs to the direct instant field, enters 0.125 and submits with Enter
- **THEN** the selected instant and URL show 0.125, controls have visible focus, and focus remains at the submitted control
EVIDENCE acceptance-test: tests/app.test.ts

#### Scenario: Pointer and touch change the range control
- **GIVEN** the ready Ember Reach exhibit
- **WHEN** the visitor selects another slider position using a pointer or a touch-enabled browser context
- **THEN** the projected scene, instant and readings match the selected slider value without requiring a mouse-only gesture
EVIDENCE acceptance-test: tests/app.test.ts

#### Scenario: Direct malformed entry recovers to the selected default
- **GIVEN** Veil Harbor selected
- **WHEN** the visitor submits an empty or malformed direct instant
- **THEN** the displayed instant and canonical URL resolve to Veil Harbor default 6 and an error-free scene is calculated
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-003 — Synchronized deterministic scene
WHEN a resolved preset and instant changes, the site SHALL update the projected scene, both text states and relative light together from one deterministic kernel result.
Covers: AC-004

#### Scenario: Changing and reopening an instant preserves every reading
- **GIVEN** Ember Reach at time 0 and its visible scene coordinates, states and light
- **WHEN** the visitor selects time 3 then reopens the original preset and time in a fresh tab
- **THEN** both text states, both projected positions and the light reading reproduce the original time-0 result with no stale time-3 outputs
EVIDENCE acceptance-test: tests/app.test.ts

#### Scenario: A committed change updates every output
- **GIVEN** Ember Reach at time 0
- **WHEN** the visitor selects Clear instant
- **THEN** the time is 3, both planet states are clear, both projected positions change, the light is 100% and the URL contains time=3 in the same completed update
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-004 — Selectable comparison instants
WHERE a preset is selected, the exhibit SHALL expose labeled crossing and clear comparison instants that a visitor can select directly.
Covers: AC-005

#### Scenario: Crossing and clear buttons show contrasting readings
- **GIVEN** Ember Reach selected
- **WHEN** the visitor selects Known crossing and then Clear instant
- **THEN** the labeled values are 0 and 3, the first includes a crossing with light below 100%, and the second has both planets clear with 100% light
EVIDENCE acceptance-test: tests/app.test.ts

#### Scenario: Comparison controls follow a changed preset
- **GIVEN** Ember Reach selected before Veil Harbor
- **WHEN** the visitor switches to Veil Harbor and selects its comparison buttons
- **THEN** the labeled values and selected instants are Veil Harbor crossing 6 and clear 10 rather than the previous preset values
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-005 — Foreground union coverage
WHEN the kernel calculates a scene, relative light SHALL equal 100 percent minus the uniform stellar area covered by the union of foreground planet disks within the star, within 0.001 percentage point numerical error.
Covers: AC-006

#### Scenario: Overlapping foreground disks count once
- **GIVEN** two identical foreground disks centered on the unit star with radius 0.2
- **WHEN** the kernel calculates their combined light
- **THEN** the relative light is within 0.001 percentage point of 96%, rather than subtracting the same covered disk twice
EVIDENCE acceptance-test: wasm/transit_test.go

#### Scenario: A clear instant returns exactly full light
- **GIVEN** Ember Reach time 3
- **WHEN** the kernel calculates the scene
- **THEN** both states are clear and light equals exactly 100
EVIDENCE acceptance-test: wasm/transit_test.go

#### Scenario: Behind and tangent disks do not obscure the star
- **GIVEN** a projected overlapping disk behind the star and a foreground disk exactly externally tangent to it
- **WHEN** the kernel calculates each scene
- **THEN** neither disk has a crossing state or reduces light below 100
EVIDENCE acceptance-test: wasm/transit_test.go

#### Scenario: Partial and contained overlaps match analytic fixtures
- **GIVEN** fixtures for partial star overlap, disjoint foreground disks, containment and partial planet overlap
- **WHEN** the kernel calculates light for each fixture
- **THEN** the result matches independent analytic coverage within 0.001 percentage point and never leaves [0,100]
EVIDENCE acceptance-test: wasm/transit_test.go

#### Scenario: Shared overlap is clipped by the star near geometric boundaries
- **GIVEN** three unit disks whose centers form equilateral triangles, including side 1, near the disappearance of their triple intersection and near external tangency
- **WHEN** the kernel calculates both foreground planet orders and repeats each request
- **THEN** light matches analytic inclusion-exclusion within 0.001 percentage point, stays finite in [0,100], and is identical across repeated requests and planet order
EVIDENCE acceptance-test: wasm/transit_test.go

### Requirement: REQ-006 — Two documented fictional presets
WHEN a visitor selects a system, the exhibit SHALL offer at least two named fictional presets and show the selected preset's inclusive valid time range.
Covers: AC-007

#### Scenario: Selecting Veil Harbor shows its range
- **GIVEN** a state resolver with Ember Reach [-6,6] default 0 and Veil Harbor [0,24] default 6
- **WHEN** the resolver selects Veil Harbor and the UI displays it
- **THEN** Veil Harbor resolves to instant 6 and its range is documented as [0,24], distinct from Ember Reach [-6,6]
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-007 — Resolved shareable state and history
WHEN a URL or navigation action supplies a preset and instant, the site SHALL restore and canonicalize the pair using the selected preset's defaults and nearest inclusive bounds.
Covers: AC-008, AC-009

#### Scenario: Fresh tab and history restore the resolved pair
- **GIVEN** a visitor has selected Veil Harbor time 10 after Ember Reach time 3
- **WHEN** the visitor opens the copied URL in a fresh tab and uses Back then Forward in the original tab
- **THEN** the fresh tab restores Veil Harbor time 10 and matching scene/readings, and history restores each prior preset/time with its corresponding outputs
EVIDENCE acceptance-test: tests/app.test.ts

#### Scenario: Malformed values use the resolved preset default
- **GIVEN** queries with unknown presets, missing time, blank time, partial numbers, NaN or infinity
- **WHEN** the state resolver processes each query
- **THEN** an unknown preset becomes Ember Reach and a missing or malformed time becomes the default of the already selected preset; display and URL use that resolved pair
EVIDENCE acceptance-test: tests/state.test.ts

#### Scenario: Finite values clamp at both bounds
- **GIVEN** Veil Harbor queries with numeric time -1 or 25 and exact bounds 0 or 24
- **WHEN** the state resolver processes each query
- **THEN** -1 resolves to 0, 25 resolves to 24 and exact boundaries remain unchanged in state and canonical URL
EVIDENCE acceptance-test: tests/state.test.ts

#### Scenario: Canonical values retain their precision
- **GIVEN** a share URL with time 0.125, negative zero, unrelated query keys and a fragment
- **WHEN** the site resolves and serializes its state
- **THEN** 0.125 round-trips, negative zero becomes 0, and unrelated keys and the fragment survive without changing the model state
EVIDENCE acceptance-test: tests/state.test.ts

### Requirement: REQ-008 — Narrow layout and reduced motion
WHERE the viewport is 360 pixels wide or reduced motion is enabled, the exhibit SHALL keep all controls and readings reachable without horizontal scrolling or nonessential animation.
Covers: AC-010, AC-012

#### Scenario: A narrow reduced-motion visitor reaches all controls
- **GIVEN** a 360-pixel-wide browser context with reduced motion enabled
- **WHEN** the visitor selects another preset and an exact instant using the keyboard
- **THEN** all controls and result text remain inside the viewport, focus is visible, the changed scene is immediately understandable and horizontal document scrolling is unnecessary
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-009 — Real Go WebAssembly with explicit failure
WHEN the site initializes computation, it SHALL execute the compiled standard Go js/wasm kernel with its matching support script or display a visible loading error with disabled controls.
Covers: AC-013

#### Scenario: Compiled Go calculates a browser scene
- **GIVEN** the actual built transit.wasm and its matching standard Go support script
- **WHEN** the Node integration and real browser load the compiled module and request crossing and clear scenes
- **THEN** the exported Go callback returns the typed scene contract and known crossing/clear results without a JavaScript geometry substitute
EVIDENCE acceptance-test: tests/wasm.test.ts

#### Scenario: Invalid bridge input is refused without a fake scene
- **GIVEN** the initialized compiled module
- **WHEN** the caller supplies invalid JSON, missing fields, wrong planet count or invalid finite numeric orbit parameters
- **THEN** the callback returns a nonempty error and no successful scene, while a later valid call still succeeds
EVIDENCE acceptance-test: tests/wasm.test.ts

#### Scenario: Wasm loading failure remains visible
- **GIVEN** a browser with transit.wasm blocked or corrupted
- **WHEN** the visitor opens the exhibit
- **THEN** the interface reports computation unavailable, leaves controls disabled and does not display a fabricated successful reading
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-010 — Relative static hosting
WHEN the built site is served under a non-root application path, the site SHALL load its HTML, JavaScript, runtime support and Wasm from application-relative URLs.
Covers: AC-014

#### Scenario: Bundled assets execute below a non-root path
- **GIVEN** the built static files served at /exhibit/orbit/ over a real HTTP server
- **WHEN** the visitor opens /exhibit/orbit/?preset=ember-reach&time=0 and selects Clear instant
- **THEN** HTML, referenced JavaScript, wasm_exec.js and transit.wasm load with correct content types inside the application path, and the visible light becomes 100% through Go execution
EVIDENCE acceptance-test: tests/app.test.ts

### Requirement: REQ-011 — Reproducible build and verification guide
WHERE the project is delivered, its documentation SHALL provide reproducible installation, bundling and focused verification commands for crossing, clear, boundary and malformed-input cases.
Covers: AC-015

#### Scenario: A clean checkout can reproduce and verify the site
- **GIVEN** an exact source checkout and the documented pinned toolchain inputs
- **WHEN** a maintainer follows the installation, build, focused test and two-build reproduction commands
- **THEN** the commands name the actual package scripts and Go/Python tests, cover crossing/clear/boundary/malformed cases and produce equal full archive SHA-256 values for identical inputs
EVIDENCE acceptance-test: scripts/reproduce.mjs

### Requirement: REQ-012 — Public fictional experience
WHEN a visitor uses the exhibit, the site SHALL identify its transit models as fictional illustrations and require only same-origin static assets without accounts, private data, tracking or paid services.
Covers: AC-016

#### Scenario: Visitor calculations require only same-origin static requests
- **GIVEN** a clean browser context without account or private state
- **WHEN** the visitor loads the exhibit and compares both presets and instants
- **THEN** the fictional-illustration label is visible and all requests are static same-origin resources with no login, tracking, paid API or private-data submission
EVIDENCE acceptance-test: tests/app.test.ts
