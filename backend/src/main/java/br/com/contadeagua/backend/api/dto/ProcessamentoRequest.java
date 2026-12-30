package br.com.contadeagua.backend.api.dto;

import jakarta.validation.constraints.NotNull;

import java.time.LocalDate;

public record ProcessamentoRequest(@NotNull LocalDate dataProcessamento) {
}
