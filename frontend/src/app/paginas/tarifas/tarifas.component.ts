import { CurrencyPipe } from '@angular/common';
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
import {
  CategoriaTarifaria,
  TarifaResponse,
} from '../../core/modelos/api.models';
import '../../core/localizacao';
import { mensagemErroApi } from '../../core/servicos/erro-api';
import { TarifaService } from '../../core/servicos/tarifa.service';

@Component({
  selector: 'app-tarifas',
  imports: [ReactiveFormsModule, CurrencyPipe],
  templateUrl: './tarifas.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class TarifasComponent {
  private readonly tarifaService = inject(TarifaService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly changeDetector = inject(ChangeDetectorRef);

  readonly categorias: CategoriaTarifaria[] = [
    'RESIDENCIAL',
    'SOCIAL',
    'COMERCIAL',
  ];
  readonly form = new FormGroup({
    categoria: new FormControl<CategoriaTarifaria>('RESIDENCIAL', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    possuiEsgoto: new FormControl(false, { nonNullable: true }),
    consumoM3: new FormControl<number | null>(null, {
      validators: [Validators.required, Validators.pattern(/^-?\d+$/)],
    }),
  });

  carregando = false;
  erro: string | null = null;
  resultado: TarifaResponse | null = null;

  calcular(): void {
    if (this.form.invalid || this.carregando) {
      this.form.markAllAsTouched();
      return;
    }

    this.erro = null;
    this.resultado = null;
    this.carregando = true;

    const dados = this.form.getRawValue();
    this.tarifaService
      .calcular({
        categoria: dados.categoria,
        possuiEsgoto: dados.possuiEsgoto,
        consumoM3: dados.consumoM3!,
      })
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
