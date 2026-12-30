import { ComponentFixture, TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { beforeEach, describe, expect, it } from 'vitest';
import {
  TarifaRequest,
  TarifaResponse,
} from '../../core/modelos/api.models';
import { TarifaService } from '../../core/servicos/tarifa.service';
import { TarifasComponent } from './tarifas.component';

describe('TarifasComponent', () => {
  let fixture: ComponentFixture<TarifasComponent>;
  let requestEnviada: TarifaRequest | null;

  beforeEach(async () => {
    requestEnviada = null;
    const resultado: TarifaResponse = {
      valorAgua: 30,
      valorEsgoto: 24,
      valorTotal: 54,
      codigoRetorno: 0,
    };

    await TestBed.configureTestingModule({
      imports: [TarifasComponent],
      providers: [
        {
          provide: TarifaService,
          useValue: {
            calcular: (request: TarifaRequest) => {
              requestEnviada = request;
              return of(resultado);
            },
          },
        },
      ],
    }).compileComponents();

    fixture = TestBed.createComponent(TarifasComponent);
    fixture.detectChanges();
  });

  it('envia o formulário tipado e apresenta o resultado da API', () => {
    fixture.componentInstance.form.setValue({
      categoria: 'SOCIAL',
      possuiEsgoto: true,
      consumoM3: 20,
    });

    fixture.componentInstance.calcular();
    fixture.detectChanges();

    expect(requestEnviada).toEqual({
      categoria: 'SOCIAL',
      possuiEsgoto: true,
      consumoM3: 20,
    });
    expect(
      fixture.nativeElement
        .querySelector('#resultado-tarifa-titulo')
        .textContent,
    ).toContain('Cálculo concluído');
    expect(fixture.nativeElement.textContent).toContain('54');
  });
});
