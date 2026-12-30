import { HttpErrorResponse } from '@angular/common/http';
import { ErroApi } from '../modelos/api.models';

export function mensagemErroApi(erro: unknown): string {
  if (!(erro instanceof HttpErrorResponse)) {
    return erro instanceof Error ? erro.message : String(erro);
  }

  const corpo: unknown = erro.error;
  if (corpo !== null && typeof corpo === 'object' && 'mensagem' in corpo) {
    const mensagem = (corpo as ErroApi).mensagem;
    if (typeof mensagem === 'string' && mensagem.length > 0) {
      return mensagem;
    }
  }

  return erro.message;
}
