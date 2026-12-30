package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.api.dto.PagamentoBatchRequest;
import br.com.contadeagua.backend.api.dto.PagamentoBatchResponse;
import br.com.contadeagua.backend.api.dto.PagamentoRequest;
import br.com.contadeagua.backend.api.dto.PagamentoResultado;
import br.com.contadeagua.backend.domain.Fatura;
import br.com.contadeagua.backend.domain.Ligacao;
import br.com.contadeagua.backend.domain.SituacaoFatura;
import br.com.contadeagua.backend.domain.SituacaoLigacao;
import br.com.contadeagua.backend.repository.FaturaRepository;
import br.com.contadeagua.backend.repository.LigacaoRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;

@Service
public class PagamentoService {

    private final FaturaRepository faturaRepository;
    private final LigacaoRepository ligacaoRepository;

    public PagamentoService(
            FaturaRepository faturaRepository,
            LigacaoRepository ligacaoRepository) {
        this.faturaRepository = faturaRepository;
        this.ligacaoRepository = ligacaoRepository;
    }

    @Transactional
    public PagamentoBatchResponse baixar(PagamentoBatchRequest request) {
        if (request == null || request.pagamentos() == null) {
            throw new ErroProcessamentoException("Lote de pagamentos inválido");
        }
        List<PagamentoResultado> resultados = new ArrayList<>();
        int baixados = 0;
        for (PagamentoRequest pagamento : request.pagamentos()) {
            validarPagamento(pagamento);
            PagamentoResultado resultado = baixarPagamento(pagamento);
            resultados.add(resultado);
            if (resultado.baixado()) {
                baixados++;
            }
        }
        return new PagamentoBatchResponse(
                resultados.size(),
                baixados,
                resultados.size() - baixados,
                resultados);
    }

    private PagamentoResultado baixarPagamento(PagamentoRequest pagamento) {
        String referencia = pagamento.referencia().toString();
        Ligacao ligacao = ligacaoRepository.buscarPorIdComBloqueio(pagamento.ligacaoId()).orElse(null);
        if (ligacao == null) {
            return PagamentoResultado.rejeitado(
                    pagamento.ligacaoId(), referencia, "FATURA NAO ENCONTRADA");
        }

        Fatura fatura = faturaRepository.buscarPorLigacaoEReferenciaComBloqueio(
                pagamento.ligacaoId(),
                pagamento.referencia()).orElse(null);
        if (fatura == null) {
            return PagamentoResultado.rejeitado(
                    pagamento.ligacaoId(), referencia, "FATURA NAO ENCONTRADA");
        }
        if (fatura.getSituacao() == SituacaoFatura.PAGA) {
            return PagamentoResultado.rejeitado(
                    pagamento.ligacaoId(), referencia, "PAGAMENTO EM DUPLICIDADE");
        }
        if (pagamento.valor().compareTo(fatura.getValorTotal()) < 0) {
            return PagamentoResultado.rejeitado(
                    pagamento.ligacaoId(), referencia, "VALOR MENOR QUE O DEVIDO");
        }

        fatura.baixar(pagamento.dataPagamento(), pagamento.valor());
        faturaRepository.saveAndFlush(fatura);

        long faturasVencidas = faturaRepository.countByLigacao_IdAndSituacao(
                ligacao.getId(),
                SituacaoFatura.VENCIDA);
        if (faturasVencidas == 0 && ligacao.getSituacao() == SituacaoLigacao.CORTADA) {
            ligacao.religar();
            ligacaoRepository.saveAndFlush(ligacao);
        }
        return PagamentoResultado.baixado(ligacao.getId(), referencia, fatura.getId());
    }

    private void validarPagamento(PagamentoRequest pagamento) {
        if (pagamento == null
                || pagamento.ligacaoId() == null
                || pagamento.referencia() == null
                || pagamento.valor() == null
                || pagamento.dataPagamento() == null) {
            throw new ErroProcessamentoException("Registro de pagamento incompleto");
        }
        if (pagamento.valor().signum() < 0) {
            throw new ErroProcessamentoException("Valor de pagamento não pode ser negativo");
        }
    }
}
