package br.com.contadeagua.backend.repository;

import br.com.contadeagua.backend.domain.Fatura;
import br.com.contadeagua.backend.domain.SituacaoFatura;
import br.com.contadeagua.backend.domain.TipoLeitura;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.time.YearMonth;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface FaturaRepository extends JpaRepository<Fatura, UUID> {

    boolean existsByLigacao_IdAndReferencia(Long ligacaoId, YearMonth referencia);

    Optional<Fatura> findByLigacao_IdAndReferencia(Long ligacaoId, YearMonth referencia);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("""
            select f from Fatura f
            where f.ligacao.id = :ligacaoId
              and f.referencia = :referencia
            """)
    Optional<Fatura> buscarPorLigacaoEReferenciaComBloqueio(
            @Param("ligacaoId") Long ligacaoId,
            @Param("referencia") YearMonth referencia);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("""
            select f from Fatura f
            where f.situacao in :situacoes
              and f.vencimento < :data
            order by f.ligacao.id, f.referencia
            """)
    List<Fatura> buscarVencidasParaEncargos(
            @Param("situacoes") Collection<SituacaoFatura> situacoes,
            @Param("data") LocalDate data);

    List<Fatura> findBySituacaoAndVencimentoBefore(
            SituacaoFatura situacao,
            LocalDate vencimento);

    long countByLigacao_IdAndSituacao(Long ligacaoId, SituacaoFatura situacao);

    @Query("""
            select new br.com.contadeagua.backend.repository.HistoricoConsumo(
                coalesce(sum(f.consumoM3), 0L), count(f))
            from Fatura f
            where f.ligacao.id = :ligacaoId
              and f.tipoLeitura = :tipoLeitura
              and f.referencia >= :referenciaInicial
            """)
    HistoricoConsumo somarConsumo(
            @Param("ligacaoId") Long ligacaoId,
            @Param("tipoLeitura") TipoLeitura tipoLeitura,
            @Param("referenciaInicial") YearMonth referenciaInicial);
}
