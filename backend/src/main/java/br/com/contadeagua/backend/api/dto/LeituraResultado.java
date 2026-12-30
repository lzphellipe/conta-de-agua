package br.com.contadeagua.backend.api.dto;

import java.util.UUID;

public record LeituraResultado(
        Long ligacaoId,
        boolean faturada,
        String mensagem,
        UUID faturaId,
        Integer consumoM3) {

    public static LeituraResultado rejeitada(Long ligacaoId, String mensagem) {
        return new LeituraResultado(ligacaoId, false, mensagem, null, null);
    }

    public static LeituraResultado faturada(Long ligacaoId, UUID faturaId, int consumoM3) {
        return new LeituraResultado(ligacaoId, true, null, faturaId, consumoM3);
    }
}
