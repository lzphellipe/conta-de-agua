package br.com.contadeagua.backend.api;

import br.com.contadeagua.backend.api.dto.TarifaRequest;
import br.com.contadeagua.backend.api.dto.TarifaResponse;
import br.com.contadeagua.backend.service.CalculoTarifario;
import br.com.contadeagua.backend.service.TarifaService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/tarifas")
public class TarifaController {

    private final TarifaService tarifaService;

    public TarifaController(TarifaService tarifaService) {
        this.tarifaService = tarifaService;
    }

    @PostMapping("/calcular")
    public TarifaResponse calcular(@Valid @RequestBody TarifaRequest request) {
        CalculoTarifario calculo = tarifaService.calcular(
                request.categoria(),
                request.possuiEsgoto(),
                request.consumoM3());
        return new TarifaResponse(
                calculo.valorAgua(),
                calculo.valorEsgoto(),
                calculo.valorTotal(),
                calculo.codigoRetorno());
    }
}
