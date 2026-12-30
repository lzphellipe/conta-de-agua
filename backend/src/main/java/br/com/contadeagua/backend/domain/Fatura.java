package br.com.contadeagua.backend.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Convert;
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
import jakarta.persistence.UniqueConstraint;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.util.UUID;

@Entity
@Table(
        name = "fatura",
        uniqueConstraints = @UniqueConstraint(
                name = "uk_fatura_ligacao_referencia",
                columnNames = {"ligacao_id", "referencia"}))
public class Fatura {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(optional = false, fetch = FetchType.LAZY)
    @JoinColumn(name = "ligacao_id", nullable = false)
    private Ligacao ligacao;

    @Convert(converter = YearMonthAttributeConverter.class)
    @Column(nullable = false, length = 7)
    private YearMonth referencia;

    @Column(nullable = false)
    private LocalDate vencimento;

    @Column(name = "consumo_m3", nullable = false)
    private int consumoM3;

    @Enumerated(EnumType.STRING)
    @Column(name = "tipo_leitura", nullable = false, length = 10)
    private TipoLeitura tipoLeitura;

    @Enumerated(EnumType.STRING)
    @Column(name = "canal_envio", nullable = false, length = 10)
    private CanalEnvio canalEnvio;

    @Column(name = "valor_agua", nullable = false, precision = 9, scale = 2)
    private BigDecimal valorAgua;

    @Column(name = "valor_esgoto", nullable = false, precision = 9, scale = 2)
    private BigDecimal valorEsgoto;

    @Column(name = "valor_multa", nullable = false, precision = 9, scale = 2)
    private BigDecimal valorMulta;

    @Column(name = "valor_juros", nullable = false, precision = 9, scale = 2)
    private BigDecimal valorJuros;

    @Column(name = "valor_total", nullable = false, precision = 9, scale = 2)
    private BigDecimal valorTotal;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 10)
    private SituacaoFatura situacao;

    @Column(name = "data_pagamento")
    private LocalDate dataPagamento;

    @Column(name = "valor_pago", precision = 9, scale = 2)
    private BigDecimal valorPago;

    protected Fatura() {
    }

    public Fatura(
            Ligacao ligacao,
            YearMonth referencia,
            LocalDate vencimento,
            int consumoM3,
            TipoLeitura tipoLeitura,
            CanalEnvio canalEnvio,
            BigDecimal valorAgua,
            BigDecimal valorEsgoto,
            BigDecimal valorTotal) {
        this.ligacao = ligacao;
        this.referencia = referencia;
        this.vencimento = vencimento;
        this.consumoM3 = consumoM3;
        this.tipoLeitura = tipoLeitura;
        this.canalEnvio = canalEnvio;
        this.valorAgua = valorAgua;
        this.valorEsgoto = valorEsgoto;
        this.valorMulta = BigDecimal.ZERO.setScale(2);
        this.valorJuros = BigDecimal.ZERO.setScale(2);
        this.valorTotal = valorTotal;
        this.situacao = SituacaoFatura.ABERTA;
    }

    public void atualizarEncargos(BigDecimal multa, BigDecimal juros, BigDecimal total) {
        this.valorMulta = multa;
        this.valorJuros = juros;
        this.valorTotal = total;
        this.situacao = SituacaoFatura.VENCIDA;
    }

    public void baixar(LocalDate data, BigDecimal valor) {
        this.situacao = SituacaoFatura.PAGA;
        this.dataPagamento = data;
        this.valorPago = valor;
    }

    public UUID getId() {
        return id;
    }

    public Ligacao getLigacao() {
        return ligacao;
    }

    public YearMonth getReferencia() {
        return referencia;
    }

    public LocalDate getVencimento() {
        return vencimento;
    }

    public int getConsumoM3() {
        return consumoM3;
    }

    public TipoLeitura getTipoLeitura() {
        return tipoLeitura;
    }

    public CanalEnvio getCanalEnvio() {
        return canalEnvio;
    }

    public BigDecimal getValorAgua() {
        return valorAgua;
    }

    public BigDecimal getValorEsgoto() {
        return valorEsgoto;
    }

    public BigDecimal getValorMulta() {
        return valorMulta;
    }

    public BigDecimal getValorJuros() {
        return valorJuros;
    }

    public BigDecimal getValorTotal() {
        return valorTotal;
    }

    public SituacaoFatura getSituacao() {
        return situacao;
    }

    public LocalDate getDataPagamento() {
        return dataPagamento;
    }

    public BigDecimal getValorPago() {
        return valorPago;
    }
}
