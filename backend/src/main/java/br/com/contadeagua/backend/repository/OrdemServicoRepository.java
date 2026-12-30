package br.com.contadeagua.backend.repository;

import br.com.contadeagua.backend.domain.OrdemServico;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface OrdemServicoRepository extends JpaRepository<OrdemServico, UUID> {
}
