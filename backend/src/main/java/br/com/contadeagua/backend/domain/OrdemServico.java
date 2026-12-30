package br.com.contadeagua.backend.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;

import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "ordem_servico")
public class OrdemServico {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "ligacao_id", nullable = false)
    private Ligacao ligacao;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private TipoOrdemServico tipo;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private SituacaoOrdemServico situacao;

    @Column(name = "data_solicitacao", nullable = false)
    private LocalDate dataSolicitacao;

    protected OrdemServico() {
    }

    private OrdemServico(Ligacao ligacao, TipoOrdemServico tipo, LocalDate dataSolicitacao) {
        this.ligacao = ligacao;
        this.tipo = tipo;
        this.situacao = SituacaoOrdemServico.PENDENTE;
        this.dataSolicitacao = dataSolicitacao;
    }

    public static OrdemServico corte(Ligacao ligacao, LocalDate dataSolicitacao) {
        return new OrdemServico(ligacao, TipoOrdemServico.CORTE, dataSolicitacao);
    }

    public UUID getId() {
        return id;
    }

    public Ligacao getLigacao() {
        return ligacao;
    }

    public TipoOrdemServico getTipo() {
        return tipo;
    }

    public SituacaoOrdemServico getSituacao() {
        return situacao;
    }

    public LocalDate getDataSolicitacao() {
        return dataSolicitacao;
    }
}
