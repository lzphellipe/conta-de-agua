package br.com.contadeagua.backend.api;

import br.com.contadeagua.backend.api.dto.PagamentoBatchRequest;
import br.com.contadeagua.backend.api.dto.PagamentoBatchResponse;
import br.com.contadeagua.backend.service.PagamentoService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/pagamentos")
public class PagamentoController {

    private final PagamentoService pagamentoService;

    public PagamentoController(PagamentoService pagamentoService) {
        this.pagamentoService = pagamentoService;
    }

    @PostMapping("/baixar")
    public PagamentoBatchResponse baixar(@Valid @RequestBody PagamentoBatchRequest request) {
        return pagamentoService.baixar(request);
    }
}
