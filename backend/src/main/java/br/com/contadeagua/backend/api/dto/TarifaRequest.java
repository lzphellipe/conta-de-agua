package br.com.contadeagua.backend.api.dto;

public record TarifaRequest(
        String categoria,
        boolean possuiEsgoto,
        int consumoM3) {
}
