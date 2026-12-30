package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.domain.CategoriaLigacao;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;

import static org.junit.jupiter.api.Assertions.assertEquals;

class TarifaServiceTest {

    private final TarifaService tarifaService = new TarifaService();

    @Test
    void calculaLimitesDasFaixasResidenciais() {
        assertValorAgua(CategoriaLigacao.RESIDENCIAL, 10, "30.00");
        assertValorAgua(CategoriaLigacao.RESIDENCIAL, 11, "34.55");
        assertValorAgua(CategoriaLigacao.RESIDENCIAL, 20, "75.50");
        assertValorAgua(CategoriaLigacao.RESIDENCIAL, 21, "83.35");
        assertValorAgua(CategoriaLigacao.RESIDENCIAL, -1, "30.00");
    }

    @Test
    void aplicaDescontoSocialAteVinteUnidadesInclusive() {
        assertValorAgua(CategoriaLigacao.SOCIAL, 20, "37.75");
        assertValorAgua(CategoriaLigacao.SOCIAL, 21, "83.35");
    }

    @Test
    void calculaFaixaComercial() {
        assertValorAgua(CategoriaLigacao.COMERCIAL, 10, "55.00");
        assertValorAgua(CategoriaLigacao.COMERCIAL, 11, "64.20");
        assertValorAgua(CategoriaLigacao.COMERCIAL, -5, "55.00");
    }

    @Test
    void calculaEsgotoArredondadoEValorTotal() {
        CalculoTarifario calculo = tarifaService.calcular(CategoriaLigacao.RESIDENCIAL, true, 11);

        assertEquals(new BigDecimal("34.55"), calculo.valorAgua());
        assertEquals(new BigDecimal("27.64"), calculo.valorEsgoto());
        assertEquals(new BigDecimal("62.19"), calculo.valorTotal());
    }

    @Test
    void categoriaDesconhecidaRetornaCodigoOitoComValoresZerados() {
        CalculoTarifario calculo = tarifaService.calcular("X", true, 25);

        assertEquals(new BigDecimal("0.00"), calculo.valorAgua());
        assertEquals(new BigDecimal("0.00"), calculo.valorEsgoto());
        assertEquals(new BigDecimal("0.00"), calculo.valorTotal());
        assertEquals(8, calculo.codigoRetorno());
    }

    private void assertValorAgua(CategoriaLigacao categoria, int consumo, String esperado) {
        CalculoTarifario calculo = tarifaService.calcular(categoria, false, consumo);
        assertEquals(new BigDecimal(esperado), calculo.valorAgua());
        assertEquals(0, calculo.codigoRetorno());
    }
}
