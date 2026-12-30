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
  PagamentoBatchResponse,
  PagamentoRequest,
} from '../../core/modelos/api.models';
import { mensagemErroApi } from '../../core/servicos/erro-api';
import { PagamentoService } from '../../core/servicos/pagamento.service';

type PagamentoControls = {
  ligacaoId: FormControl<number | null>;
  referencia: FormControl<string>;
  valor: FormControl<number | null>;
  dataPagamento: FormControl<string>;
};

@Component({
  selector: 'app-pagamentos',
  imports: [ReactiveFormsModule],
  templateUrl: './pagamentos.component.html',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class PagamentosComponent {
  private readonly pagamentoService = inject(PagamentoService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly changeDetector = inject(ChangeDetectorRef);

  readonly pagamentos = new FormArray<FormGroup<PagamentoControls>>([
    this.novoPagamento(),
  ]);
  readonly form = new FormGroup({ pagamentos: this.pagamentos });

  carregando = false;
  erro: string | null = null;
  resultado: PagamentoBatchResponse | null = null;

  adicionarPagamento(): void {
    this.pagamentos.push(this.novoPagamento());
  }

  removerPagamento(indice: number): void {
    if (this.pagamentos.length > 1) {
      this.pagamentos.removeAt(indice);
    }
  }

  baixar(): void {
    if (this.form.invalid || this.carregando) {
      this.form.markAllAsTouched();
      return;
    }

    const pagamentos: PagamentoRequest[] = this.form
      .getRawValue()
      .pagamentos.map((pagamento) => ({
        ligacaoId: pagamento.ligacaoId!,
        referencia: pagamento.referencia,
        valor: pagamento.valor!,
        dataPagamento: pagamento.dataPagamento,
      }));
    this.erro = null;
    this.resultado = null;
    this.carregando = true;

    this.pagamentoService
      .baixar({ pagamentos })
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

  private novoPagamento(): FormGroup<PagamentoControls> {
    return new FormGroup<PagamentoControls>({
      ligacaoId: new FormControl<number | null>(null, [Validators.required]),
      referencia: new FormControl('', {
        nonNullable: true,
        validators: [Validators.required],
      }),
      valor: new FormControl<number | null>(null, [
        Validators.required,
        Validators.min(0),
      ]),
      dataPagamento: new FormControl('', {
        nonNullable: true,
        validators: [Validators.required],
      }),
    });
  }
}
