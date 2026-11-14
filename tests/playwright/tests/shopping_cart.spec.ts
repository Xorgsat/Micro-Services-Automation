import { test, expect } from '@playwright/test';
import { HomePage } from '../pages/home.page';
import { ProductPage } from '../pages/product.page';
import { CartPage } from '../pages/cart.page';

test.describe('E2E Layer 5: Shopping Cart Workflow', () => {
  test('User can add products with custom quantity and empty cart', async ({ page }) => {
    const home = new HomePage(page);
    const product = new ProductPage(page);
    const cart = new CartPage(page);

    await home.goto();
    await home.selectProduct('66VCHSJNUP'); // Tank Top

    await product.selectQuantity(2);
    await product.addToCart();

    // Verify redirected to cart
    await expect(page).toHaveURL(/\/cart/);
    await expect(page.locator('text=Tank Top')).toBeVisible();

    // Empty cart (backend redirects to home upon emptying)
    await cart.emptyCart();
    await page.goto('/cart');
    await expect(page.locator('text=Your shopping cart is empty!')).toBeVisible();
  });
});
