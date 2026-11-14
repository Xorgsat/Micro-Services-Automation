import { Page, Locator } from '@playwright/test';

export class HomePage {
  readonly page: Page;
  readonly currencySelect: Locator;
  readonly productLinks: Locator;

  constructor(page: Page) {
    this.page = page;
    this.currencySelect = page.locator('select[name="currency_code"]');
    this.productLinks = page.locator('a[href^="/product/"]');
  }

  async goto() {
    await this.page.goto('/');
  }

  async selectProduct(productId: string) {
    await this.page.locator(`a[href="/product/${productId}"]`).first().click();
  }

  async changeCurrency(currencyCode: string) {
    await this.currencySelect.selectOption(currencyCode);
    await this.page.waitForLoadState('domcontentloaded');
  }

  async getSessionCookie(): Promise<string | undefined> {
    const cookies = await this.page.context().cookies();
    const sessionCookie = cookies.find(c => c.name === 'shop_session-id');
    return sessionCookie?.value;
  }
}
