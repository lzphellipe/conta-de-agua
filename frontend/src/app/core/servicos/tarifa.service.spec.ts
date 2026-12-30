import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { TarifaRequest, TarifaResponse } from '../modelos/api.models';
import { TarifaService } from './tarifa.service';

describe('TarifaService', () => {
  let service: TarifaService;
  let httpTestingController: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        TarifaService,
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    });
    service = TestBed.inject(TarifaService);
    httpTestingController = TestBed.inject(HttpTestingController);
  });

  afterEach(() => httpTestingController.verify());

  it('envia os dados para o endpoint de cálculo e retorna a resposta tipada', () => {
    const request: TarifaRequest = {
      categoria: 'RESIDENCIAL',
      possuiEsgoto: true,
      consumoM3: 10,
    };
    const response: TarifaResponse = {
      valorAgua: 30,
      valorEsgoto: 24,
      valorTotal: 54,
      codigoRetorno: 0,
    };
    let respostaRecebida: TarifaResponse | undefined;

    service.calcular(request).subscribe((resposta) => {
      respostaRecebida = resposta;
    });

    const requisicao = httpTestingController.expectOne('/api/tarifas/calcular');
    expect(requisicao.request.method).toBe('POST');
    expect(requisicao.request.body).toEqual(request);
    requisicao.flush(response);

    expect(respostaRecebida).toEqual(response);
  });
});
