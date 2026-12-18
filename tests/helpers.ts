import { Page, expect } from '@playwright/test';

// Public demo credentials published by the demo site itself.
export const USER = process.env.APP_USER || 'standard_user';
export const PASS = process.env.APP_PASSWORD || 'secret_sauce';

export async function login(page: Page, user = USER, pass = PASS) {
  await page.goto('/');
  await page.getByPlaceholder('Username').fill(user);
  await page.getByPlaceholder('Password').fill(pass);
  await page.getByRole('button', { name: 'Login' }).click();
}

export async function loggedIn(page: Page) {
  await login(page);
  await expect(page.getByText('Products')).toBeVisible();
}
