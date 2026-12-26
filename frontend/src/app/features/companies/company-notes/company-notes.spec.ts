import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTranslateService } from '@ngx-translate/core';

import { CompanyContext } from '../company-detail/company-context';
import { Company, CompanyNote, EMPTY_COMPANY } from '../company.model';
import { CompanyNotes, sortNotes } from './company-notes';

const COMPANY: Company = {
  ...EMPTY_COMPANY,
  id: 7,
  company: 'Acme srl',
  insert_datetime: null,
  last_update_datetime: null,
  counts: { contacts: 0, notes: 2, reminders: 0, proposals: 0, attachments: 0 },
  can_edit: true,
  can_delete: true,
};

const note = (values: Partial<CompanyNote>): CompanyNote => ({
  id: 1,
  note_type: 2,
  note_type_text: 'Call',
  text: '',
  user: 'luca',
  note_datetime: '2026-05-01T15:30:00',
  insert_datetime: null,
  last_update_datetime: null,
  ...values,
});

describe('CompanyNotes', () => {
  let http: HttpTestingController;

  async function render(company: Company, notes: CompanyNote[]) {
    TestBed.configureTestingModule({
      imports: [CompanyNotes],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTranslateService(),
        CompanyContext,
      ],
    });
    http = TestBed.inject(HttpTestingController);
    TestBed.inject(CompanyContext).set(company);
    const fixture = TestBed.createComponent(CompanyNotes);
    fixture.detectChanges();
    http.expectOne('/api/v1/companies/7/notes').flush(notes);
    await fixture.whenStable();
    fixture.detectChanges();
    return fixture;
  }

  const el = (fixture: { nativeElement: unknown }) => fixture.nativeElement as HTMLElement;
  const button = (fixture: { nativeElement: unknown }, label: string) =>
    [...el(fixture).querySelectorAll<HTMLButtonElement>('button')].find(
      (b) => b.textContent?.includes(label) || b.getAttribute('aria-label') === label,
    )!;

  afterEach(() => http.verify());

  it('FR-70: lists the notes with date, type, text and author', async () => {
    const fixture = await render(COMPANY, [
      note({ id: 2, text: 'Richiamare', note_datetime: '2026-05-01T15:30:00' }),
      note({ id: 1, text: 'Primo contatto', note_type_text: 'Meeting', user: 'anna' }),
    ]);
    const rows = [...el(fixture).querySelectorAll('tbody tr')];
    expect(rows.length).toBe(2);
    expect(rows[0].textContent).toContain('01/05/2026 15:30');
    expect(rows[0].textContent).toContain('notes.types.Call');
    expect(rows[0].textContent).toContain('Richiamare');
    expect(rows[1].textContent).toContain('anna');
  });

  it('FR-70: a new note goes to the list in date order and to the tab counter', async () => {
    const fixture = await render(COMPANY, [note({ id: 1, note_datetime: '2026-01-01T09:00:00' })]);
    button(fixture, 'notes.new').click();
    fixture.detectChanges();
    http.expectOne('/api/v1/notes/types').flush([{ id: 2, text: 'Call' }]);
    fixture.detectChanges();

    const textarea = el(fixture).querySelector<HTMLTextAreaElement>('app-note-form textarea')!;
    textarea.value = 'Nuova';
    textarea.dispatchEvent(new Event('input'));
    el(fixture).querySelector<HTMLButtonElement>('app-note-form button[type=submit]')!.click();
    http
      .expectOne({ method: 'POST', url: '/api/v1/companies/7/notes' })
      .flush(note({ id: 3, text: 'Nuova', note_datetime: '2026-12-21T09:00:00' }));
    fixture.detectChanges();

    const rows = [...el(fixture).querySelectorAll('tbody tr')];
    expect(rows.map((r) => r.textContent?.includes('Nuova'))).toEqual([true, false]);
    expect(TestBed.inject(CompanyContext).company()?.counts.notes).toBe(3);
  });

  it('FR-AUTH-03: deletes a note after confirmation', async () => {
    const fixture = await render(COMPANY, [note({ id: 1, text: 'Da eliminare' })]);
    button(fixture, 'notes.delete').click();
    fixture.detectChanges();
    expect(el(fixture).querySelector('[role=alertdialog]')).not.toBeNull();

    el(fixture).querySelector<HTMLButtonElement>('[role=alertdialog] .btn-error')!.click();
    http.expectOne({ method: 'DELETE', url: '/api/v1/companies/7/notes/1' }).flush(null);
    fixture.detectChanges();

    expect(el(fixture).querySelector('[role=alertdialog]')).toBeNull();
    expect(el(fixture).textContent).toContain('notes.empty');
    expect(TestBed.inject(CompanyContext).company()?.counts.notes).toBe(1);
  });

  it('FR-AUTH-02/03: hides the actions the user cannot do', async () => {
    const readOnly = await render({ ...COMPANY, can_edit: false, can_delete: false }, [note({})]);
    expect(button(readOnly, 'notes.new')).toBeUndefined();
    expect(button(readOnly, 'notes.edit')).toBeUndefined();
    TestBed.resetTestingModule();

    const noDelete = await render({ ...COMPANY, can_delete: false }, [note({})]);
    expect(button(noDelete, 'notes.edit')).toBeDefined();
    expect(button(noDelete, 'notes.delete')).toBeUndefined();
  });

  it('sorts like the backend: newest first, then by id', () => {
    const sorted = sortNotes([
      note({ id: 1, note_datetime: '2026-01-01T09:00:00' }),
      note({ id: 3, note_datetime: '2026-01-01T09:00:00' }),
      note({ id: 2, note_datetime: '2026-06-01T09:00:00' }),
    ]);
    expect(sorted.map((n) => n.id)).toEqual([2, 3, 1]);
  });
});
