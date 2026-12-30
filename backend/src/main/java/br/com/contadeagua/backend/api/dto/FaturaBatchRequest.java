package br.com.contadeagua.backend.api.dto;

import br.com.contadeagua.backend.domain.CanalEnvio;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;

import java.time.LocalDate;
import java.time.YearMonth;
import java.util.List;

public record FaturaBatchRequest(
        @NotNull YearMonth referencia,
        @NotNull LocalDate vencimento,
        @NotNull LocalDate dataLeitura,
        @NotEmpty List<@Valid LeituraRequest> leituras,
        Integer quantidadeTrailer,
        CanalEnvio canalEnvio) {

    /** Sem canal informado, a conta vai pelo correio. */
    public FaturaBatchRequest {
        canalEnvio = canalEnvio == null ? CanalEnvio.CORREIO : canalEnvio;
    }
}
