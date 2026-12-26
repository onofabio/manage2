import { ChangeDetectionStrategy, Component, computed, signal } from '@angular/core';
import { TranslatePipe } from '@ngx-translate/core';

import { DeleteDialog } from '../../../shared/delete-dialog/delete-dialog';
import { Icon } from '../../../shared/icon/icon';
import { SettingsActions } from '../forms/settings-actions';
import { SettingsForm, toSettingsError } from '../forms/settings-form';
import { COLOUR_AREAS, LayoutColours, LayoutSettings } from '../settings.model';

/** FR-94: logo, colours and footer of the proposal PDF. The logo is saved as soon as chosen. */
@Component({
  selector: 'app-layout-settings',
  imports: [TranslatePipe, DeleteDialog, Icon, SettingsActions],
  templateUrl: './layout-settings.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class LayoutSettingsForm extends SettingsForm {
  protected readonly areas = COLOUR_AREAS;
  protected readonly previewUrl = this.service.previewUrl;

  protected readonly layout = signal<LayoutSettings | null>(null);
  protected readonly loadError = signal(false);
  protected readonly colours = signal<LayoutColours | null>(null);
  protected readonly footer = signal('');

  /** Changes with every new logo, or the browser would keep showing the old one. */
  private readonly logoVersion = signal(0);
  protected readonly logoUrl = computed(() => `${this.service.logoUrl}?v=${this.logoVersion()}`);
  protected readonly logoBusy = signal(false);
  protected readonly logoError = signal<string | null>(null);
  protected readonly deletingLogo = signal(false);

  constructor() {
    super();
    this.service.load().subscribe({
      next: ({ layout }) => this.show(layout),
      error: () => this.loadError.set(true),
    });
  }

  protected setColour(key: string, value: string): void {
    this.saved.set(false);
    this.colours.update((colours) => colours && { ...colours, [key]: value });
  }

  protected resetColours(): void {
    this.saved.set(false);
    this.colours.set(this.layout()!.default_colours);
  }

  protected setFooter(value: string): void {
    this.saved.set(false);
    this.footer.set(value);
  }

  protected save(event: Event): void {
    event.preventDefault();
    const data = { colours: this.colours()!, footer_text: this.footer() };
    this.run(this.service.saveLayout(data), (layout) => this.show(layout));
  }

  protected uploadLogo(input: HTMLInputElement): void {
    const file = input.files?.[0];
    input.value = ''; // the same file can be chosen again
    if (!file || this.logoBusy()) {
      return;
    }
    this.changeLogo(this.service.uploadLogo(file));
  }

  protected deleteLogo(): void {
    this.changeLogo(this.service.deleteLogo());
  }

  /** Colours and footer being edited are left alone. */
  private changeLogo(request: ReturnType<typeof this.service.deleteLogo>): void {
    this.logoBusy.set(true);
    this.logoError.set(null);
    request.subscribe({
      next: (layout) => {
        this.logoBusy.set(false);
        this.deletingLogo.set(false);
        this.logoVersion.update((n) => n + 1);
        this.layout.set(layout);
      },
      error: (err: unknown) => {
        this.logoBusy.set(false);
        this.logoError.set(toSettingsError(err).code);
      },
    });
  }

  private show(layout: LayoutSettings): void {
    this.layout.set(layout);
    this.colours.set(layout.colours);
    this.footer.set(layout.footer_text);
  }
}
