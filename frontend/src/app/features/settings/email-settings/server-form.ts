import {
  ChangeDetectionStrategy,
  Component,
  OnInit,
  computed,
  inject,
  input,
  signal,
} from '@angular/core';
import { NonNullableFormBuilder, ReactiveFormsModule } from '@angular/forms';
import { TranslatePipe } from '@ngx-translate/core';

import { SettingsActions } from '../forms/settings-actions';
import { SettingsField } from '../forms/settings-field';
import { SettingsForm } from '../forms/settings-form';
import { ServerKind, ServerSettings } from '../settings.model';

/** One email server. The saved password is never shown: only whether there is one. */
@Component({
  selector: 'app-server-form',
  imports: [ReactiveFormsModule, TranslatePipe, SettingsActions, SettingsField],
  templateUrl: './server-form.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class ServerForm extends SettingsForm implements OnInit {
  readonly kind = input.required<ServerKind>();
  readonly server = input.required<ServerSettings>();

  protected readonly isPec = computed(() => this.kind() === 'pec');
  protected readonly hasPassword = signal(false);
  protected readonly form = inject(NonNullableFormBuilder).group({
    host: '',
    port: '',
    ssl: false,
    username: '',
    password: '',
    remove_password: false,
    from_email: '',
  });

  ngOnInit(): void {
    this.show(this.server());
  }

  protected save(): void {
    const { host, port, ssl, username, password, remove_password, from_email } =
      this.form.getRawValue();
    const number = port.trim() === '' ? null : Number(port);
    if (number !== null && !(Number.isInteger(number) && number >= 1 && number <= 65535)) {
      this.fail({ code: 'invalid_port', field: 'port' });
      return;
    }
    const data = {
      host,
      port: number,
      username,
      password: password || (remove_password ? '' : null),
      ...(this.isPec() ? { from_email } : { ssl }),
    };
    this.run(this.service.saveServer(this.kind(), data), (server) => this.show(server));
  }

  private show(server: ServerSettings): void {
    this.hasPassword.set(server.has_password);
    this.form.reset({
      host: server.host,
      port: server.port === null ? '' : String(server.port),
      ssl: server.ssl ?? true,
      username: server.username,
      from_email: server.from_email ?? '',
    });
  }
}
