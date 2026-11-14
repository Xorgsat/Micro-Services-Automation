import { test, expect } from '@playwright/test';
import { HomePage } from '../pages/home.page';
import { ProductPage } from '../pages/product.page';
import { CartPage } from '../pages/cart.page';

test.describe('E2E Layer 5: Checkout Payment Failure', () => {
  test('Checkout fails gracefully when invalid credit card details are submitted', async ({ page }) => {
    const home = new HomePage(page);
    const product = new ProductPage(page);
    const cart = new CartPage(page);

    await home.goto();
    await home.selectProduct('OLJCESPC7Z');
    await product.addToCart();

    // Fill with expired/invalid card
    await cart.fillPaymentDetails({
      cardNumber: '4111111111111111',
      expirationMonth: '1',
      expirationYear: '2020', // Expired
      cvv: '123',
    });

    await cart.placeOrder();

    // Verify error page or message rendered, NOT false confirmation
    await expect(page.locator('text=Your order is complete!')).not.toBeVisible();
    await expect(page.locator('text=failed to complete the order|error|failed to charge card|500')).toBeVisible();
  });
});
