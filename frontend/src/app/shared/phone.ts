import { Pipe, PipeTransform } from '@angular/core';

/**
 * `tel:` address of a phone number, or null when the text is not a single number: legacy data
 * may hold two numbers or a comment in the same field, and those stay plain text.
 */
export function telHref(value: string): string | null {
  const text = value.trim();
  if (!/^\+?[\d\s.()-]+$/.test(text)) {
    return null;
  }
  const digits = text.replace(/\D/g, '');
  if (digits.length < 5 || digits.length > 15) {
    return null;
  }
  return `tel:${text.startsWith('+') ? '+' : ''}${digits}`;
}

@Pipe({ name: 'telHref' })
export class TelHrefPipe implements PipeTransform {
  transform(value: string): string | null {
    return telHref(value);
  }
}
