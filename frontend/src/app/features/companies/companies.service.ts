import { HttpClient, HttpParams, HttpResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, shareReplay } from 'rxjs';

import { API_BASE } from '../../core/config/api';
import {
  Company,
  CompanyContact,
  CompanyContactData,
  CompanyData,
  CompanyDeletionSummary,
  CompanyFilterOptions,
  CompanyFormOptions,
  CompanyListItem,
  CompanyListQuery,
  CompanyAttachment,
  ExportFormat,
  CompanyNote,
  CompanyNoteData,
  CompanyProposal,
  CompanyProposalData,
  CompanyReminder,
  CompanyReminderData,
  NoteType,
  Page,
  ProposalProduct,
  ReminderOptions,
} from './company.model';

@Injectable({ providedIn: 'root' })
export class CompaniesService {
  private readonly http = inject(HttpClient);

  list(query: CompanyListQuery): Observable<Page<CompanyListItem>> {
    let params = new HttpParams();
    for (const [key, value] of Object.entries(query)) {
      const text = String(value).trim();
      if (text !== '') {
        params = params.set(key, text);
      }
    }
    return this.http.get<Page<CompanyListItem>>(`${API_BASE}/companies`, { params });
  }

  /** FR-21: the filters of the list, without pages. */
  exportCompanies(
    query: CompanyListQuery,
    format: ExportFormat,
    fields: readonly string[],
  ): Observable<HttpResponse<Blob>> {
    const filters = Object.fromEntries(
      Object.entries(query)
        .filter(([key]) => key !== 'page' && key !== 'page_size')
        .map(([key, value]) => [key, String(value).trim()])
        .filter(([, value]) => value !== ''),
    );
    return this.http.post(
      `${API_BASE}/companies/export`,
      { ...filters, format, fields },
      { observe: 'response', responseType: 'blob' },
    );
  }

  filterOptions(): Observable<CompanyFilterOptions> {
    return this.http.get<CompanyFilterOptions>(`${API_BASE}/companies/filters`);
  }

  get(id: number): Observable<Company> {
    return this.http.get<Company>(`${API_BASE}/companies/${id}`);
  }

  create(data: CompanyData): Observable<Company> {
    return this.http.post<Company>(`${API_BASE}/companies`, data);
  }

  update(id: number, data: CompanyData): Observable<Company> {
    return this.http.put<Company>(`${API_BASE}/companies/${id}`, data);
  }

  /** FR-19: what would be deleted with the company, for the confirmation. */
  deletionSummary(id: number): Observable<CompanyDeletionSummary> {
    return this.http.get<CompanyDeletionSummary>(`${API_BASE}/companies/${id}/deletion-summary`);
  }

