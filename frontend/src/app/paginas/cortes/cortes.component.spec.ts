import { TestBed } from '@angular/core/testing';
import { of } from 'rxjs';
import { describe, expect, it } from 'vitest';
import { CorteService } from '../../core/servicos/corte.service';
import { CortesComponent } from './cortes.component';

describe('CortesComponent', () => {
  async function processar(ligacaoIds: number[]): Promise<HTMLElement> {
    await TestBed.configureTestingModule({
      imports: [CortesComponent],
      providers: [
        {
          provide: CorteService,
          useValue: {
            processar: () =>
              of({ ligacoesCortadas: ligacaoIds.length, ligacaoIds }),
          },
        },
      ],
    }).compileComponents();
    const fixture = TestBed.createComponent(CortesComponent);
    fixture.componentInstance.form.setValue({
      dataProcessamento: '2026-12-15',
    });
    fixture.componentInstance.processar();
    fixture.detectChanges();
    return fixture.nativeElement;
  }

  it('avisa que o corte gerou ordem de serviço pendente', async () => {
    const pagina = await processar([100009]);

    expect(pagina.querySelector('#aviso-ordens')?.textContent).toContain(
      'ordem de serviço pendente',
    );
  });

  it('não fala em ordem de serviço quando nada foi cortado', async () => {
    const pagina = await processar([]);

    expect(pagina.querySelector('#aviso-ordens')).toBeNull();
  });
});
