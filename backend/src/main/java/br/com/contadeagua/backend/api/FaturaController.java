package br.com.contadeagua.backend.api;

import br.com.contadeagua.backend.api.dto.FaturaBatchRequest;
import br.com.contadeagua.backend.api.dto.FaturaBatchResponse;
import br.com.contadeagua.backend.service.FaturaService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/faturas")
public class FaturaController {

    private final FaturaService faturaService;

    public FaturaController(FaturaService faturaService) {
        this.faturaService = faturaService;
    }

    @PostMapping("/processar")
    public FaturaBatchResponse processar(@Valid @RequestBody FaturaBatchRequest request) {
        return faturaService.processar(request);
    }
}
