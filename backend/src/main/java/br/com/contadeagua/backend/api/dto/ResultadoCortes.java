package br.com.contadeagua.backend.api.dto;

import java.util.List;

public record ResultadoCortes(int ligacoesCortadas, List<Long> ligacaoIds) {
}
