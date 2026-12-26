import { telHref } from './phone';

describe('telHref', () => {
  it('NFR-12: builds the address of a single number', () => {
    expect(telHref('+39 333 123-4567')).toBe('tel:+393331234567');
    expect(telHref(' (02) 123.4567 ')).toBe('tel:021234567');
  });

  it('NFR-12: leaves text that is not a single number alone', () => {
    for (const text of [
      '',
      '333 111222 / 334 333444',
      '02 1234567 int. 5',
      '333 1111111 333 2222222',
    ]) {
      expect(telHref(text)).toBeNull();
    }
  });
});
