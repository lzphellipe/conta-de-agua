package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.domain.CategoriaLigacao;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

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

    // Água: 30,00 + (consumo - 10) * 4,55, vezes 0,50 até 20 m³. O COMPUTE sem ROUNDED
    // (cbl/AGUS020.cbl:46-48) corta a terceira casa: em 11 m³, 17,275 vira 17,27.
    // Esgoto: 80% da água já cortada, com ROUNDED (cbl/AGUS020.cbl:60-61).
    @ParameterizedTest(name = "social com {0} m3")
    @CsvSource({
            "0,  15.00, 12.00, 27.00",
            "1,  15.00, 12.00, 27.00",
            "2,  15.00, 12.00, 27.00",
            "3,  15.00, 12.00, 27.00",
            "4,  15.00, 12.00, 27.00",
            "5,  15.00, 12.00, 27.00",
            "6,  15.00, 12.00, 27.00",
            "7,  15.00, 12.00, 27.00",
            "8,  15.00, 12.00, 27.00",
            "9,  15.00, 12.00, 27.00",
            "10, 15.00, 12.00, 27.00",
            "11, 17.27, 13.82, 31.09",
            "12, 19.55, 15.64, 35.19",
            "13, 21.82, 17.46, 39.28",
            "14, 24.10, 19.28, 43.38",
            "15, 26.37, 21.10, 47.47",
            "16, 28.65, 22.92, 51.57",
            "17, 30.92, 24.74, 55.66",
            "18, 33.20, 26.56, 59.76",
            "19, 35.47, 28.38, 63.85",
            "20, 37.75, 30.20, 67.95",
            "21, 83.35, 66.68, 150.03"
    })
    void cortaATerceiraCasaDaAguaSocial(
            int consumo, BigDecimal agua, BigDecimal esgoto, BigDecimal total) {
        assertEquals(
                new CalculoTarifario(agua, new BigDecimal("0.00"), agua, 0),
                tarifaService.calcular(CategoriaLigacao.SOCIAL, false, consumo));
        assertEquals(
                new CalculoTarifario(agua, esgoto, total, 0),
                tarifaService.calcular(CategoriaLigacao.SOCIAL, true, consumo));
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
