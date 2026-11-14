import { test, expect } from '@playwright/test';
import { HomePage } from '../pages/home.page';
import { ProductPage } from '../pages/product.page';

test.describe('E2E Layer 5: Currency Conversion Presentation', () => {
  test('Changing currency updates price presentation across views', async ({ page }) => {
    const home = new HomePage(page);
    const product = new ProductPage(page);

    await home.goto();
    // Switch to EUR
    await home.changeCurrency('EUR');

    // Open Sunglasses
    await home.selectProduct('OLJCESPC7Z');
    await expect(product.price).toBeVisible();
    const priceText = await product.price.innerText();

    // Price should now show EUR or € symbol
    expect(priceText).toMatch(/EUR|€/);
  });
});
