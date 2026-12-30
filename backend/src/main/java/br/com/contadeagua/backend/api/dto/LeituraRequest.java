package br.com.contadeagua.backend.api.dto;

import br.com.contadeagua.backend.domain.OcorrenciaLeitura;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotNull;

public record LeituraRequest(
        @NotNull Long ligacaoId,
        @NotNull @Min(0) @Max(9_999_999) Integer leituraMedidor,
        @NotNull OcorrenciaLeitura ocorrencia) {
}
