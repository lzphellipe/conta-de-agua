package br.com.contadeagua.backend.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import java.time.LocalDate;

@Entity
@Table(name = "ligacao")
public class Ligacao {

    @Id
    private Long id;

    @Column(name = "nome_cliente", nullable = false, length = 40)
    private String nomeCliente;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    private CategoriaLigacao categoria;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 20)
    private SituacaoLigacao situacao;

    @Column(name = "possui_esgoto", nullable = false)
    private boolean possuiEsgoto;

    @Column(name = "ultima_leitura", nullable = false)
    private int ultimaLeitura;

    @Column(name = "data_leitura", nullable = false)
    private LocalDate dataLeitura;

    protected Ligacao() {
    }

    public Ligacao(
            Long id,
            String nomeCliente,
            CategoriaLigacao categoria,
            SituacaoLigacao situacao,
            boolean possuiEsgoto,
            int ultimaLeitura,
            LocalDate dataLeitura) {
        this.id = id;
        this.nomeCliente = nomeCliente;
        this.categoria = categoria;
        this.situacao = situacao;
        this.possuiEsgoto = possuiEsgoto;
        this.ultimaLeitura = ultimaLeitura;
        this.dataLeitura = dataLeitura;
    }

    public void atualizarLeitura(int leitura, LocalDate data) {
        this.ultimaLeitura = leitura;
        this.dataLeitura = data;
    }

    public void cortar() {
        this.situacao = SituacaoLigacao.CORTADA;
    }

    public void religar() {
        if (this.situacao == SituacaoLigacao.CORTADA) {
            this.situacao = SituacaoLigacao.ATIVA;
        }
    }

    public Long getId() {
        return id;
    }

    public String getNomeCliente() {
        return nomeCliente;
    }

    public CategoriaLigacao getCategoria() {
        return categoria;
    }

    public SituacaoLigacao getSituacao() {
        return situacao;
    }

    public boolean isPossuiEsgoto() {
        return possuiEsgoto;
    }

    public int getUltimaLeitura() {
        return ultimaLeitura;
    }

    public LocalDate getDataLeitura() {
        return dataLeitura;
    }
}
