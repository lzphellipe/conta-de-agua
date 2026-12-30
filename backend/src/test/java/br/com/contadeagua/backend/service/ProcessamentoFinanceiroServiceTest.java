package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.api.dto.ResultadoCortes;
import br.com.contadeagua.backend.api.dto.ResultadoEncargos;
import br.com.contadeagua.backend.domain.CanalEnvio;
import br.com.contadeagua.backend.domain.CategoriaLigacao;
import br.com.contadeagua.backend.domain.Fatura;
import br.com.contadeagua.backend.domain.Ligacao;
import br.com.contadeagua.backend.domain.SituacaoFatura;
import br.com.contadeagua.backend.domain.SituacaoLigacao;
import br.com.contadeagua.backend.domain.TipoLeitura;
import br.com.contadeagua.backend.repository.FaturaRepository;
import br.com.contadeagua.backend.repository.LigacaoRepository;
import br.com.contadeagua.backend.repository.OrdemServicoRepository;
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

@SpringBootTest
class ProcessamentoFinanceiroServiceTest {

    private static final LocalDate DATA_PROCESSAMENTO = LocalDate.of(2026, 12, 1);

    @Autowired
    private ProcessamentoFinanceiroService processamentoService;

    @Autowired
    private FaturaRepository faturaRepository;

    @Autowired
    private LigacaoRepository ligacaoRepository;

    @Autowired
    private OrdemServicoRepository ordemServicoRepository;

    @BeforeEach
    void limparBanco() {
        faturaRepository.deleteAll();
        ordemServicoRepository.deleteAll();
        ligacaoRepository.deleteAll();
    }

    @AfterEach
    void limparDados() {
        faturaRepository.deleteAll();
        ordemServicoRepository.deleteAll();
        ligacaoRepository.deleteAll();
    }

    @Test
    void calculaEncargosEAtualizaFaturaAberta() {
        Ligacao ligacao = criarLigacao(810001L, CategoriaLigacao.RESIDENCIAL);
        Fatura fatura = new Fatura(
                ligacao,
                YearMonth.of(2026, 10),
                LocalDate.of(2026, 11, 29),
                10,
                TipoLeitura.REAL,
                CanalEnvio.CORREIO,
                new BigDecimal("100.00"),
                new BigDecimal("0.00"),
                new BigDecimal("100.00"));
        faturaRepository.saveAndFlush(fatura);

        ResultadoEncargos resultado = processamentoService.processarEncargos(DATA_PROCESSAMENTO);

        Fatura atualizada = faturaRepository.findByLigacao_IdAndReferencia(
                ligacao.getId(), YearMonth.of(2026, 10)).orElseThrow();
        assertEquals(1, resultado.faturasAtualizadas());
        assertEquals(SituacaoFatura.VENCIDA, atualizada.getSituacao());
        assertEquals(new BigDecimal("2.00"), atualizada.getValorMulta());
        assertEquals(new BigDecimal("0.06"), atualizada.getValorJuros());
        assertEquals(new BigDecimal("102.06"), atualizada.getValorTotal());
    }

    @Test
    void cortaSomenteLigacaoAtivaNaoSocialComDuasFaturasComMaisDeTrintaDias() {
        Ligacao elegivel = criarLigacao(810002L, CategoriaLigacao.RESIDENCIAL);
        Ligacao social = criarLigacao(810003L, CategoriaLigacao.SOCIAL);
        Ligacao comUmaFatura = criarLigacao(810004L, CategoriaLigacao.COMERCIAL);

        criarFaturaVencida(elegivel, YearMonth.of(2026, 8), LocalDate.of(2026, 10, 31));
        criarFaturaVencida(elegivel, YearMonth.of(2026, 9), LocalDate.of(2026, 10, 31));
        criarFaturaVencida(social, YearMonth.of(2026, 8), LocalDate.of(2026, 10, 31));
        criarFaturaVencida(social, YearMonth.of(2026, 9), LocalDate.of(2026, 10, 31));
        criarFaturaVencida(comUmaFatura, YearMonth.of(2026, 8), LocalDate.of(2026, 10, 31));
        criarFaturaVencida(comUmaFatura, YearMonth.of(2026, 9), LocalDate.of(2026, 11, 1));

        ResultadoCortes resultado = processamentoService.processarCortes(DATA_PROCESSAMENTO);

        assertEquals(1, resultado.ligacoesCortadas());
        assertEquals(List.of(elegivel.getId()), resultado.ligacaoIds());
        assertEquals(
                SituacaoLigacao.CORTADA,
                ligacaoRepository.findById(elegivel.getId()).orElseThrow().getSituacao());
        assertEquals(
                SituacaoLigacao.ATIVA,
                ligacaoRepository.findById(social.getId()).orElseThrow().getSituacao());
        assertEquals(
                SituacaoLigacao.ATIVA,
                ligacaoRepository.findById(comUmaFatura.getId()).orElseThrow().getSituacao());
        var ordens = ordemServicoRepository.findAll();
        assertEquals(1, ordens.size());
        assertEquals(elegivel.getId(), ordens.get(0).getLigacao().getId());
        assertEquals(DATA_PROCESSAMENTO, ordens.get(0).getDataSolicitacao());

        // Rodar de novo não corta nem abre outra ordem.
        assertEquals(0, processamentoService.processarCortes(DATA_PROCESSAMENTO).ligacoesCortadas());
        assertEquals(1, ordemServicoRepository.count());
    }

    private Ligacao criarLigacao(Long id, CategoriaLigacao categoria) {
        return ligacaoRepository.saveAndFlush(new Ligacao(
                id,
                "CLIENTE TESTE",
                categoria,
                SituacaoLigacao.ATIVA,
                false,
                100,
                LocalDate.of(2026, 10, 1)));
    }

    private void criarFaturaVencida(Ligacao ligacao, YearMonth referencia, LocalDate vencimento) {
        faturaRepository.saveAndFlush(new Fatura(
                ligacao,
                referencia,
                vencimento,
                10,
                TipoLeitura.REAL,
                CanalEnvio.CORREIO,
                new BigDecimal("30.00"),
                new BigDecimal("0.00"),
                new BigDecimal("30.00")));
        Fatura fatura = faturaRepository.findByLigacao_IdAndReferencia(ligacao.getId(), referencia)
                .orElseThrow();
        fatura.atualizarEncargos(
                new BigDecimal("0.00"),
                new BigDecimal("0.00"),
                new BigDecimal("30.00"));
        faturaRepository.saveAndFlush(fatura);
    }
}
