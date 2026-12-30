import {
  ChangeDetectionStrategy,
  ChangeDetectorRef,
  Component,
  DestroyRef,
  inject,
} from '@angular/core';
import {
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { finalize } from 'rxjs';
import { ResultadoEncargos } from '../../core/modelos/api.models';
import { mensagemErroApi } from '../../core/servicos/erro-api';
import { EncargoService } from '../../core/servicos/encargo.service';

@Component({
  selector: 'app-encargos',
  imports: [ReactiveFormsModule],
  templateUrl: './encargos.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class EncargosComponent {
  private readonly encargoService = inject(EncargoService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly changeDetector = inject(ChangeDetectorRef);

  readonly form = new FormGroup({
    dataProcessamento: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required],
    }),
  });

  carregando = false;
  erro: string | null = null;
  resultado: ResultadoEncargos | null = null;

  processar(): void {
    if (this.form.invalid || this.carregando) {
      this.form.markAllAsTouched();
      return;
    }

    this.erro = null;
    this.resultado = null;
    this.carregando = true;

    this.encargoService
      .processar(this.form.getRawValue())
      .pipe(
        takeUntilDestroyed(this.destroyRef),
        finalize(() => {
          this.carregando = false;
          this.changeDetector.markForCheck();
        }),
      )
      .subscribe({
        next: (resultado) => {
          this.resultado = resultado;
          this.changeDetector.markForCheck();
        },
        error: (erro: unknown) => {
          this.erro = mensagemErroApi(erro);
          this.changeDetector.markForCheck();
        },
      });
  }
}
