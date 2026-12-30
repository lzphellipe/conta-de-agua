import {
  ChangeDetectionStrategy,
  ChangeDetectorRef,
  Component,
  DestroyRef,
  inject,
} from '@angular/core';
import {
  FormArray,
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
} from '@angular/forms';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { finalize } from 'rxjs';
import {
  CanalEnvio,
  FaturaBatchResponse,
  OcorrenciaLeitura,
  TipoLeitura,
} from '../../core/modelos/api.models';
import { mensagemErroApi } from '../../core/servicos/erro-api';
import { FaturaService } from '../../core/servicos/fatura.service';

type LeituraControls = {
  ligacaoId: FormControl<number | null>;
  leituraMedidor: FormControl<number | null>;
  ocorrencia: FormControl<OcorrenciaLeitura>;
};

@Component({
  selector: 'app-faturas',
  imports: [ReactiveFormsModule],
  templateUrl: './faturas.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class FaturasComponent {
  private readonly faturaService = inject(FaturaService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly changeDetector = inject(ChangeDetectorRef);

  readonly ocorrencias: OcorrenciaLeitura[] = ['NORMAL', 'TROCA', 'IMPEDIDA'];
  readonly rotulosTipoLeitura: Record<TipoLeitura, string> = {
    REAL: 'Real',
    ESTIMADA: 'Estimada',
  };
  readonly leituras = new FormArray<FormGroup<LeituraControls>>([
    this.novaLeitura(),
  ]);
  readonly form = new FormGroup({
    referencia: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    vencimento: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    dataLeitura: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    quantidadeTrailer: new FormControl<number | null>(null, [Validators.min(0)]),
    canalEnvio: new FormControl<CanalEnvio>('CORREIO', {
      nonNullable: true,
      validators: [Validators.required],
    }),
    leituras: this.leituras,
  });

  carregando = false;
  erro: string | null = null;
  resultado: FaturaBatchResponse | null = null;

  adicionarLeitura(): void {
    this.leituras.push(this.novaLeitura());
  }

  removerLeitura(indice: number): void {
    if (this.leituras.length > 1) {
      this.leituras.removeAt(indice);
    }
  }

  processar(): void {
    if (this.form.invalid || this.carregando) {
      this.form.markAllAsTouched();
      return;
    }

    const dados = this.form.getRawValue();
    const request = {
      referencia: dados.referencia,
      vencimento: dados.vencimento,
      dataLeitura: dados.dataLeitura,
      canalEnvio: dados.canalEnvio,
      leituras: dados.leituras.map((leitura) => ({
        ligacaoId: leitura.ligacaoId!,
        leituraMedidor: leitura.leituraMedidor!,
        ocorrencia: leitura.ocorrencia,
      })),
      ...(dados.quantidadeTrailer === null
        ? {}
        : { quantidadeTrailer: dados.quantidadeTrailer }),
    };

    this.erro = null;
    this.resultado = null;
    this.carregando = true;

    this.faturaService
      .processar(request)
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

  private novaLeitura(): FormGroup<LeituraControls> {
    return new FormGroup<LeituraControls>({
      ligacaoId: new FormControl<number | null>(null, [
        Validators.required,
      ]),
      leituraMedidor: new FormControl<number | null>(null, [
        Validators.required,
        Validators.min(0),
        Validators.max(9_999_999),
      ]),
      ocorrencia: new FormControl<OcorrenciaLeitura>('NORMAL', {
        nonNullable: true,
        validators: [Validators.required],
      }),
    });
  }
}
