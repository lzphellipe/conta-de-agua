import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  PagamentoBatchRequest,
  PagamentoBatchResponse,
} from '../modelos/api.models';

@Injectable({ providedIn: 'root' })
export class PagamentoService {
  private readonly http = inject(HttpClient);

  baixar(request: PagamentoBatchRequest): Observable<PagamentoBatchResponse> {
    return this.http.post<PagamentoBatchResponse>(
      '/api/pagamentos/baixar',
      request,
    );
  }
}
