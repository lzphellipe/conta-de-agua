package br.com.contadeagua.backend.service;

import br.com.contadeagua.backend.api.dto.FaturaBatchRequest;
import br.com.contadeagua.backend.api.dto.FaturaBatchResponse;
import br.com.contadeagua.backend.api.dto.LeituraRequest;
import br.com.contadeagua.backend.api.dto.LeituraResultado;
import br.com.contadeagua.backend.domain.Fatura;
import br.com.contadeagua.backend.domain.Ligacao;
import br.com.contadeagua.backend.domain.OcorrenciaLeitura;
import br.com.contadeagua.backend.domain.SituacaoLigacao;
import br.com.contadeagua.backend.repository.FaturaRepository;
import br.com.contadeagua.backend.repository.LigacaoRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.YearMonth;
import java.util.ArrayList;
import java.util.List;

@Service
public class FaturaService {

    private static final BigDecimal CONSUMO_PADRAO_SEM_HISTORICO = BigDecimal.TEN;

    private final LigacaoRepository ligacaoRepository;
    private final FaturaRepository faturaRepository;
    private final TarifaService tarifaService;

    public FaturaService(
            LigacaoRepository ligacaoRepository,
            FaturaRepository faturaRepository,
            TarifaService tarifaService) {
        this.ligacaoRepository = ligacaoRepository;
        this.faturaRepository = faturaRepository;
        this.tarifaService = tarifaService;
    }

    @Transactional
    public FaturaBatchResponse processar(FaturaBatchRequest request) {
        if (request == null || request.leituras() == null) {
            throw new ErroProcessamentoException("Lote de leituras inválido");
        }

        List<LeituraResultado> resultados = new ArrayList<>();
        int faturados = 0;
        for (LeituraRequest leitura : request.leituras()) {
            validarLeitura(leitura);
            LeituraResultado resultado = processarLeitura(request, leitura);
            resultados.add(resultado);
            if (resultado.faturada()) {
                faturados++;
            }
        }
        int rejeitados = resultados.size() - faturados;
        int codigoRetorno = request.quantidadeTrailer() != null
                && request.quantidadeTrailer() != resultados.size() ? 4 : 0;
        return new FaturaBatchResponse(
                resultados.size(),
                faturados,
                rejeitados,
                codigoRetorno,
                resultados);
    }

    private LeituraResultado processarLeitura(FaturaBatchRequest request, LeituraRequest leitura) {
        Ligacao ligacao = ligacaoRepository.buscarPorIdComBloqueio(leitura.ligacaoId()).orElse(null);
        if (ligacao == null) {
            return LeituraResultado.rejeitada(leitura.ligacaoId(), "LIGACAO NAO CADASTRADA");
        }
        if (ligacao.getSituacao() != SituacaoLigacao.ATIVA) {
            return LeituraResultado.rejeitada(leitura.ligacaoId(), "LIGACAO NAO ESTA ATIVA");
        }

        ConsumoApurado apurado = apurarConsumo(request.referencia(), ligacao, leitura);
        if (apurado.mensagem() != null) {
            return LeituraResultado.rejeitada(leitura.ligacaoId(), apurado.mensagem());
        }

        CalculoTarifario calculo = tarifaService.calcular(
                ligacao.getCategoria(),
                ligacao.isPossuiEsgoto(),
                apurado.consumoM3());
        if (calculo.codigoRetorno() != 0) {
            return LeituraResultado.rejeitada(leitura.ligacaoId(), "CATEGORIA SEM TARIFA");
        }
        if (faturaRepository.existsByLigacao_IdAndReferencia(ligacao.getId(), request.referencia())) {
            return LeituraResultado.rejeitada(leitura.ligacaoId(), "FATURA JA EMITIDA NA REFERENCIA");
        }

        Fatura fatura = new Fatura(
                ligacao,
                request.referencia(),
                request.vencimento(),
                apurado.consumoM3(),
                calculo.valorAgua(),
                calculo.valorEsgoto(),
                calculo.valorTotal());
        Fatura salva = faturaRepository.saveAndFlush(fatura);

        if (leitura.ocorrencia() != OcorrenciaLeitura.IMPEDIDA) {
            ligacao.atualizarLeitura(leitura.leituraMedidor(), request.dataLeitura());
            ligacaoRepository.saveAndFlush(ligacao);
        }
        return LeituraResultado.faturada(
                leitura.ligacaoId(),
                salva.getId(),
                apurado.consumoM3());
    }

    private ConsumoApurado apurarConsumo(YearMonth referencia, Ligacao ligacao, LeituraRequest leitura) {
        if (leitura.ocorrencia() == OcorrenciaLeitura.IMPEDIDA) {
            YearMonth referenciaInicial = referencia.minusYears(1);
            Double media = faturaRepository.calcularConsumoMedio(ligacao.getId(), referenciaInicial);
            int consumo = media == null || media == 0.0d
                    ? CONSUMO_PADRAO_SEM_HISTORICO.intValue()
                    : BigDecimal.valueOf(media).setScale(0, RoundingMode.HALF_UP).intValueExact();
            return new ConsumoApurado(consumo, null);
        }
        if (leitura.ocorrencia() == OcorrenciaLeitura.TROCA) {
            return new ConsumoApurado(leitura.leituraMedidor(), null);
        }
        if (leitura.leituraMedidor() < ligacao.getUltimaLeitura()) {
            return new ConsumoApurado(0, "LEITURA MENOR QUE A ANTERIOR");
        }
        return new ConsumoApurado(leitura.leituraMedidor() - ligacao.getUltimaLeitura(), null);
    }

    private void validarLeitura(LeituraRequest leitura) {
        if (leitura == null || leitura.ligacaoId() == null
                || leitura.leituraMedidor() == null || leitura.ocorrencia() == null) {
            throw new ErroProcessamentoException("Registro de leitura incompleto");
        }
    }

    private record ConsumoApurado(int consumoM3, String mensagem) {
    }
}
