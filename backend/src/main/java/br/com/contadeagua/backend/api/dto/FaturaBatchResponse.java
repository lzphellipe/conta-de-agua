package br.com.contadeagua.backend.api.dto;

import java.util.List;

public record FaturaBatchResponse(
        int lidos,
        int faturados,
        int rejeitados,
        int codigoRetorno,
        String mensagemRetorno,
        List<LeituraResultado> resultados) {
}
