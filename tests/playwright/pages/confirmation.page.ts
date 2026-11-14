import { Page, Locator } from '@playwright/test';

export class ConfirmationPage {
  readonly page: Page;
  readonly successHeading: Locator;
  readonly orderIdText: Locator;
  readonly trackingIdText: Locator;
  readonly totalPaidText: Locator;

  constructor(page: Page) {
    this.page = page;
    this.successHeading = page.locator('h3:has-text("Your order is complete!")');
    // In order.html, Confirmation # is followed by OrderId in the sibling col
    this.orderIdText = page.locator('div:has-text("Confirmation #") + div');
    this.trackingIdText = page.locator('div:has-text("Tracking #") + div');
    this.totalPaidText = page.locator('div:has-text("Total Paid") + div');
  }

  async isOrderComplete(): Promise<boolean> {
    return await this.successHeading.isVisible();
  }

  async getOrderId(): Promise<string> {
    return (await this.orderIdText.innerText()).trim();
  }

  async getTrackingId(): Promise<string> {
    return (await this.trackingIdText.innerText()).trim();
  }
}
