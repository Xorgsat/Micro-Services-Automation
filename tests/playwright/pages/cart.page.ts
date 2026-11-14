import { Page, Locator } from '@playwright/test';

export interface ShippingDetails {
  email: string;
  streetAddress: string;
  zipCode: string;
  city: string;
  state: string;
  country: string;
}

export interface PaymentDetails {
  cardNumber: string;
  expirationMonth: string;
  expirationYear: string;
  cvv: string;
}

export class CartPage {
  readonly page: Page;
  readonly emptyCartButton: Locator;
  readonly placeOrderButton: Locator;
  readonly emailInput: Locator;
  readonly streetAddressInput: Locator;
  readonly zipCodeInput: Locator;
  readonly cityInput: Locator;
  readonly stateInput: Locator;
  readonly countryInput: Locator;
  readonly cardNumberInput: Locator;
  readonly expMonthSelect: Locator;
  readonly expYearSelect: Locator;
  readonly cvvInput: Locator;

  constructor(page: Page) {
    this.page = page;
    this.emptyCartButton = page.locator('button:has-text("Empty Cart")');
    this.placeOrderButton = page.locator('button.cymbal-button-primary:has-text("Place Order")');
    this.emailInput = page.locator('#email');
    this.streetAddressInput = page.locator('#street_address');
    this.zipCodeInput = page.locator('#zip_code');
    this.cityInput = page.locator('#city');
    this.stateInput = page.locator('#state');
    this.countryInput = page.locator('#country');
    this.cardNumberInput = page.locator('#credit_card_number');
    this.expMonthSelect = page.locator('#credit_card_expiration_month');
    this.expYearSelect = page.locator('#credit_card_expiration_year');
    this.cvvInput = page.locator('#credit_card_cvv');
  }

  async emptyCart() {
    await this.emptyCartButton.click();
    await this.page.waitForLoadState('domcontentloaded');
  }

  async fillShippingDetails(details: ShippingDetails) {
    await this.emailInput.fill(details.email);
    await this.streetAddressInput.fill(details.streetAddress);
    await this.zipCodeInput.fill(details.zipCode);
    await this.cityInput.fill(details.city);
    await this.stateInput.fill(details.state);
    await this.countryInput.fill(details.country);
  }

  async fillPaymentDetails(details: PaymentDetails) {
    await this.cardNumberInput.fill(details.cardNumber);
    await this.expMonthSelect.selectOption(details.expirationMonth);
    await this.expYearSelect.selectOption(details.expirationYear);
    await this.cvvInput.fill(details.cvv);
  }

  async placeOrder() {
    await this.placeOrderButton.click();
    await this.page.waitForLoadState('domcontentloaded');
  }
}
