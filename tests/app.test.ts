import { test, expect } from '@playwright/test';

const route = '/exhibit/orbit/';

// Covers REQ-001, REQ-004, REQ-006, REQ-012, AC-001, AC-002, AC-005, AC-007, AC-016.
test('opening exhibit identifies the paused fictional scene and comparisons', async ({ page }) => {
  const requests: string[] = [];
  const errors: string[] = [];
  page.on('request', (request) => requests.push(request.url()));
  page.on('requestfailed', (request) => errors.push(`request failed: ${request.url()}`));
  page.on('response', (response) => { if (response.status() >= 400) errors.push(`HTTP ${response.status()}`); });
  page.on('pageerror', (error) => errors.push(error.message));
  await page.goto(route);
  await expect(page.locator('#clear-instant')).toBeEnabled();
  await expect(page.getByRole('heading', { name: 'Orbit Loom' })).toBeVisible();
  await expect(page.locator('#status')).toHaveText('Paused');
  await expect(page.locator('#system')).toHaveText('Ember Reach');
  await expect(page.locator('#instant')).toHaveText('Instant: 0');
  await expect(page.locator('#first-state')).toContainText('Luma: crossing');
  await expect(page.locator('#second-state')).toContainText('Neri:');
  await expect(page.locator('#legend-first')).toContainText('stripes');
  await expect(page.locator('#legend-second')).toContainText('dots');
  await expect(page.locator('#range-label')).toContainText('-6 to 6');
  await expect(page.locator('#clear-instant')).toContainText('3');
  await expect(page.getByText('fictional illustrations', { exact: false })).toBeVisible();
  expect(requests.every((url) => new URL(url).origin === new URL(page.url()).origin)).toBe(true);
  expect(errors).toEqual([]);
});

// Covers REQ-002, REQ-003, AC-003, AC-004.
test('pointer and touch select an instant through the native range control', async ({ page, browser }) => {
  await page.goto(route);
  await expect(page.locator('#time-range')).toBeEnabled();
  await page.locator('#time-range').click({ position: { x: 25, y: 10 } });
  await expect(page.locator('#instant')).not.toHaveText('Instant: 0');
  const touch = await browser.newContext({ hasTouch: true, viewport: { width: 360, height: 720 } });
  try {
    const touched = await touch.newPage();
    await touched.goto(page.url());
    await expect(touched.locator('#time-range')).toBeEnabled();
    const before = await touched.locator('#instant').textContent();
    await touched.locator('#time-range').tap({ position: { x: 25, y: 10 } });
    await expect(touched.locator('#instant')).not.toHaveText(before ?? '');
  } finally {
    await touch.close();
  }
});

// Covers REQ-002, REQ-003, REQ-004, REQ-007, REQ-010, REQ-021, AC-003, AC-004, AC-005, AC-008, AC-014.
test('clear selection, exact entry, history and copied URL restore one scene', async ({ page, context }) => {
  await page.goto(`${route}?preset=ember-reach&time=0`);
  await expect(page.locator('#clear-instant')).toBeEnabled();
  const originalUrl = page.url();
  const firstPosition = await page.locator('[data-planet="0"]').getAttribute('cx');
  const secondPosition = await page.locator('[data-planet="1"]').getAttribute('cx');
  const firstLight = await page.locator('#light').textContent();
  await page.locator('#clear-instant').click();
  await expect(page.locator('#instant')).toHaveText('Instant: 3');
  await expect(page.locator('#light')).toHaveText('Relative light: 100%');
  await expect(page.locator('#first-state')).toContainText('clear');
  await expect(page.locator('#second-state')).toContainText('clear');
  expect(await page.locator('[data-planet="0"]').getAttribute('cx')).not.toBe(firstPosition);
  expect(await page.locator('[data-planet="1"]').getAttribute('cx')).not.toBe(secondPosition);
  expect(new URL(page.url()).searchParams.get('time')).toBe('3');
  const copy = await context.newPage();
  await copy.goto(page.url());
  await expect(copy.locator('#light')).toHaveText('Relative light: 100%');
  await copy.goto(originalUrl);
  await expect(copy.locator('#light')).toHaveText(firstLight ?? '');
  expect(await copy.locator('[data-planet="0"]').getAttribute('cx')).toBe(firstPosition);
  expect(await copy.locator('[data-planet="1"]').getAttribute('cx')).toBe(secondPosition);
  await page.goBack();
  await expect(page.locator('#instant')).toHaveText('Instant: 0');
  await expect(page.locator('#light')).toHaveText(firstLight ?? '');
  await page.goForward();
  await expect(page.locator('#instant')).toHaveText('Instant: 3');
  await page.locator('#time-entry').fill('0.125');
  await page.locator('#time-entry').press('Enter');
  await expect(page.locator('#instant')).toHaveText('Instant: 0.125');
  expect(new URL(page.url()).searchParams.get('time')).toBe('0.125');
  await expect(page.locator('#time-entry')).toBeFocused();
});

