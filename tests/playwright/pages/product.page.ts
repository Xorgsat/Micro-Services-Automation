import { Page, Locator } from '@playwright/test';

export class ProductPage {
  readonly page: Page;
  readonly title: Locator;
  readonly price: Locator;
  readonly quantitySelect: Locator;
  readonly addToCartButton: Locator;

  constructor(page: Page) {
    this.page = page;
    this.title = page.locator('h2').first();
    this.price = page.locator('.product-price');
    this.quantitySelect = page.locator('select#quantity');
    this.addToCartButton = page.locator('button.cymbal-button-primary:has-text("Add To Cart")');
  }

  async selectQuantity(quantity: number) {
    await this.quantitySelect.selectOption(quantity.toString());
  }

  async addToCart() {
    await this.addToCartButton.click();
    await this.page.waitForLoadState('domcontentloaded');
  }
}
