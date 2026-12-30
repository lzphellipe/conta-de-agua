package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.domain.CategoriaLigacao;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;

@Service
public class TarifaService {

    private static final BigDecimal TARIFA_RESIDENCIAL_MINIMA = new BigDecimal("30.00");
    private static final BigDecimal TARIFA_RESIDENCIAL_MEDIA = new BigDecimal("4.55");
    private static final BigDecimal TARIFA_RESIDENCIAL_ALTA = new BigDecimal("7.85");
    private static final BigDecimal TARIFA_COMERCIAL_MINIMA = new BigDecimal("55.00");
    private static final BigDecimal TARIFA_COMERCIAL_EXCEDENTE = new BigDecimal("9.20");
    private static final BigDecimal DESCONTO_SOCIAL = new BigDecimal("0.50");
    private static final BigDecimal PERCENTUAL_ESGOTO = new BigDecimal("0.80");
    private static final BigDecimal ZERO = new BigDecimal("0.00");

    public CalculoTarifario calcular(String categoria, boolean possuiEsgoto, int consumoM3) {
        return calcular(CategoriaLigacao.fromValue(categoria), possuiEsgoto, consumoM3);
    }

    public CalculoTarifario calcular(CategoriaLigacao categoria, boolean possuiEsgoto, int consumoM3) {
        if (categoria == null) {
            return new CalculoTarifario(ZERO, ZERO, ZERO, 8);
        }

        BigDecimal agua;
        switch (categoria) {
            case RESIDENCIAL, SOCIAL -> agua = calcularResidencial(consumoM3);
            case COMERCIAL -> agua = calcularComercial(consumoM3);
            default -> {
                return new CalculoTarifario(ZERO, ZERO, ZERO, 8);
            }
        }

        if (categoria == CategoriaLigacao.SOCIAL && consumoM3 <= 20) {
            agua = agua.multiply(DESCONTO_SOCIAL);
        }
        agua = agua.setScale(2, RoundingMode.UNNECESSARY);

        BigDecimal esgoto = possuiEsgoto
                ? agua.multiply(PERCENTUAL_ESGOTO).setScale(2, RoundingMode.HALF_UP)
                : ZERO;
        BigDecimal total = agua.add(esgoto).setScale(2, RoundingMode.UNNECESSARY);
        return new CalculoTarifario(agua, esgoto, total, 0);
    }

    private BigDecimal calcularResidencial(int consumoM3) {
        BigDecimal agua = TARIFA_RESIDENCIAL_MINIMA;
        if (consumoM3 > 20) {
            agua = agua
                    .add(TARIFA_RESIDENCIAL_MEDIA.multiply(BigDecimal.TEN))
                    .add(TARIFA_RESIDENCIAL_ALTA.multiply(BigDecimal.valueOf((long) consumoM3 - 20)));
        } else if (consumoM3 > 10) {
            agua = agua.add(TARIFA_RESIDENCIAL_MEDIA.multiply(BigDecimal.valueOf(consumoM3 - 10L)));
        }
        return agua;
    }

    private BigDecimal calcularComercial(int consumoM3) {
        BigDecimal agua = TARIFA_COMERCIAL_MINIMA;
        if (consumoM3 > 10) {
            agua = agua.add(TARIFA_COMERCIAL_EXCEDENTE.multiply(BigDecimal.valueOf(consumoM3 - 10L)));
        }
        return agua;
    }
}
