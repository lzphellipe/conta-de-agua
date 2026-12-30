package br.com.contadeagua.backend.api.dto;

import java.time.Instant;
import java.util.List;

public record ErroApi(
        Instant timestamp,
        int status,
        String erro,
        String mensagem,
        List<String> detalhes) {
}
