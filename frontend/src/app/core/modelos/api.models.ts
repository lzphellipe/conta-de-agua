export type OcorrenciaLeitura = 'NORMAL' | 'TROCA' | 'IMPEDIDA';
export type TipoLeitura = 'REAL' | 'ESTIMADA';
export type CanalEnvio = 'CORREIO' | 'EMAIL';
export type CategoriaTarifaria = 'RESIDENCIAL' | 'SOCIAL' | 'COMERCIAL';

export interface LeituraRequest {
  ligacaoId: number;
  leituraMedidor: number;
  ocorrencia: OcorrenciaLeitura;
}

export interface FaturaBatchRequest {
  referencia: string;
  vencimento: string;
  dataLeitura: string;
  leituras: LeituraRequest[];
  quantidadeTrailer?: number;
  canalEnvio: CanalEnvio;
}

export interface LeituraResultado {
  ligacaoId: number;
  faturada: boolean;
  mensagem: string | null;
  faturaId: string | null;
  consumoM3: number | null;
  tipoLeitura: TipoLeitura | null;
}

export interface FaturaBatchResponse {
  lidos: number;
  faturados: number;
  rejeitados: number;
  codigoRetorno: number;
  mensagemRetorno: string | null;
  resultados: LeituraResultado[];
}

export interface TarifaRequest {
  categoria: CategoriaTarifaria;
  possuiEsgoto: boolean;
  consumoM3: number;
}

export interface TarifaResponse {
  valorAgua: number;
  valorEsgoto: number;
  valorTotal: number;
  codigoRetorno: number;
}

export interface ProcessamentoRequest {
  dataProcessamento: string;
}

export interface ResultadoEncargos {
  faturasAtualizadas: number;
}

export interface ResultadoCortes {
  ligacoesCortadas: number;
  ligacaoIds: number[];
}

export interface PagamentoRequest {
  ligacaoId: number;
  referencia: string;
  valor: number;
  dataPagamento: string;
}

export interface PagamentoBatchRequest {
  pagamentos: PagamentoRequest[];
}

export interface PagamentoResultado {
  ligacaoId: number;
  referencia: string;
  baixado: boolean;
  mensagem: string | null;
  faturaId: string | null;
}

export interface PagamentoBatchResponse {
  pagamentosLidos: number;
  baixados: number;
  rejeitados: number;
  resultados: PagamentoResultado[];
}

export interface ErroApi {
  timestamp?: string;
  status?: number;
  erro?: string;
  mensagem?: string;
  detalhes?: string[];
}
