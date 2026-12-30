import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  ProcessamentoRequest,
  ResultadoCortes,
} from '../modelos/api.models';

@Injectable({ providedIn: 'root' })
export class CorteService {
  private readonly http = inject(HttpClient);

  processar(request: ProcessamentoRequest): Observable<ResultadoCortes> {
    return this.http.post<ResultadoCortes>(
      '/api/cortes/processar',
      request,
    );
  }
}
