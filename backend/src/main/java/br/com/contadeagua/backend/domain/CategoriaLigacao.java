package br.com.contadeagua.backend.domain;

import java.util.Locale;

public enum CategoriaLigacao {
    RESIDENCIAL,
    SOCIAL,
    COMERCIAL;

    public static CategoriaLigacao fromValue(String value) {
        if (value == null) {
            return null;
        }
        return switch (value.trim().toUpperCase(Locale.ROOT)) {
            case "R", "RESIDENCIAL" -> RESIDENCIAL;
            case "S", "SOCIAL" -> SOCIAL;
            case "C", "COMERCIAL" -> COMERCIAL;
            default -> null;
        };
    }
}
