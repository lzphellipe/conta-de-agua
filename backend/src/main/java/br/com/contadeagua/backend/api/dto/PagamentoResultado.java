package br.com.contadeagua.backend.api.dto;

import java.util.UUID;

public record PagamentoResultado(
        Long ligacaoId,
        String referencia,
        boolean baixado,
        String mensagem,
        UUID faturaId) {

    public static PagamentoResultado rejeitado(Long ligacaoId, String referencia, String mensagem) {
        return new PagamentoResultado(ligacaoId, referencia, false, mensagem, null);
    }

    public static PagamentoResultado baixado(Long ligacaoId, String referencia, UUID faturaId) {
        return new PagamentoResultado(ligacaoId, referencia, true, null, faturaId);
    }
}
