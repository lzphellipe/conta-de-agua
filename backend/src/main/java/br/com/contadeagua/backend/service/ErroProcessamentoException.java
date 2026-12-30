package br.com.contadeagua.backend.service;

public class ErroProcessamentoException extends RuntimeException {

    public ErroProcessamentoException(String message) {
        super(message);
    }

    public ErroProcessamentoException(String message, Throwable cause) {
        super(message, cause);
    }
}
