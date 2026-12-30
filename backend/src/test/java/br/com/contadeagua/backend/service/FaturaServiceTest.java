package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.api.dto.FaturaBatchRequest;
import br.com.contadeagua.backend.api.dto.FaturaBatchResponse;
import br.com.contadeagua.backend.api.dto.LeituraRequest;
import br.com.contadeagua.backend.domain.CanalEnvio;
import br.com.contadeagua.backend.domain.CategoriaLigacao;
import br.com.contadeagua.backend.domain.Fatura;
import br.com.contadeagua.backend.domain.Ligacao;
import br.com.contadeagua.backend.domain.OcorrenciaLeitura;
import br.com.contadeagua.backend.domain.SituacaoFatura;
import br.com.contadeagua.backend.domain.SituacaoLigacao;
import br.com.contadeagua.backend.domain.TipoLeitura;
import br.com.contadeagua.backend.repository.FaturaRepository;
import br.com.contadeagua.backend.repository.LigacaoRepository;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;

@SpringBootTest
class FaturaServiceTest {

    private static final Long LIGACAO_ID = 820001L;
    private static final YearMonth REFERENCIA = YearMonth.of(2026, 12);

    @Autowired
    private FaturaService faturaService;

    @Autowired
    private FaturaRepository faturaRepository;

    @Autowired
    private LigacaoRepository ligacaoRepository;

    @BeforeEach
    void prepararLigacao() {
        faturaRepository.deleteAll();
        ligacaoRepository.deleteAll();
        ligacaoRepository.saveAndFlush(new Ligacao(
                LIGACAO_ID,
                "CLIENTE TESTE",
                CategoriaLigacao.RESIDENCIAL,
                SituacaoLigacao.ATIVA,
                false,
                100,
                LocalDate.of(2026, 11, 1)));
    }

    @AfterEach
    void limparDados() {
        faturaRepository.deleteAll();
        ligacaoRepository.deleteAll();
    }

    @Test
    void geraFaturaAbertaEAtualizaLeituraNaoImpedida() {
        FaturaBatchRequest request = new FaturaBatchRequest(
                REFERENCIA,
                LocalDate.of(2027, 1, 10),
                LocalDate.of(2026, 12, 31),
                List.of(new LeituraRequest(LIGACAO_ID, 115, OcorrenciaLeitura.NORMAL)),
                1, null);

        FaturaBatchResponse resposta = faturaService.processar(request);

        var fatura = faturaRepository.findByLigacao_IdAndReferencia(LIGACAO_ID, REFERENCIA)
                .orElseThrow();
        var ligacao = ligacaoRepository.findById(LIGACAO_ID).orElseThrow();
        assertEquals(1, resposta.faturados());
        assertEquals(0, resposta.rejeitados());
        assertEquals(0, resposta.codigoRetorno());
        assertNull(resposta.mensagemRetorno());
        assertEquals(TipoLeitura.REAL, fatura.getTipoLeitura());
        assertEquals(15, fatura.getConsumoM3());
        assertEquals(new BigDecimal("52.75"), fatura.getValorAgua());
        assertEquals(new BigDecimal("0.00"), fatura.getValorMulta());
        assertEquals(SituacaoFatura.ABERTA, fatura.getSituacao());
        assertNotNull(fatura.getId());
        assertEquals(115, ligacao.getUltimaLeitura());
        assertEquals(LocalDate.of(2026, 12, 31), ligacao.getDataLeitura());
    }

    @Test
    void leituraImpedidaUsaConsumoPadraoSemHistoricoESemAtualizarLigacao() {
        FaturaBatchRequest request = new FaturaBatchRequest(
                REFERENCIA,
                LocalDate.of(2027, 1, 10),
                LocalDate.of(2026, 12, 31),
                List.of(new LeituraRequest(LIGACAO_ID, 0, OcorrenciaLeitura.IMPEDIDA)),
                1, null);

        FaturaBatchResponse resposta = faturaService.processar(request);

        var fatura = faturaRepository.findByLigacao_IdAndReferencia(LIGACAO_ID, REFERENCIA)
                .orElseThrow();
        var ligacao = ligacaoRepository.findById(LIGACAO_ID).orElseThrow();
        assertEquals(1, resposta.faturados());
        assertEquals(10, fatura.getConsumoM3());
        assertEquals(TipoLeitura.ESTIMADA, fatura.getTipoLeitura());
        assertEquals(100, ligacao.getUltimaLeitura());
        assertEquals(LocalDate.of(2026, 11, 1), ligacao.getDataLeitura());
    }

    @Test
    void mediaDescartaAFracao() {
        // (15 + 16) / 2 = 15,5; WS-MEDIA é inteira (cbl/AGUB010.cbl:37).
        criarHistorico(YearMonth.of(2026, 10), 15, TipoLeitura.REAL);
        criarHistorico(YearMonth.of(2026, 11), 16, TipoLeitura.REAL);

        Fatura fatura = faturarImpedida();

        assertEquals(15, fatura.getConsumoM3());
        assertEquals(new BigDecimal("52.75"), fatura.getValorAgua());
    }

