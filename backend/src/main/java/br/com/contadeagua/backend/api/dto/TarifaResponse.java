package br.com.contadeagua.backend.api.dto;

import java.math.BigDecimal;

public record TarifaResponse(
        BigDecimal valorAgua,
        BigDecimal valorEsgoto,
        BigDecimal valorTotal,
        int codigoRetorno) {
}
