package br.com.contadeagua.backend.domain;

import com.fasterxml.jackson.annotation.JsonCreator;

public enum CanalEnvio {
    CORREIO,
    EMAIL;

    /** Só aceita o nome: sem isto, o Jackson aceita também a posição (0 ou 1). */
    @JsonCreator
    static CanalEnvio deNome(String nome) {
        return valueOf(nome);
    }
}
