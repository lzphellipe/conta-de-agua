package br.com.contadeagua.backend.api.dto;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotEmpty;

import java.util.List;

public record PagamentoBatchRequest(@NotEmpty List<@Valid PagamentoRequest> pagamentos) {
}
