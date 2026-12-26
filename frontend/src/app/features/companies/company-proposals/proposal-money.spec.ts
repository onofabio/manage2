import { formatEur, fromCents, toCents } from './proposal-money';

describe('proposal money', () => {
  it('parses amounts with at most two decimals into cents', () => {
    expect(toCents('1200')).toBe(120000);
    expect(toCents('1200.5')).toBe(120050);
    expect(toCents('0.07')).toBe(7);
    expect(toCents(' 10.10 ')).toBe(1010);
    expect(toCents('12,5')).toBe(1250);
    expect(toCents(19.99)).toBe(1999);
    expect(toCents('')).toBeNull();
    expect(toCents('-1')).toBeNull();
    expect(toCents('1.555')).toBeNull();
    expect(toCents('abc')).toBeNull();
  });

  it('writes cents back as a decimal string', () => {
    expect(fromCents(120050)).toBe('1200.50');
    expect(fromCents(7)).toBe('0.07');
    expect(fromCents(-2525)).toBe('-25.25');
  });

  it('formats euro in Italian', () => {
    expect(formatEur('1200.5').replace(/\s/g, ' ')).toBe('1.200,50 €');
    expect(formatEur(null).replace(/\s/g, ' ')).toBe('0,00 €');
  });
});
