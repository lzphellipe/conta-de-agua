package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.api.dto.FaturaBatchRequest;
import br.com.contadeagua.backend.api.dto.FaturaBatchResponse;
import br.com.contadeagua.backend.api.dto.LeituraRequest;
import br.com.contadeagua.backend.domain.CategoriaLigacao;
import br.com.contadeagua.backend.domain.Ligacao;
import br.com.contadeagua.backend.domain.OcorrenciaLeitura;
import br.com.contadeagua.backend.domain.SituacaoFatura;
import br.com.contadeagua.backend.domain.SituacaoLigacao;
import br.com.contadeagua.backend.repository.FaturaRepository;
import br.com.contadeagua.backend.repository.LigacaoRepository;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;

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
                1);

        FaturaBatchResponse resposta = faturaService.processar(request);

        var fatura = faturaRepository.findByLigacao_IdAndReferencia(LIGACAO_ID, REFERENCIA)
                .orElseThrow();
        var ligacao = ligacaoRepository.findById(LIGACAO_ID).orElseThrow();
        assertEquals(1, resposta.faturados());
        assertEquals(0, resposta.rejeitados());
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
                1);

        FaturaBatchResponse resposta = faturaService.processar(request);

        var fatura = faturaRepository.findByLigacao_IdAndReferencia(LIGACAO_ID, REFERENCIA)
                .orElseThrow();
        var ligacao = ligacaoRepository.findById(LIGACAO_ID).orElseThrow();
        assertEquals(1, resposta.faturados());
        assertEquals(10, fatura.getConsumoM3());
        assertEquals(100, ligacao.getUltimaLeitura());
        assertEquals(LocalDate.of(2026, 11, 1), ligacao.getDataLeitura());
    }
}
