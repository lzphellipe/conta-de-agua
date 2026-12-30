package br.com.contadeagua.backend.api.dto;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotNull;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;

public record PagamentoRequest(
        @NotNull Long ligacaoId,
        @NotNull YearMonth referencia,
        @NotNull @DecimalMin("0.00") BigDecimal valor,
        @NotNull LocalDate dataPagamento) {
}