// Covers REQ-004, REQ-006, REQ-007, AC-005, AC-007, AC-009.
test('preset changes use its comparison instants and invalid direct input recovers', async ({ page }) => {
  await page.goto(route);
  await expect(page.locator('#preset')).toBeEnabled();
  await page.locator('#preset').selectOption('veil-harbor');
  await expect(page.locator('#instant')).toHaveText('Instant: 6');
  await expect(page.locator('#range-label')).toContainText('0 to 24');
  await expect(page.locator('#crossing-instant')).toContainText('6');
  await expect(page.locator('#clear-instant')).toContainText('10');
  await page.locator('#crossing-instant').click();
  await expect(page.locator('#instant')).toHaveText('Instant: 6');
  expect(Number((await page.locator('#light').textContent())?.match(/[\d.]+/)?.[0])).toBeLessThan(100);
  await page.locator('#clear-instant').click();
  await expect(page.locator('#instant')).toHaveText('Instant: 10');
  await expect(page.locator('#light')).toHaveText('Relative light: 100%');
  await page.locator('#time-entry').fill('');
  await page.locator('#apply-instant').click();
  await expect(page.locator('#instant')).toHaveText('Instant: 6');
  expect(new URL(page.url()).searchParams.get('time')).toBe('6');
});

// Covers REQ-007, AC-009.
test('invalid URL recovers and clamps with canonical state', async ({ page }) => {
  await page.goto(`${route}?preset=veil-harbor&time=bad&other=keep#view`);
  await expect(page.locator('#clear-instant')).toBeEnabled();
  await expect(page.locator('#instant')).toHaveText('Instant: 6');
  expect(page.url()).toContain('other=keep');
  expect(page.url()).toContain('#view');
  await page.goto(`${route}?preset=veil-harbor&time=25`);
  await expect(page.locator('#instant')).toHaveText('Instant: 24');
  expect(new URL(page.url()).searchParams.get('time')).toBe('24');
});

// Covers REQ-002, REQ-008, AC-003, AC-010, AC-011, AC-012.
test('narrow reduced-motion keyboard and range controls remain reachable', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 720 });
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto(route);
  await expect(page.locator('#time-range')).toBeEnabled();
  await page.locator('#time-range').focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('#instant')).not.toHaveText('Instant: 0');
  const outline = await page.locator('#time-range').evaluate((element) => getComputedStyle(element).outlineStyle);
  expect(outline).not.toBe('none');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  await expect(page.locator('#apply-instant')).toBeInViewport();
});

// Covers REQ-002, REQ-003, AC-003, AC-011.
test('fractional deep link keeps the accessible native range exact through keyboard input', async ({ page }) => {
  await page.goto(`${route}?preset=ember-reach&time=0.125`);
  const range = page.getByRole('slider', { name: 'Select instant' });
  await expect(range).toBeEnabled();
  await expect(range).toHaveValue('0.125');
  await expect(range).toHaveAttribute('aria-valuetext', 'Instant: 0.125 fictional days');
  await expect(page.locator('#instant')).toHaveText('Instant: 0.125');
  await expect(page.locator('#light')).toHaveText('Relative light: 93.156984%');
  await range.focus();
  await page.keyboard.press('ArrowRight');
  await expect(range).toBeFocused();
  await expect(page.locator('#instant')).not.toHaveText('Instant: 0.125');
  expect(await range.inputValue()).toBe(new URL(page.url()).searchParams.get('time'));
});

// Covers REQ-003, REQ-004, REQ-006, AC-004, AC-005, AC-007.
test('both full planet disks remain inside the scene at clear instants and both bounds', async ({ page }) => {
  for (const [preset, times] of [['ember-reach', [-6, 3, 6]], ['veil-harbor', [0, 10, 24]]] as const) {
    for (const time of times) {
      await page.goto(`${route}?preset=${preset}&time=${time}`);
      await expect(page.locator('#time-range')).toBeEnabled();
      const circles = await page.locator('#disks circle').evaluateAll((elements) => elements.map((element) => ({
        x: Number(element.getAttribute('cx')),
        y: Number(element.getAttribute('cy')),
        radius: Number(element.getAttribute('r'))
      })));
      expect(circles).toHaveLength(3);
      for (const circle of circles) {
        expect(circle.x - circle.radius).toBeGreaterThanOrEqual(3);
        expect(circle.x + circle.radius).toBeLessThanOrEqual(637);
        expect(circle.y - circle.radius).toBeGreaterThanOrEqual(3);
        expect(circle.y + circle.radius).toBeLessThanOrEqual(437);
      }
    }
  }
});

// Covers REQ-009, AC-013.
test('blocked Wasm shows failure and leaves controls disabled', async ({ page }) => {
  await page.route('**/transit.wasm', (route) => route.abort());
  await page.goto(route);
  await expect(page.locator('#status')).toContainText('Computation unavailable');
  await expect(page.locator('#clear-instant')).toBeDisabled();
  await expect(page.locator('#results')).toContainText('unavailable');
});

// Covers REQ-009, AC-013.
test('corrupt Wasm also fails visibly without a scene', async ({ page }) => {
  await page.route('**/transit.wasm', (route) => route.fulfill({ contentType: 'application/wasm', body: 'invalid' }));
  await page.goto(route);
  await expect(page.locator('#status')).toContainText('Computation unavailable');
  await expect(page.locator('#clear-instant')).toBeDisabled();
});
