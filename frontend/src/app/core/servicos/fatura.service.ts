import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import {
  FaturaBatchRequest,
  FaturaBatchResponse,
} from '../modelos/api.models';

@Injectable({ providedIn: 'root' })
export class FaturaService {
  private readonly http = inject(HttpClient);

  processar(request: FaturaBatchRequest): Observable<FaturaBatchResponse> {
    return this.http.post<FaturaBatchResponse>(
      '/api/faturas/processar',
      request,
    );
  }
}
