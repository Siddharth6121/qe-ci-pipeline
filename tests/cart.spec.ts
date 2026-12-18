import { test, expect } from '@playwright/test';
import { loggedIn } from './helpers';

test.describe('Cart', () => {
  test('TC_CART_001 adding an item updates the cart badge @smoke @regression', async ({ page }) => {
    await loggedIn(page);
    await page.locator('[data-test="add-to-cart-sauce-labs-backpack"]').click();
    await expect(page.locator('[data-test="shopping-cart-badge"]')).toHaveText('1');
  });

  test('TC_CART_002 removing an item empties the cart @regression', async ({ page }) => {
    await loggedIn(page);
    await page.locator('[data-test="add-to-cart-sauce-labs-backpack"]').click();
    await page.locator('[data-test="shopping-cart-link"]').click();
    await page.locator('[data-test="remove-sauce-labs-backpack"]').click();
    await expect(page.locator('[data-test="inventory-item"]')).toHaveCount(0);
  });
});
