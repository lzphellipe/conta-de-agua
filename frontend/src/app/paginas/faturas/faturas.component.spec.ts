import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  CanalEnvio,
  FaturaBatchRequest,
  FaturaBatchResponse,
} from '../../core/modelos/api.models';
import { FaturaService } from '../../core/servicos/fatura.service';
import { FaturasComponent } from './faturas.component';

const RESPOSTA: FaturaBatchResponse = {
  lidos: 3,
  faturados: 2,
  rejeitados: 1,
  codigoRetorno: 0,
  mensagemRetorno: null,
  resultados: [
    {
      ligacaoId: 100001,
      faturada: true,
      mensagem: null,
      faturaId: '11111111-1111-1111-1111-111111111111',
      consumoM3: 25,
      tipoLeitura: 'REAL',
    },
    {
      ligacaoId: 100005,
      faturada: true,
      mensagem: null,
      faturaId: '22222222-2222-2222-2222-222222222222',
      consumoM3: 15,
      tipoLeitura: 'ESTIMADA',
    },
    {
      ligacaoId: 100007,
      faturada: false,
      mensagem: 'LEITURA MENOR QUE A ANTERIOR',
      faturaId: null,
      consumoM3: null,
      tipoLeitura: null,
    },
  ],
};

describe('FaturasComponent', () => {
  let fixture: ComponentFixture<FaturasComponent>;
  let pagina: HTMLElement;
  let resposta: FaturaBatchResponse;
  let requestEnviada: FaturaBatchRequest | null;

  beforeEach(async () => {
    resposta = RESPOSTA;
    requestEnviada = null;
    await TestBed.configureTestingModule({
      imports: [FaturasComponent],
      providers: [
        {
          provide: FaturaService,
          useValue: {
            processar: (request: FaturaBatchRequest) => {
              requestEnviada = request;
              return of(resposta);
            },
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(FaturasComponent);
    pagina = fixture.nativeElement;
    fixture.detectChanges();
  });

  function processar(
    quantidadeTrailer: number | null,
    canalEnvio: CanalEnvio = 'CORREIO',
  ): void {
    fixture.componentInstance.form.setValue({
      referencia: '2026-11',
      vencimento: '2026-12-10',
      dataLeitura: '2026-11-30',
      quantidadeTrailer,
      canalEnvio,
      leituras: [
        { ligacaoId: 100001, leituraMedidor: 525, ocorrencia: 'NORMAL' },
      ],
    });
    fixture.componentInstance.processar();
    fixture.detectChanges();
  }

  it('começa em correio e envia o canal escolhido', () => {
    expect(
      pagina.querySelector<HTMLSelectElement>('#canal-envio')!.value,
    ).toBe('CORREIO');

    processar(3, 'EMAIL');

    expect(requestEnviada?.canalEnvio).toBe('EMAIL');
  });

  it('não mostra aviso quando o código é 0', () => {
    processar(3);

    expect(pagina.querySelector('#resultado-faturas-titulo')).not.toBeNull();
    expect(requestEnviada?.quantidadeTrailer).toBe(3);
    expect(pagina.querySelector('#aviso-retorno')).toBeNull();
  });

  it.each([
    {
      codigo: 4,
      mensagem: 'QUANTIDADE DIFERENTE DO TRAILER',
      quantidade: 9,
      motivo: /quantidade informada é diferente.*\(3\)/i,
    },
    {
      codigo: 8,
      mensagem: 'ARQUIVO SEM TRAILER',
      quantidade: null,
      motivo: /trailer não foi informada/i,
    },
  ])(
    'avisa no código $codigo que as faturas foram gravadas',
    ({ codigo, mensagem, quantidade, motivo }) => {
      resposta = {
        ...RESPOSTA,
        codigoRetorno: codigo,
        mensagemRetorno: mensagem,
      };

      processar(quantidade);

      const aviso = pagina.querySelector('#aviso-retorno');
      expect(aviso).not.toBeNull();
      expect(aviso!.textContent).toMatch(motivo);
      expect(aviso!.textContent).toMatch(/faturas[^.]*gravadas/i);
      expect(aviso!.textContent).not.toMatch(/não[^.]*gravadas/i);
      expect(pagina.querySelectorAll('tbody tr')).toHaveLength(3);
      expect(requestEnviada?.quantidadeTrailer ?? null).toBe(quantidade);
    },
  );

  it('não diz que faltam faturas quando o envio só repetiu leituras', () => {
    resposta = {
      ...RESPOSTA,
      faturados: 0,
      codigoRetorno: 8,
      mensagemRetorno: 'ARQUIVO SEM TRAILER',
    };

    processar(null);

    expect(pagina.querySelector('#aviso-retorno')!.textContent).toContain(
      'Nenhuma fatura nova foi gravada neste envio.',
    );
  });

  it('mostra o tipo de cada leitura: Real, Estimada e — na rejeitada', () => {
    processar(3);

    const linhas = Array.from(pagina.querySelectorAll('tbody tr'), (linha) =>
      Array.from(linha.querySelectorAll('td'), (celula) =>
        celula.textContent!.trim(),
      ),
    );
    // Acha a coluna pela linha da leitura real, sem depender do título dela.
    const coluna = linhas[0].indexOf('Real');

    expect(coluna).toBeGreaterThanOrEqual(0);
    expect(linhas.map((linha) => linha[coluna])).toEqual([
      'Real',
      'Estimada',
      '—',
    ]);
    expect(pagina.querySelectorAll('thead th')).toHaveLength(linhas[0].length);
  });

  it('explica no campo da quantidade o que ocorre se ficar vazio', () => {
    const campo = pagina.querySelector('#quantidade-trailer')!;
    const ajuda = pagina.querySelector(
      `#${campo.getAttribute('aria-describedby')}`,
    );

    expect(ajuda?.textContent).toMatch(/vazi|sem (a )?quantidade|em branco/i);
  });
});
