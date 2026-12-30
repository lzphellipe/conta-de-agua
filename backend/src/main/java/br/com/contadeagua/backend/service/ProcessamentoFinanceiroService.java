package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.api.dto.ResultadoCortes;
import br.com.contadeagua.backend.api.dto.ResultadoEncargos;
import br.com.contadeagua.backend.api.dto.ResultadoEncargosECortes;
import br.com.contadeagua.backend.domain.CategoriaLigacao;
import br.com.contadeagua.backend.domain.Fatura;
import br.com.contadeagua.backend.domain.Ligacao;
import br.com.contadeagua.backend.domain.OrdemServico;
import br.com.contadeagua.backend.domain.SituacaoFatura;
import br.com.contadeagua.backend.domain.SituacaoLigacao;
import br.com.contadeagua.backend.repository.FaturaRepository;
import br.com.contadeagua.backend.repository.LigacaoRepository;
import br.com.contadeagua.backend.repository.OrdemServicoRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;
import java.util.ArrayList;
import java.util.EnumSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class ProcessamentoFinanceiroService {

    private static final BigDecimal PERCENTUAL_MULTA = new BigDecimal("0.02");
    private static final BigDecimal JUROS_DIARIO = new BigDecimal("0.00033");
    private static final RoundingMode ARREDONDAMENTO_ENCARGO = RoundingMode.DOWN;

    private final FaturaRepository faturaRepository;
    private final LigacaoRepository ligacaoRepository;
    private final OrdemServicoRepository ordemServicoRepository;

    public ProcessamentoFinanceiroService(
            FaturaRepository faturaRepository,
            LigacaoRepository ligacaoRepository,
            OrdemServicoRepository ordemServicoRepository) {
        this.faturaRepository = faturaRepository;
        this.ligacaoRepository = ligacaoRepository;
        this.ordemServicoRepository = ordemServicoRepository;
    }

    @Transactional
    public ResultadoEncargos processarEncargos(LocalDate dataProcessamento) {
        validarData(dataProcessamento);
        return new ResultadoEncargos(atualizarEncargos(dataProcessamento));
    }

    @Transactional
    public ResultadoCortes processarCortes(LocalDate dataProcessamento) {
        validarData(dataProcessamento);
        List<Long> ids = cortarLigacoes(dataProcessamento);
        return new ResultadoCortes(ids.size(), ids);
    }

    @Transactional
    public ResultadoEncargosECortes processarEncargosECortes(LocalDate dataProcessamento) {
        validarData(dataProcessamento);
        int faturasAtualizadas = atualizarEncargos(dataProcessamento);
        List<Long> ligacoesCortadas = cortarLigacoes(dataProcessamento);
        return new ResultadoEncargosECortes(faturasAtualizadas, ligacoesCortadas.size());
    }

    private int atualizarEncargos(LocalDate dataProcessamento) {
        List<Fatura> faturas = faturaRepository.buscarVencidasParaEncargos(
                EnumSet.of(SituacaoFatura.ABERTA, SituacaoFatura.VENCIDA),
                dataProcessamento);
        int atualizadas = 0;
        for (Fatura fatura : faturas) {
            long diasAtraso = ChronoUnit.DAYS.between(fatura.getVencimento(), dataProcessamento);
            BigDecimal base = fatura.getValorAgua().add(fatura.getValorEsgoto());
            BigDecimal multa = fatura.getValorMulta();
            if (fatura.getSituacao() == SituacaoFatura.ABERTA) {
                multa = base.multiply(PERCENTUAL_MULTA).setScale(2, RoundingMode.HALF_UP);
            }
            BigDecimal juros = base
                    .multiply(JUROS_DIARIO)
                    .multiply(BigDecimal.valueOf(diasAtraso))
                    .setScale(2, ARREDONDAMENTO_ENCARGO);
            BigDecimal total = base
                    .add(multa)
                    .add(juros)
                    .setScale(2, ARREDONDAMENTO_ENCARGO);
            fatura.atualizarEncargos(multa, juros, total);
            faturaRepository.saveAndFlush(fatura);
            atualizadas++;
        }
        return atualizadas;
    }

    private List<Long> cortarLigacoes(LocalDate dataProcessamento) {
        LocalDate limite = dataProcessamento.minusDays(30);
        List<Fatura> faturasElegiveis = faturaRepository.findBySituacaoAndVencimentoBefore(
                SituacaoFatura.VENCIDA,
                limite);
        Map<Long, Long> quantidadePorLigacao = new LinkedHashMap<>();
        for (Fatura fatura : faturasElegiveis) {
            quantidadePorLigacao.merge(fatura.getLigacao().getId(), 1L, Long::sum);
        }

        List<Long> cortadas = new ArrayList<>();
        for (Map.Entry<Long, Long> entrada : quantidadePorLigacao.entrySet()) {
            if (entrada.getValue() < 2) {
                continue;
            }
            Ligacao ligacao = ligacaoRepository.buscarPorIdComBloqueio(entrada.getKey()).orElse(null);
            if (ligacao == null
                    || ligacao.getSituacao() != SituacaoLigacao.ATIVA
                    || ligacao.getCategoria() == CategoriaLigacao.SOCIAL) {
                continue;
            }
            ligacao.cortar();
            ligacaoRepository.saveAndFlush(ligacao);
            ordemServicoRepository.saveAndFlush(OrdemServico.corte(ligacao, dataProcessamento));
            cortadas.add(ligacao.getId());
        }
        return cortadas;
    }

    private void validarData(LocalDate dataProcessamento) {
        if (dataProcessamento == null) {
            throw new ErroProcessamentoException("DATA DE PROCESSAMENTO NAO INFORMADA");
        }
    }
}
