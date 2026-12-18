import { test, expect } from '@playwright/test';
import { login } from './helpers';

test.describe('Login', () => {
  test('TC_LOGIN_001 valid user reaches the product list @smoke @regression', async ({ page }) => {
    await login(page);
    await expect(page).toHaveURL(/inventory/);
    await expect(page.locator('[data-test="inventory-item"]')).toHaveCount(6);
  });

  test('TC_LOGIN_002 wrong password shows an error @regression', async ({ page }) => {
    await login(page, 'standard_user', 'wrong_password');
    await expect(page.locator('[data-test="error"]')).toContainText('do not match');
  });

  test('TC_LOGIN_003 locked-out user is refused @regression', async ({ page }) => {
    await login(page, 'locked_out_user');
    await expect(page.locator('[data-test="error"]')).toContainText('locked out');
  });
});
