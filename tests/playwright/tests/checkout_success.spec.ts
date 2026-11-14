import { test, expect } from '@playwright/test';
import { HomePage } from '../pages/home.page';
import { ProductPage } from '../pages/product.page';
import { CartPage } from '../pages/cart.page';
import { ConfirmationPage } from '../pages/confirmation.page';

test.describe('E2E Layer 5: Successful Checkout Flow', () => {
  test('User completes full checkout journey and receives order confirmation', async ({ page }) => {
    const home = new HomePage(page);
    const product = new ProductPage(page);
    const cart = new CartPage(page);
    const confirmation = new ConfirmationPage(page);

    await home.goto();
    await home.selectProduct('OLJCESPC7Z');
    await product.addToCart();

    // Fill shipping and payment
    await cart.fillShippingDetails({
      email: 'e2e-buyer@example.com',
      streetAddress: '1600 Amphitheatre Parkway',
      zipCode: '94043',
      city: 'Mountain View',
      state: 'CA',
      country: 'United States',
    });

    await cart.fillPaymentDetails({
      cardNumber: '4111111111111111',
      expirationMonth: '12',
      expirationYear: '2030',
      cvv: '123',
    });

    await cart.placeOrder();

    // Verify confirmation view
    await expect(page).toHaveURL(/\/cart\/checkout/);
    expect(await confirmation.isOrderComplete()).toBeTruthy();
    expect(await confirmation.getOrderId()).not.toBe('');
    expect(await confirmation.getTrackingId()).not.toBe('');
  });
});
