package br.com.contadeagua.backend;

import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.jdbc.core.JdbcTemplate;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;

/**
 * Roda pela API o mesmo lote de {@code dados/} e confere com o que o COBOL calcula.
 *
 * <p>Ordem: faturamento do mês (jcl/AGUMES.jcl, AGUB010) e depois o diário
 * (jcl/AGUDIA.jcl): baixa (AGUB040) e só então encargos e corte (AGUB030).
 *
 * <p>Os valores esperados foram calculados à mão a partir de {@code cbl/} e {@code cpy/}.
 *
 * <p>A ligação 100012 ficou fora da carga e do lote. Ela tem categoria X, e o banco novo
 * só aceita RESIDENCIAL, SOCIAL e COMERCIAL ({@code ck_ligacao_categoria}). No COBOL ela
 * era rejeitada com CATEGORIA SEM TARIFA. Sem ela o lote tem 12 leituras, e o trailer
 * passa de 13 para 12.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class LoteCobolTest {

    /** dados/LEITURAS.txt, sem a linha {@code 20001000120000020}. Layout em cpy/AGULEIT.cpy. */
    private static final List<String> LEITURAS = List.of(
            "12026112026-12-102026-11-30",
            "20001000010000525",
            "20001000020000225",
            "20001000030001345",
            "20001000040000843",
            "20001000050000000I",
            "20001000060000012T",
            "20001000070000610",
            "20001000080000340",
            "20001000110000000I",
            "20009999990000050",
            "20001000130000081",
            "20001000010000530",
            "90000012");

    /** dados/PAGTOS.txt. Layout em cpy/AGUPAGT.cpy. */
    private static final List<String> PAGTOS = List.of(
            "000100001202610000000095002026-12-14",
            "000100008202609000000072972026-12-14",
            "000100003202610000000239002026-12-14",
            "000100009202610000000050002026-12-14",
            "000100011202610000000030002026-12-14");

    /** dados/SYSIN.txt. */
    private static final String SYSIN = "2026-12-15";

    @Autowired
    private TestRestTemplate http;

    @Autowired
    private JdbcTemplate jdbc;

    /** dados/carga-inicial.sql no modelo novo. */
    @BeforeEach
    void carregarBanco() {
        limparBanco();
        ligacao(100001, "ANA CASA PADRAO", "RESIDENCIAL", "ATIVA", true, 500);
        ligacao(100002, "BRUNO TARIFA SOCIAL", "SOCIAL", "ATIVA", true, 210);
        ligacao(100003, "PADARIA DO CENTRO", "COMERCIAL", "ATIVA", false, 1320);
        ligacao(100004, "CARLA CONSUMO ALTO", "RESIDENCIAL", "ATIVA", true, 800);
        ligacao(100005, "DAVI PORTAO FECHADO", "RESIDENCIAL", "ATIVA", false, 90);
        ligacao(100006, "ELISA HIDROMETRO NOVO", "RESIDENCIAL", "ATIVA", true, 2990);
        ligacao(100007, "FABIO LEITURA ERRADA", "RESIDENCIAL", "ATIVA", true, 640);
        ligacao(100008, "GINA LIGACAO CORTADA", "RESIDENCIAL", "CORTADA", true, 330);
        ligacao(100009, "HUGO DEVE DOIS MESES", "RESIDENCIAL", "ATIVA", true, 700);
        ligacao(100010, "IRIS SOCIAL EM ATRASO", "SOCIAL", "ATIVA", false, 150);
        ligacao(100011, "JOAO SEM HISTORICO", "RESIDENCIAL", "ATIVA", false, 0);
        ligacao(100013, "LARA SOCIAL GASTA MUITO", "SOCIAL", "ATIVA", true, 60);

        fatura(100005, "2026-09", "2026-10-10", 14, "48.20", "0.00", "0.00", "0.00", "48.20",
                "PAGA", "2026-10-09", "48.20");
        fatura(100005, "2026-10", "2026-11-10", 17, "61.85", "0.00", "0.00", "0.00", "61.85",
                "PAGA", "2026-11-09", "61.85");
        fatura(100001, "2026-10", "2026-11-10", 15, "52.75", "42.20", "0.00", "0.00", "94.95",
                "ABERTA", null, null);
        fatura(100003, "2026-10", "2026-11-10", 30, "239.00", "0.00", "0.00", "0.00", "239.00",
                "PAGA", "2026-11-05", "239.00");
        fatura(100008, "2026-09", "2026-10-10", 12, "39.10", "31.28", "1.41", "1.18", "72.97",
                "VENCIDA", null, null);
        fatura(100009, "2026-09", "2026-10-10", 12, "39.10", "31.28", "0.00", "0.00", "70.38",
                "ABERTA", null, null);
        fatura(100009, "2026-10", "2026-11-10", 12, "39.10", "31.28", "0.00", "0.00", "70.38",
                "ABERTA", null, null);
        fatura(100010, "2026-09", "2026-10-10", 9, "15.00", "0.00", "0.00", "0.00", "15.00",
                "ABERTA", null, null);
        fatura(100010, "2026-10", "2026-11-10", 9, "15.00", "0.00", "0.00", "0.00", "15.00",
                "ABERTA", null, null);
        fatura(100006, "2026-10", "2026-12-20", 10, "30.00", "24.00", "0.00", "0.00", "54.00",
                "ABERTA", null, null);
    }

    @AfterEach
    void limparBanco() {
        jdbc.update("DELETE FROM fatura");
        jdbc.update("DELETE FROM ordem_servico");
        jdbc.update("DELETE FROM ligacao");
    }

    @Test
    void loteCompletoDaOMesmoResultadoDoCobol() {
        conferirFaturamento(postar("/api/faturas/processar", loteLeituras(true)));
        conferirBaixa(postar("/api/pagamentos/baixar", lotePagamentos()));
        conferirEncargosECorte(postar(
                "/api/encargos-e-cortes/processar", Map.of("dataProcessamento", SYSIN)));
    }

    @Test
    void canalDoLoteVaiParaCadaFaturaECorreioEOPadrao() {
        Map<String, Object> lote = loteLeituras(true);
        lote.put("canalEnvio", "EMAIL");
        postar("/api/faturas/processar", lote);
        assertEquals(List.of("EMAIL 8"), canaisDoMes());

        carregarBanco();
        postar("/api/faturas/processar", loteLeituras(true));
        assertEquals(List.of("CORREIO 8"), canaisDoMes());
    }

    @Test
    void canalDesconhecidoERecusadoSemGravarFatura() {
        for (Object canal : new Object[] {"FAX", "email", "", "1", 0, 1, true}) {
            Map<String, Object> lote = loteLeituras(true);
            lote.put("canalEnvio", canal);

            assertEquals(HttpStatus.BAD_REQUEST,
                    http.postForEntity("/api/faturas/processar", lote, String.class).getStatusCode(),
                    () -> "canal: " + canal);
            assertEquals(List.of(), faturasDoMes());
        }
    }

    @Test
    void loteSemTrailerDevolveOitoEGravaAsMesmasFaturas() {
        JsonNode resposta = postar("/api/faturas/processar", loteLeituras(false));

        assertEquals(8, resposta.path("codigoRetorno").asInt());
        assertEquals("ARQUIVO SEM TRAILER", resposta.path("mensagemRetorno").asText());
        assertEquals(FATURAS_DO_MES, faturasDoMes());
    }

    @Test
    void trailerDiferenteDevolveQuatroEGravaAsMesmasFaturas() {
        Map<String, Object> lote = loteLeituras(true);
        lote.put("quantidadeTrailer", 13);

        JsonNode resposta = postar("/api/faturas/processar", lote);

        assertEquals(4, resposta.path("codigoRetorno").asInt());
        assertEquals("QUANTIDADE DIFERENTE DO TRAILER", resposta.path("mensagemRetorno").asText());
        assertEquals(FATURAS_DO_MES, faturasDoMes());
    }

    /** ligação, vencimento, consumo, tipo, água, esgoto, multa, juros, total, situação. */
    private static final List<String> FATURAS_DO_MES = List.of(
            // 525 - 500 = 25: 30,00 + 10 * 4,55 + 5 * 7,85
            "100001 2026-12-10 25 REAL 114.75 91.80 0.00 0.00 206.55 ABERTA",
            // 225 - 210 = 15, social: 52,75 * 0,50 = 26,375, cortado
            "100002 2026-12-10 15 REAL 26.37 21.10 0.00 0.00 47.47 ABERTA",
            // 1345 - 1320 = 25, comercial: 55,00 + 15 * 9,20
            "100003 2026-12-10 25 REAL 193.00 0.00 0.00 0.00 193.00 ABERTA",
            // 843 - 800 = 43: 30,00 + 10 * 4,55 + 23 * 7,85
            "100004 2026-12-10 43 REAL 256.05 204.84 0.00 0.00 460.89 ABERTA",
            // impedida: média de 14 e 17 = 15,5, cortada para 15
            "100005 2026-12-10 15 ESTIMADA 52.75 0.00 0.00 0.00 52.75 ABERTA",
            // troca de hidrômetro: o consumo é o próprio medidor
            "100006 2026-12-10 12 REAL 39.10 31.28 0.00 0.00 70.38 ABERTA",
            // impedida sem histórico: 10
            "100011 2026-12-10 10 ESTIMADA 30.00 0.00 0.00 0.00 30.00 ABERTA",
            // 81 - 60 = 21, social acima de 20 não tem desconto
            "100013 2026-12-10 21 REAL 83.35 66.68 0.00 0.00 150.03 ABERTA");

    private void conferirFaturamento(JsonNode resposta) {
        assertEquals(12, resposta.path("lidos").asInt());
        assertEquals(8, resposta.path("faturados").asInt());
        assertEquals(4, resposta.path("rejeitados").asInt());
        assertEquals(0, resposta.path("codigoRetorno").asInt());
        assertFalse(resposta.hasNonNull("mensagemRetorno"));

        List<String> resultados = new ArrayList<>();
        for (JsonNode item : resposta.path("resultados")) {
            boolean faturada = item.path("faturada").asBoolean();
            assertEquals(faturada, item.hasNonNull("faturaId"));
            assertEquals(faturada, item.hasNonNull("consumoM3"));
            assertEquals(faturada, item.hasNonNull("tipoLeitura"));
            assertEquals(faturada, !item.hasNonNull("mensagem"));
            resultados.add(item.path("ligacaoId").asLong() + " " + (faturada
                    ? item.path("consumoM3").asInt() + " " + item.path("tipoLeitura").asText()
                    : item.path("mensagem").asText()));
        }
        assertEquals(List.of(
                "100001 25 REAL",
                "100002 15 REAL",
                "100003 25 REAL",
                "100004 43 REAL",
                "100005 15 ESTIMADA",
                "100006 12 REAL",
                "100007 LEITURA MENOR QUE A ANTERIOR",
                "100008 LIGACAO NAO ESTA ATIVA",
                "100011 10 ESTIMADA",
                "999999 LIGACAO NAO CADASTRADA",
                "100013 21 REAL",
                "100001 FATURA JA EMITIDA NA REFERENCIA"), resultados);

        assertEquals(FATURAS_DO_MES, faturasDoMes());
        assertEquals(18, jdbc.queryForObject("SELECT COUNT(*) FROM fatura", Integer.class));

        // Só leitura faturada e não impedida muda o medidor. A segunda leitura da 100001
        // (530) foi rejeitada, então fica 525.
        assertEquals(List.of(
                "100001 525 2026-11-30",
                "100002 225 2026-11-30",
                "100003 1345 2026-11-30",
                "100004 843 2026-11-30",
                "100005 90 2026-10-31",
                "100006 12 2026-11-30",
                "100007 640 2026-10-31",
                "100008 330 2026-10-31",
                "100009 700 2026-10-31",
                "100010 150 2026-10-31",
                "100011 0 2026-10-31",
                "100013 81 2026-11-30"),
                linhas("SELECT id, ultima_leitura, data_leitura FROM ligacao ORDER BY id"));
    }

    private void conferirBaixa(JsonNode resposta) {
        assertEquals(5, resposta.path("pagamentosLidos").asInt());
        assertEquals(2, resposta.path("baixados").asInt());
        assertEquals(3, resposta.path("rejeitados").asInt());

        List<String> resultados = new ArrayList<>();
        for (JsonNode item : resposta.path("resultados")) {
            resultados.add(item.path("ligacaoId").asLong() + " " + item.path("referencia").asText()
                    + " " + (item.path("baixado").asBoolean()
                    ? "BAIXADO" : item.path("mensagem").asText()));
        }
        assertEquals(List.of(
                "100001 2026-10 BAIXADO",
                "100008 2026-09 BAIXADO",
                "100003 2026-10 PAGAMENTO EM DUPLICIDADE",
                "100009 2026-10 VALOR MENOR QUE O DEVIDO",
                "100011 2026-10 FATURA NAO ENCONTRADA"), resultados);

        assertEquals(PAGAS, faturasPagas());
        // A 100008 pagou a única vencida e volta a ficar ativa antes do passo de corte.
        assertEquals(List.of(), linhas("SELECT id FROM ligacao WHERE situacao <> 'ATIVA'"));
    }

    /** ligação, referência, multa, juros, total, data do pagamento, valor pago. */
    private static final List<String> PAGAS = List.of(
            // pagou 95,00 por uma conta de 94,95: grava o valor recebido
            "100001 2026-10 0.00 0.00 94.95 2026-12-14 95.00",
            // a duplicidade não muda o pagamento original
            "100003 2026-10 0.00 0.00 239.00 2026-11-05 239.00",
            "100005 2026-09 0.00 0.00 48.20 2026-10-09 48.20",
            "100005 2026-10 0.00 0.00 61.85 2026-11-09 61.85",
            "100008 2026-09 1.41 1.18 72.97 2026-12-14 72.97");

    private void conferirEncargosECorte(JsonNode resposta) {
        // 8 faturas do mês e 2 de cada uma das ligações 100009 e 100010.
        assertEquals(12, resposta.path("faturasAtualizadas").asInt());
        assertEquals(1, resposta.path("ligacoesCortadas").asInt());

        // Multa: 2% da água mais esgoto, com ROUNDED. Juros: 0,033% por dia, cortado.
        // Dias até 2026-12-15: 5 (venc. 12-10), 35 (venc. 11-10) e 66 (venc. 10-10).
        assertEquals(List.of(
                "100001 2026-11 4.13 0.34 211.02 VENCIDA",
                "100002 2026-11 0.95 0.07 48.49 VENCIDA",
                "100003 2026-11 3.86 0.31 197.17 VENCIDA",
                "100004 2026-11 9.22 0.76 470.87 VENCIDA",
                // 52,75 * 0,02 = 1,055, arredondado para 1,06
                "100005 2026-11 1.06 0.08 53.89 VENCIDA",
                // vence em 2026-12-20: ainda não atrasou
                "100006 2026-10 0.00 0.00 54.00 ABERTA",
                "100006 2026-11 1.41 0.11 71.90 VENCIDA",
                "100009 2026-09 1.41 1.53 73.32 VENCIDA",
                "100009 2026-10 1.41 0.81 72.60 VENCIDA",
                "100010 2026-09 0.30 0.32 15.62 VENCIDA",
                "100010 2026-10 0.30 0.17 15.47 VENCIDA",
                "100011 2026-11 0.60 0.04 30.64 VENCIDA",
                "100013 2026-11 3.00 0.24 153.27 VENCIDA"),
                linhas("""
                        SELECT ligacao_id, referencia, valor_multa, valor_juros, valor_total, situacao
                          FROM fatura WHERE situacao <> 'PAGA' ORDER BY ligacao_id, referencia
                        """));
        assertEquals(PAGAS, faturasPagas());

        // Duas vencidas há mais de 30 dias cortam a 100009. A 100010 é social e não corta.
        assertEquals(
                List.of("100009 CORTADA"),
                linhas("SELECT id, situacao FROM ligacao WHERE situacao <> 'ATIVA'"));
        // No COBOL, a AGUX900 recebe a ligação e a data de processamento.
        assertEquals(
                List.of("100009 CORTE PENDENTE 2026-12-15"),
                linhas("SELECT ligacao_id, tipo, situacao, data_solicitacao FROM ordem_servico"));
    }

    private List<String> faturasDoMes() {
        return linhas("""
                SELECT ligacao_id, vencimento, consumo_m3, tipo_leitura, valor_agua, valor_esgoto,
                       valor_multa, valor_juros, valor_total, situacao
                  FROM fatura WHERE referencia = '2026-11' ORDER BY ligacao_id
                """);
    }

    private List<String> canaisDoMes() {
        return linhas("SELECT canal_envio, COUNT(*) FROM fatura WHERE referencia = '2026-11'"
                + " GROUP BY canal_envio");
    }

    private List<String> faturasPagas() {
        return linhas("""
                SELECT ligacao_id, referencia, valor_multa, valor_juros, valor_total,
                       data_pagamento, valor_pago
                  FROM fatura WHERE situacao = 'PAGA' ORDER BY ligacao_id, referencia
                """);
    }

    private List<String> linhas(String sql) {
        return jdbc.query(sql, (rs, numero) -> {
            List<String> colunas = new ArrayList<>();
            for (int i = 1; i <= rs.getMetaData().getColumnCount(); i++) {
                colunas.add(rs.getString(i));
            }
            return String.join(" ", colunas);
        });
    }

    private JsonNode postar(String caminho, Object corpo) {
        ResponseEntity<JsonNode> resposta = http.postForEntity(caminho, corpo, JsonNode.class);
        assertEquals(HttpStatus.OK, resposta.getStatusCode(), () -> "corpo: " + resposta.getBody());
        return resposta.getBody();
    }

    private static Map<String, Object> loteLeituras(boolean comTrailer) {
        Map<String, Object> lote = new LinkedHashMap<>();
        List<Map<String, Object>> leituras = new ArrayList<>();
        for (String registro : LEITURAS) {
            switch (registro.charAt(0)) {
                case '1' -> {
                    lote.put("referencia", referencia(registro.substring(1, 7)));
                    lote.put("vencimento", registro.substring(7, 17));
                    lote.put("dataLeitura", registro.substring(17, 27));
                }
                case '2' -> leituras.add(Map.of(
                        "ligacaoId", Long.parseLong(registro.substring(1, 10)),
                        "leituraMedidor", Integer.parseInt(registro.substring(10, 17)),
                        "ocorrencia", switch (registro.substring(17)) {
                            case "" -> "NORMAL";
                            case "T" -> "TROCA";
                            case "I" -> "IMPEDIDA";
                            default -> throw new IllegalArgumentException(registro);
                        }));
                case '9' -> {
                    if (comTrailer) {
                        lote.put("quantidadeTrailer", Integer.parseInt(registro.substring(1, 8)));
                    }
                }
                default -> throw new IllegalArgumentException(registro);
            }
        }
        lote.put("leituras", leituras);
        return lote;
    }

    private static Map<String, Object> lotePagamentos() {
        return Map.of("pagamentos", PAGTOS.stream()
                .map(registro -> Map.of(
                        "ligacaoId", Long.parseLong(registro.substring(0, 9)),
                        "referencia", referencia(registro.substring(9, 15)),
                        // PIC 9(09)V99: as duas últimas posições são centavos
                        "valor", new BigDecimal(registro.substring(15, 26)).movePointLeft(2),
                        "dataPagamento", registro.substring(26, 36)))
                .toList());
    }

    private static String referencia(String aaaamm) {
        return aaaamm.substring(0, 4) + "-" + aaaamm.substring(4);
    }

    private void ligacao(
            long id, String nome, String categoria, String situacao, boolean esgoto, int leitura) {
        jdbc.update("""
                INSERT INTO ligacao (id, nome_cliente, categoria, situacao, possui_esgoto,
                                     ultima_leitura, data_leitura)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """, id, nome, categoria, situacao, esgoto, leitura, LocalDate.of(2026, 10, 31));
    }

    /** Todas as faturas da carga têm IN_LEITURA 'R'. */
    private void fatura(
            long ligacaoId, String referencia, String vencimento, int consumo,
            String agua, String esgoto, String multa, String juros, String total,
            String situacao, String dataPagamento, String valorPago) {
        jdbc.update("""
                INSERT INTO fatura (id, ligacao_id, referencia, vencimento, consumo_m3, tipo_leitura,
                                    canal_envio, valor_agua, valor_esgoto, valor_multa, valor_juros, valor_total,
                                    situacao, data_pagamento, valor_pago)
                VALUES (?, ?, ?, ?, ?, 'REAL', 'CORREIO', ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                UUID.randomUUID(), ligacaoId, referencia, LocalDate.parse(vencimento), consumo,
                new BigDecimal(agua), new BigDecimal(esgoto), new BigDecimal(multa),
                new BigDecimal(juros), new BigDecimal(total), situacao,
                dataPagamento == null ? null : LocalDate.parse(dataPagamento),
                valorPago == null ? null : new BigDecimal(valorPago));
    }
}
