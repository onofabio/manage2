import { Pipe, PipeTransform } from '@angular/core';

/** Legacy note types whose English label has a translation under `notes.types.*`. */
const KNOWN_TYPES: ReadonlySet<string> = new Set([
  'Free note',
  'Call',
  'Meeting',
  'Email',
  'Offer',
  'Other',
]);

/**
 * Translation key of a note type label. Types added later by an admin are shown as they are
 * (pipe it through `translate`, which returns an unknown key unchanged).
 */
@Pipe({ name: 'noteTypeLabel' })
export class NoteTypeLabel implements PipeTransform {
  transform(text: string): string {
    return KNOWN_TYPES.has(text) ? `notes.types.${text}` : text;
  }
}
