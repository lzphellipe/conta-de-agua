import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  ProcessamentoRequest,
  ResultadoEncargos,
} from '../modelos/api.models';

@Injectable({ providedIn: 'root' })
export class EncargoService {
  private readonly http = inject(HttpClient);

  processar(request: ProcessamentoRequest): Observable<ResultadoEncargos> {
    return this.http.post<ResultadoEncargos>(
      '/api/encargos/processar',
      request,
    );
  }
}
