import { test, expect } from '@playwright/test';
import { HomePage } from '../pages/home.page';
import { ProductPage } from '../pages/product.page';

test.describe('E2E Layer 5: Product Discovery Journey', () => {
  test('User can browse catalog, open product details, and verify metadata', async ({ page }) => {
    const home = new HomePage(page);
    const product = new ProductPage(page);

    // 1. Navigate to home
    await home.goto();
    await expect(page).toHaveTitle(/Online Boutique/);

    // 2. Select Sunglasses
    await home.selectProduct('OLJCESPC7Z');

    // 3. Assert product details
    await expect(product.title).toHaveText('Sunglasses');
    await expect(product.price).toBeVisible();
    const priceText = await product.price.innerText();
    expect(priceText).toMatch(/\$19\.99|19\.99/);
  });
});
