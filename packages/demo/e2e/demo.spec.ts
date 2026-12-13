import { expect, test, type Page } from '@playwright/test';

/** Move like a person: many small steps, so rrweb records a real path. */
async function moveTo(page: Page, selector: string) {
  const box = await page.getByTestId(selector).boundingBox();
  if (!box) throw new Error(`${selector} not visible`);
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 25 });
  await page.waitForTimeout(150);
}

async function clickAt(page: Page, selector: string) {
  await moveTo(page, selector);
  await page.mouse.down();
  await page.mouse.up();
  await page.waitForTimeout(400);
}

test('records a visit and replays it raw and protected', async ({ page }) => {
  await page.goto('/');
  await page.mouse.move(50, 50);
  await clickAt(page, 'add-fern');
  await clickAt(page, 'add-monstera');
  // Rage clicks on a button that does nothing.
  await moveTo(page, 'coupon');
  for (let i = 0; i < 4; i++) {
    await page.mouse.down();
    await page.mouse.up();
    await page.waitForTimeout(120);
  }
  await page.waitForTimeout(400);
  await clickAt(page, 'checkout');
  await clickAt(page, 'name');
  await page.keyboard.type('Test');
  await clickAt(page, 'pay');
  await clickAt(page, 'finish');

  const metrics = page.getByTestId('metrics');
  await expect(metrics).toBeVisible();
  await expect(page.getByTestId('protected-Clicks identical')).toHaveText('yes');

  const row = async (name: string) =>
    (await metrics.locator('tr', { hasText: name }).locator('td').allInnerTexts()).slice(1);
  const [rawRage, protRage] = await row('Rage-click bursts');
  expect(rawRage).toBe(protRage);
  expect(Number(rawRage)).toBeGreaterThanOrEqual(1);

  const [rawPos, protPos] = await row('Cursor positions sent');
  expect(Number(rawPos)).toBeGreaterThan(20);
  expect(Number(protPos)).toBeGreaterThan(0);

  // Every offline filter also keeps clicks identical.
  for (const f of ['noise', 'resample', 'throttle', 'coarsen', 'resynth']) {
    await page.getByTestId('filter').selectOption(f);
    await expect(page.getByTestId('protected-Clicks identical')).toHaveText('yes');
  }
  await page.getByTestId('filter').selectOption({ index: 0 });
  await page.waitForTimeout(3000);
  await page.screenshot({ path: 'test-results/compare.png', fullPage: true });
  if (process.env.DEMO_SCREENSHOT) await page.screenshot({ path: process.env.DEMO_SCREENSHOT, fullPage: true });
});