  delete(id: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE}/companies/${id}`);
  }

  formOptions(): Observable<CompanyFormOptions> {
    return this.http.get<CompanyFormOptions>(`${API_BASE}/companies/form-options`);
  }

  contacts(companyId: number): Observable<CompanyContact[]> {
    return this.http.get<CompanyContact[]>(`${API_BASE}/companies/${companyId}/contacts`);
  }

  createContact(companyId: number, data: CompanyContactData): Observable<CompanyContact> {
    return this.http.post<CompanyContact>(`${API_BASE}/companies/${companyId}/contacts`, data);
  }

  updateContact(
    companyId: number,
    contactId: number,
    data: CompanyContactData,
  ): Observable<CompanyContact> {
    return this.http.put<CompanyContact>(
      `${API_BASE}/companies/${companyId}/contacts/${contactId}`,
      data,
    );
  }

  /** Same endpoint as the contacts page (FR-31). */
  deleteContact(contactId: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE}/contacts/${contactId}`);
  }

  /** FR-32: address of the vCard of a contact, downloaded with the session cookie. */
  contactVcardUrl(contactId: number): string {
    return `${API_BASE}/contacts/${contactId}/vcard`;
  }

  /** FR-62: address of the calendar file of a reminder, downloaded with the session cookie. */
  reminderIcsUrl(companyId: number, reminderId: number): string {
    return `${API_BASE}/companies/${companyId}/reminders/${reminderId}/ics`;
  }

  attachments(companyId: number): Observable<CompanyAttachment[]> {
    return this.http.get<CompanyAttachment[]>(`${API_BASE}/companies/${companyId}/attachments`);
  }

  /** FR-80: one file per request. */
  addAttachment(companyId: number, file: File): Observable<CompanyAttachment> {
    const body = new FormData();
    body.append('file', file);
    return this.http.post<CompanyAttachment>(
      `${API_BASE}/companies/${companyId}/attachments`,
      body,
    );
  }

  attachmentUrl(companyId: number, attachmentId: number): string {
    return `${API_BASE}/companies/${companyId}/attachments/${attachmentId}/file`;
  }

  deleteAttachment(companyId: number, attachmentId: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE}/companies/${companyId}/attachments/${attachmentId}`);
  }

  /** Note types change rarely (admin tables): loaded once per session. */
  private noteTypes$?: Observable<NoteType[]>;

  noteTypes(): Observable<NoteType[]> {
    this.noteTypes$ ??= this.http
      .get<NoteType[]>(`${API_BASE}/notes/types`)
      .pipe(shareReplay({ bufferSize: 1, refCount: false }));
    return this.noteTypes$;
  }

  notes(companyId: number): Observable<CompanyNote[]> {
    return this.http.get<CompanyNote[]>(`${API_BASE}/companies/${companyId}/notes`);
  }

  createNote(companyId: number, data: CompanyNoteData): Observable<CompanyNote> {
    return this.http.post<CompanyNote>(`${API_BASE}/companies/${companyId}/notes`, data);
  }

  updateNote(companyId: number, noteId: number, data: CompanyNoteData): Observable<CompanyNote> {
    return this.http.put<CompanyNote>(`${API_BASE}/companies/${companyId}/notes/${noteId}`, data);
  }

  deleteNote(companyId: number, noteId: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE}/companies/${companyId}/notes/${noteId}`);
  }

  /** Reminder types and users change rarely: loaded once per session. */
  private reminderOptions$?: Observable<ReminderOptions>;

  reminderOptions(): Observable<ReminderOptions> {
    this.reminderOptions$ ??= this.http
      .get<ReminderOptions>(`${API_BASE}/reminders/options`)
      .pipe(shareReplay({ bufferSize: 1, refCount: false }));
    return this.reminderOptions$;
  }

  reminders(companyId: number): Observable<CompanyReminder[]> {
    return this.http.get<CompanyReminder[]>(`${API_BASE}/companies/${companyId}/reminders`);
  }

  createReminder(companyId: number, data: CompanyReminderData): Observable<CompanyReminder> {
    return this.http.post<CompanyReminder>(`${API_BASE}/companies/${companyId}/reminders`, data);
  }

  updateReminder(
    companyId: number,
    reminderId: number,
    data: CompanyReminderData,
  ): Observable<CompanyReminder> {
    return this.http.put<CompanyReminder>(
      `${API_BASE}/companies/${companyId}/reminders/${reminderId}`,
      data,
    );
  }

  /** FR-64: close or reopen a reminder. */
  setReminderClosed(
    companyId: number,
    reminderId: number,
    closed: boolean,
  ): Observable<CompanyReminder> {
    return this.http.put<CompanyReminder>(
      `${API_BASE}/companies/${companyId}/reminders/${reminderId}/state`,
      { closed },
    );
  }

  deleteReminder(companyId: number, reminderId: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE}/companies/${companyId}/reminders/${reminderId}`);
  }

  /** The product catalogue changes rarely (admin table): loaded once per session. */
  private proposalProducts$?: Observable<ProposalProduct[]>;

  proposalProducts(): Observable<ProposalProduct[]> {
    this.proposalProducts$ ??= this.http
      .get<ProposalProduct[]>(`${API_BASE}/proposals/products`)
      .pipe(shareReplay({ bufferSize: 1, refCount: false }));
    return this.proposalProducts$;
  }

  proposals(companyId: number): Observable<CompanyProposal[]> {
    return this.http.get<CompanyProposal[]>(`${API_BASE}/companies/${companyId}/proposals`);
  }

  createProposal(companyId: number, data: CompanyProposalData): Observable<CompanyProposal> {
    return this.http.post<CompanyProposal>(`${API_BASE}/companies/${companyId}/proposals`, data);
  }

  updateProposal(
    companyId: number,
    proposalId: number,
    data: CompanyProposalData,
  ): Observable<CompanyProposal> {
    return this.http.put<CompanyProposal>(
      `${API_BASE}/companies/${companyId}/proposals/${proposalId}`,
      data,
    );
  }

  /** FR-41: move to the next status; the invoice number can be given with "invoice". */
  changeProposalStatus(
    companyId: number,
    proposalId: number,
    status: 'order' | 'invoice',
    invoice?: string,
  ): Observable<CompanyProposal> {
    return this.http.put<CompanyProposal>(
      `${API_BASE}/companies/${companyId}/proposals/${proposalId}/status`,
      invoice === undefined ? { status } : { status, invoice },
    );
  }

  /** FR-42: invoice number of an invoiced proposal. */
  setProposalInvoice(
    companyId: number,
    proposalId: number,
    invoice: string,
  ): Observable<CompanyProposal> {
    return this.http.put<CompanyProposal>(
      `${API_BASE}/companies/${companyId}/proposals/${proposalId}/invoice`,
      { invoice },
    );
  }

  /** FR-40: address of the PDF of a proposal, opened in a new tab (session cookie). */
  proposalPdfUrl(companyId: number, proposalId: number, lang: 'it' | 'en' = 'it'): string {
    return `${API_BASE}/companies/${companyId}/proposals/${proposalId}/pdf?lang=${lang}`;
  }

  deleteProposal(companyId: number, proposalId: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE}/companies/${companyId}/proposals/${proposalId}`);
  }
}
