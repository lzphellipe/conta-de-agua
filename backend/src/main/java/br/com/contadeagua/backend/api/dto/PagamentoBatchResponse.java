package br.com.contadeagua.backend.api.dto;

import java.util.List;

public record PagamentoBatchResponse(
        int pagamentosLidos,
        int baixados,
        int rejeitados,
        List<PagamentoResultado> resultados) {
}
