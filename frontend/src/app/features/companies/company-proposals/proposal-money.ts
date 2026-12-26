import { Pipe, PipeTransform } from '@angular/core';

/** `proposalItems.amount` and `discount` are FLOAT(10,2): at most 99,999,999.99. */
export const AMOUNT_MAX_CENTS = 9_999_999_999;
/** A non-negative amount with at most two decimals; the comma is accepted as separator. */
export const AMOUNT_PATTERN = /^\d+([.,]\d{1,2})?$/;

/**
 * Euro cents of a decimal string ("1200.5" or "1200,5" -> 120050), or null when it is not an amount.
 * Totals are summed in cents, never with floating point euros.
 */
export function toCents(value: string | number | null | undefined): number | null {
  const text = String(value ?? '').trim();
  if (!AMOUNT_PATTERN.test(text)) {
    return null;
  }
  const [units, decimals = ''] = text.replace(',', '.').split('.');
  return Number(units) * 100 + Number(decimals.padEnd(2, '0'));
}

/** Decimal string for the API: 120050 -> "1200.50". */
export function fromCents(cents: number): string {
  const sign = cents < 0 ? '-' : '';
  const abs = Math.abs(cents);
  return `${sign}${Math.floor(abs / 100)}.${String(abs % 100).padStart(2, '0')}`;
}

// Italian groups thousands only from 10.000 on by default: always group, as in the legacy app.
const EUR = new Intl.NumberFormat('it-IT', {
  style: 'currency',
  currency: 'EUR',
  // ES2023 value, missing from the TypeScript lib in use.
  useGrouping: 'always' as unknown as boolean,
});

/** Formats a decimal string or a number of euro as "1.200,50 €" (amounts in EUR, SPEC). */
export function formatEur(value: string | number | null | undefined): string {
  const amount = Number(value ?? 0);
  return EUR.format(Number.isFinite(amount) ? amount : 0);
}

@Pipe({ name: 'eur' })
export class EurPipe implements PipeTransform {
  transform(value: string | number | null | undefined): string {
    return formatEur(value);
  }
}
