package br.com.contadeagua.backend.repository;

import br.com.contadeagua.backend.domain.Ligacao;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface LigacaoRepository extends JpaRepository<Ligacao, Long> {

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select l from Ligacao l where l.id = :id")
    Optional<Ligacao> buscarPorIdComBloqueio(@Param("id") Long id);
}