    @Test
    void mediaMenorQueUmUsaDez() {
        // (0 + 1) / 2 = 0,5, que vira 0 e cai no padrão 10 (cbl/AGUB010.cbl:148-149).
        criarHistorico(YearMonth.of(2026, 10), 0, TipoLeitura.REAL);
        criarHistorico(YearMonth.of(2026, 11), 1, TipoLeitura.REAL);

        assertEquals(10, faturarImpedida().getConsumoM3());
    }

    @Test
    void faturaEstimadaFicaForaDaMedia() {
        criarHistorico(YearMonth.of(2026, 10), 14, TipoLeitura.REAL);
        criarHistorico(YearMonth.of(2026, 11), 30, TipoLeitura.ESTIMADA);

        assertEquals(14, faturarImpedida().getConsumoM3());
    }

    @Test
    void historicoSoComEstimadasUsaDez() {
        criarHistorico(YearMonth.of(2026, 10), 30, TipoLeitura.ESTIMADA);
        criarHistorico(YearMonth.of(2026, 11), 40, TipoLeitura.ESTIMADA);

        assertEquals(10, faturarImpedida().getConsumoM3());
    }

    @Test
    void mediaComecaNaReferenciaDeUmAnoAntesInclusive() {
        // WS-REF-INICIAL = 202612 - 100 = 202512, comparada com >= (cbl/AGUB010.cbl:135-142).
        criarHistorico(YearMonth.of(2025, 11), 40, TipoLeitura.REAL);
        criarHistorico(YearMonth.of(2025, 12), 20, TipoLeitura.REAL);
        criarHistorico(YearMonth.of(2026, 11), 12, TipoLeitura.REAL);

        // Com 202511 a média seria 24; sem 202512 seria 12.
        assertEquals(16, faturarImpedida().getConsumoM3());
    }

    @ParameterizedTest
    @CsvSource({"NORMAL, REAL", "TROCA, REAL", "IMPEDIDA, ESTIMADA"})
    void gravaEDevolveOTipoDaLeitura(OcorrenciaLeitura ocorrencia, TipoLeitura esperado) {
        FaturaBatchResponse resposta = faturaService.processar(lote(115, ocorrencia, 1));

        assertEquals(esperado, resposta.resultados().get(0).tipoLeitura());
        assertEquals(esperado, buscarFatura().getTipoLeitura());
    }

    @Test
    void leituraRejeitadaNaoTemTipo() {
        // Medidor 99, anterior 100.
        FaturaBatchResponse resposta =
                faturaService.processar(lote(99, OcorrenciaLeitura.NORMAL, 1));

        assertEquals("LEITURA MENOR QUE A ANTERIOR", resposta.resultados().get(0).mensagem());
        assertNull(resposta.resultados().get(0).tipoLeitura());
        assertEquals(0, faturaRepository.count());
    }

    // cbl/AGUB010.cbl:220-230. Coluna vazia no CSV é null.
    @ParameterizedTest(name = "trailer {0} devolve {1}")
    @CsvSource({
            "1, 0,",
            "2, 4, QUANTIDADE DIFERENTE DO TRAILER",
            "0, 4, QUANTIDADE DIFERENTE DO TRAILER",
            " , 8, ARQUIVO SEM TRAILER"
    })
    void confereOTrailerEMantemAsFaturasGravadas(
            Integer quantidadeTrailer, int codigo, String mensagem) {
        FaturaBatchResponse resposta =
                faturaService.processar(lote(115, OcorrenciaLeitura.NORMAL, quantidadeTrailer));

        assertEquals(codigo, resposta.codigoRetorno());
        assertEquals(mensagem, resposta.mensagemRetorno());
        assertEquals(1, resposta.lidos());
        assertEquals(1, resposta.faturados());
        assertEquals(0, resposta.rejeitados());
        assertEquals(15, buscarFatura().getConsumoM3());
        assertEquals(
                115, ligacaoRepository.findById(LIGACAO_ID).orElseThrow().getUltimaLeitura());
    }

    private Fatura faturarImpedida() {
        faturaService.processar(lote(0, OcorrenciaLeitura.IMPEDIDA, 1));
        return buscarFatura();
    }

    private Fatura buscarFatura() {
        return faturaRepository.findByLigacao_IdAndReferencia(LIGACAO_ID, REFERENCIA)
                .orElseThrow();
    }

    private FaturaBatchRequest lote(
            int medidor, OcorrenciaLeitura ocorrencia, Integer quantidadeTrailer) {
        return new FaturaBatchRequest(
                REFERENCIA,
                LocalDate.of(2027, 1, 10),
                LocalDate.of(2026, 12, 31),
                List.of(new LeituraRequest(LIGACAO_ID, medidor, ocorrencia)),
                quantidadeTrailer, null);
    }

    private void criarHistorico(YearMonth referencia, int consumo, TipoLeitura tipo) {
        faturaRepository.saveAndFlush(new Fatura(
                ligacaoRepository.findById(LIGACAO_ID).orElseThrow(),
                referencia,
                referencia.plusMonths(1).atDay(10),
                consumo,
                tipo,
                CanalEnvio.CORREIO,
                new BigDecimal("30.00"),
                new BigDecimal("0.00"),
                new BigDecimal("30.00")));
    }
}
