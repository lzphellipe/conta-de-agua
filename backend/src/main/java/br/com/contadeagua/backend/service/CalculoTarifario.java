package br.com.contadeagua.backend.service;

import java.math.BigDecimal;

public record CalculoTarifario(
        BigDecimal valorAgua,
        BigDecimal valorEsgoto,
        BigDecimal valorTotal,
        int codigoRetorno) {
}
