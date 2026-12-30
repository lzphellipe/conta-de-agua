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
import { ResultadoCortes } from '../../core/modelos/api.models';
import { mensagemErroApi } from '../../core/servicos/erro-api';
import { CorteService } from '../../core/servicos/corte.service';

@Component({
  selector: 'app-cortes',
  imports: [ReactiveFormsModule],
  templateUrl: './cortes.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class CortesComponent {
  private readonly corteService = inject(CorteService);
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
  resultado: ResultadoCortes | null = null;

  processar(): void {
    if (this.form.invalid || this.carregando) {
      this.form.markAllAsTouched();
      return;
    }

    this.erro = null;
    this.resultado = null;
    this.carregando = true;

    this.corteService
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
