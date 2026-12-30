package br.com.contadeagua.backend.api;

import br.com.contadeagua.backend.api.dto.ErroApi;
import br.com.contadeagua.backend.service.ErroProcessamentoException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.time.Instant;
import java.util.List;

@RestControllerAdvice
public class ApiExceptionHandler {

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<ErroApi> tratarValidacao(MethodArgumentNotValidException exception) {
        List<String> detalhes = exception.getBindingResult()
                .getFieldErrors()
                .stream()
                .map(this::formatarErroCampo)
                .toList();
        return resposta(HttpStatus.BAD_REQUEST, "Requisição inválida", detalhes);
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public ResponseEntity<ErroApi> tratarCorpoInvalido(HttpMessageNotReadableException exception) {
        return resposta(HttpStatus.BAD_REQUEST, "Corpo ou formato de campo inválido", List.of());
    }

    @ExceptionHandler(ErroProcessamentoException.class)
    public ResponseEntity<ErroApi> tratarProcessamento(ErroProcessamentoException exception) {
        return resposta(HttpStatus.UNPROCESSABLE_ENTITY, exception.getMessage(), List.of());
    }

    @ExceptionHandler(DataIntegrityViolationException.class)
    public ResponseEntity<ErroApi> tratarConflito(DataIntegrityViolationException exception) {
        return resposta(HttpStatus.CONFLICT, "Conflito de integridade dos dados", List.of());
    }

    private String formatarErroCampo(FieldError erro) {
        return erro.getField() + ": " + erro.getDefaultMessage();
    }

    private ResponseEntity<ErroApi> resposta(
            HttpStatus status,
            String mensagem,
            List<String> detalhes) {
        ErroApi erro = new ErroApi(
                Instant.now(),
                status.value(),
                status.getReasonPhrase(),
                mensagem,
                detalhes);
        return ResponseEntity.status(status).body(erro);
    }
}
