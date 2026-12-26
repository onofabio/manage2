import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyNote } from '../company.model';
import { NoteForm, localNow } from './note-form';

const TYPES = [
  { id: 1, text: 'Free note' },
  { id: 3, text: 'Meeting' },
  { id: 9, text: 'Fiera' },
];

const NOTE: CompanyNote = {
  id: 5,
  note_type: 3,
  note_type_text: 'Meeting',
  text: 'Incontro in sede',
  user: 'luca',
  note_datetime: '2026-05-01T15:30:00',
  insert_datetime: null,
  last_update_datetime: null,
};

describe('NoteForm', () => {
  let http: HttpTestingController;

  function render(note: CompanyNote | null) {
    TestBed.configureTestingModule({
      imports: [NoteForm],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideTranslateService()],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(NoteForm);
    fixture.componentRef.setInput('companyId', 7);
    fixture.componentRef.setInput('note', note);
    fixture.detectChanges();
    http.expectOne('/api/v1/notes/types').flush(TYPES);
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const submit = (fixture: { nativeElement: unknown }) =>
    el(fixture).querySelector<HTMLButtonElement>('button[type=submit]')!.click();

  afterEach(() => http.verify());

  it('FR-70: a new note is dated now, typed "free note" and needs a text', () => {
    const fixture = render(null);
    const date = el(fixture).querySelector<HTMLInputElement>('input[type=datetime-local]')!;
    expect(date.value).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/);

    submit(fixture);
    fixture.detectChanges();
    http.expectNone({ method: 'POST' });
    expect(el(fixture).textContent).toContain('notes.text_required');

    const text = el(fixture).querySelector<HTMLTextAreaElement>('textarea')!;
    text.value = 'Prima telefonata';
    text.dispatchEvent(new Event('input'));
    submit(fixture);
    const req = http.expectOne({ method: 'POST', url: '/api/v1/companies/7/notes' });
    expect(req.request.body).toEqual({
      note_type: 1,
      text: 'Prima telefonata',
      note_datetime: date.value,
    });
    req.flush({ ...NOTE, id: 6 });
  });

  it('FR-70: edits a note; unknown types are shown as they are', () => {
    const fixture = render(NOTE);
    const options = [...el(fixture).querySelectorAll('option')].map((o) => o.textContent?.trim());
    expect(options).toEqual(['notes.types.Free note', 'notes.types.Meeting', 'Fiera']);
    expect(el(fixture).querySelector<HTMLInputElement>('input[type=datetime-local]')!.value).toBe(
      '2026-05-01T15:30',
    );
    expect(el(fixture).querySelector<HTMLTextAreaElement>('textarea')!.value).toBe(
      'Incontro in sede',
    );

    submit(fixture);
    const req = http.expectOne({ method: 'PUT', url: '/api/v1/companies/7/notes/5' });
    expect(req.request.body).toEqual({
      note_type: 3,
      text: 'Incontro in sede',
      note_datetime: '2026-05-01T15:30',
    });
    req.flush(NOTE);
  });

  it('shows the API validation error', () => {
    const fixture = render(NOTE);
    submit(fixture);
    http
      .expectOne({ method: 'PUT', url: '/api/v1/companies/7/notes/5' })
      .flush(
        { detail: { code: 'invalid_note_type' } },
        { status: 422, statusText: 'Unprocessable' },
      );
    fixture.detectChanges();
    expect(el(fixture).textContent).toContain('notes.invalid');
  });

  it('formats the local time for the datetime input', () => {
    expect(localNow(new Date(2026, 0, 5, 7, 4))).toBe('2026-01-05T07:04');
  });
});
