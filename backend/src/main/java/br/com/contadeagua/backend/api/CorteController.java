package br.com.contadeagua.backend.api;

import br.com.contadeagua.backend.api.dto.ProcessamentoRequest;
import br.com.contadeagua.backend.api.dto.ResultadoCortes;
import br.com.contadeagua.backend.service.ProcessamentoFinanceiroService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/cortes")
public class CorteController {

    private final ProcessamentoFinanceiroService processamentoFinanceiroService;

    public CorteController(ProcessamentoFinanceiroService processamentoFinanceiroService) {
        this.processamentoFinanceiroService = processamentoFinanceiroService;
    }

    @PostMapping("/processar")
    public ResultadoCortes processar(@Valid @RequestBody ProcessamentoRequest request) {
        return processamentoFinanceiroService.processarCortes(request.dataProcessamento());
    }
}
