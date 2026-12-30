package br.com.contadeagua.backend.api;

import br.com.contadeagua.backend.api.dto.ProcessamentoRequest;
import br.com.contadeagua.backend.api.dto.ResultadoEncargos;
import br.com.contadeagua.backend.api.dto.ResultadoEncargosECortes;
import br.com.contadeagua.backend.service.ProcessamentoFinanceiroService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;

@RestController
@RequestMapping("/api")
public class EncargosController {

    private final ProcessamentoFinanceiroService processamentoFinanceiroService;

    public EncargosController(ProcessamentoFinanceiroService processamentoFinanceiroService) {
        this.processamentoFinanceiroService = processamentoFinanceiroService;
    }

    @PostMapping("/encargos/processar")
    public ResultadoEncargos processarEncargos(@Valid @RequestBody ProcessamentoRequest request) {
        return processamentoFinanceiroService.processarEncargos(request.dataProcessamento());
    }

    @PostMapping("/encargos-e-cortes/processar")
    public ResultadoEncargosECortes processarEncargosECortes(
            @Valid @RequestBody ProcessamentoRequest request) {
        return processamentoFinanceiroService.processarEncargosECortes(request.dataProcessamento());
    }
}
