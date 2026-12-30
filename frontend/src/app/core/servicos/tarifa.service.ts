import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  TarifaRequest,
  TarifaResponse,
} from '../modelos/api.models';

@Injectable({ providedIn: 'root' })
export class TarifaService {
  private readonly http = inject(HttpClient);

  calcular(request: TarifaRequest): Observable<TarifaResponse> {
    return this.http.post<TarifaResponse>('/api/tarifas/calcular', request);
  }
}
