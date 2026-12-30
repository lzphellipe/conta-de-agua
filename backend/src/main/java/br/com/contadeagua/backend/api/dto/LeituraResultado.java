package br.com.contadeagua.backend.api.dto;

import br.com.contadeagua.backend.domain.TipoLeitura;

import java.util.UUID;

public record LeituraResultado(
        Long ligacaoId,
        boolean faturada,
        String mensagem,
        UUID faturaId,
        Integer consumoM3,
        TipoLeitura tipoLeitura) {

    public static LeituraResultado rejeitada(Long ligacaoId, String mensagem) {
        return new LeituraResultado(ligacaoId, false, mensagem, null, null, null);
    }

    public static LeituraResultado faturada(
            Long ligacaoId,
            UUID faturaId,
            int consumoM3,
            TipoLeitura tipoLeitura) {
        return new LeituraResultado(ligacaoId, true, null, faturaId, consumoM3, tipoLeitura);
    }
}
