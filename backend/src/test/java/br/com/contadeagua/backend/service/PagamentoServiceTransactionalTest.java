package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.api.dto.PagamentoBatchRequest;
import br.com.contadeagua.backend.api.dto.PagamentoRequest;
import br.com.contadeagua.backend.domain.CanalEnvio;
import br.com.contadeagua.backend.domain.CategoriaLigacao;
import br.com.contadeagua.backend.domain.Fatura;
import br.com.contadeagua.backend.domain.Ligacao;
import br.com.contadeagua.backend.domain.SituacaoFatura;
import br.com.contadeagua.backend.domain.SituacaoLigacao;
import br.com.contadeagua.backend.domain.TipoLeitura;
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
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertNull;

@SpringBootTest
class PagamentoServiceTransactionalTest {

    private static final Long LIGACAO_ID = 700001L;
    private static final YearMonth REFERENCIA = YearMonth.of(2026, 10);

    @Autowired
    private PagamentoService pagamentoService;

    @Autowired
    private LigacaoRepository ligacaoRepository;

    @Autowired
    private FaturaRepository faturaRepository;

    @BeforeEach
    void prepararDados() {
        faturaRepository.deleteAll();
        ligacaoRepository.deleteAll();
        Ligacao ligacao = ligacaoRepository.saveAndFlush(new Ligacao(
                LIGACAO_ID,
                "CLIENTE TESTE",
                CategoriaLigacao.RESIDENCIAL,
                SituacaoLigacao.ATIVA,
                false,
                100,
                LocalDate.of(2026, 10, 1)));
        faturaRepository.saveAndFlush(new Fatura(
                ligacao,
                REFERENCIA,
                LocalDate.of(2026, 11, 10),
                10,
                TipoLeitura.REAL,
                CanalEnvio.CORREIO,
                new BigDecimal("30.00"),
                new BigDecimal("0.00"),
                new BigDecimal("30.00")));
    }

    @AfterEach
    void limparDados() {
        faturaRepository.deleteAll();
        ligacaoRepository.deleteAll();
    }

    @Test
    void reverteTodoOLoteQuandoOcorreFalhaDepoisDeUmaBaixa() {
        PagamentoRequest pagamentoValido = new PagamentoRequest(
                LIGACAO_ID,
                REFERENCIA,
                new BigDecimal("30.00"),
                LocalDate.of(2026, 11, 1));
        PagamentoRequest pagamentoIncompleto = new PagamentoRequest(
                null,
                REFERENCIA,
                new BigDecimal("30.00"),
                LocalDate.of(2026, 11, 1));

        assertThrows(
                ErroProcessamentoException.class,
                () -> pagamentoService.baixar(new PagamentoBatchRequest(
                        List.of(pagamentoValido, pagamentoIncompleto))));

        Fatura fatura = faturaRepository
                .findByLigacao_IdAndReferencia(LIGACAO_ID, REFERENCIA)
                .orElseThrow();
        assertEquals(SituacaoFatura.ABERTA, fatura.getSituacao());
        assertNull(fatura.getDataPagamento());
        assertNull(fatura.getValorPago());
    }

    @Test
    void aceitaPagamentoMaiorQueODebitoEReligaQuandoNaoHaVencidas() {
        Ligacao ligacao = ligacaoRepository.findById(LIGACAO_ID).orElseThrow();
        ligacao.cortar();
        ligacaoRepository.saveAndFlush(ligacao);
        PagamentoRequest pagamento = new PagamentoRequest(
                LIGACAO_ID,
                REFERENCIA,
                new BigDecimal("35.00"),
                LocalDate.of(2026, 11, 1));

        var resposta = pagamentoService.baixar(new PagamentoBatchRequest(List.of(pagamento)));

        Fatura fatura = faturaRepository.findByLigacao_IdAndReferencia(LIGACAO_ID, REFERENCIA)
                .orElseThrow();
        Ligacao ligacaoAtualizada = ligacaoRepository.findById(LIGACAO_ID).orElseThrow();
        assertEquals(1, resposta.baixados());
        assertEquals(SituacaoFatura.PAGA, fatura.getSituacao());
        assertEquals(new BigDecimal("35.00"), fatura.getValorPago());
        assertEquals(SituacaoLigacao.ATIVA, ligacaoAtualizada.getSituacao());
    }
}
