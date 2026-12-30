package br.com.contadeagua.backend;

import org.flywaydb.core.Flyway;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

/** V3 em um banco H2 próprio que já tinha faturas, sem tocar no banco dos outros testes. */
class MigracaoCanalEnvioTest {

    @Test
    void faturaAntigaViraCorreioEOCanalPassaASerObrigatorio() {
        var banco = new DriverManagerDataSource(
                "jdbc:h2:mem:migracao-" + UUID.randomUUID() + ";DB_CLOSE_DELAY=-1", "sa", "");
        var jdbc = new JdbcTemplate(banco);
        try {
            Flyway.configure().dataSource(banco).target("2").load().migrate();
            jdbc.update("INSERT INTO ligacao VALUES"
                    + " (1, 'CLIENTE TESTE', 'RESIDENCIAL', 'ATIVA', FALSE, 0, DATE '2026-10-31')");
            inserir(jdbc, "2026-10", "", "");

            Flyway.configure().dataSource(banco).load().migrate();

            assertEquals("CORREIO", jdbc.queryForObject(
                    "SELECT canal_envio FROM fatura WHERE referencia = '2026-10'", String.class));
            inserir(jdbc, "2026-11", ", canal_envio", ", 'EMAIL'");
            assertThrows(DataIntegrityViolationException.class,
                    () -> inserir(jdbc, "2026-12", "", ""));
            assertThrows(DataIntegrityViolationException.class,
                    () -> inserir(jdbc, "2026-12", ", canal_envio", ", 'FAX'"));
        } finally {
            jdbc.execute("SHUTDOWN");
        }
    }

    private static void inserir(JdbcTemplate jdbc, String referencia, String coluna, String valor) {
        jdbc.update("INSERT INTO fatura (id, ligacao_id, referencia, vencimento, consumo_m3,"
                + " tipo_leitura, valor_agua, valor_esgoto, valor_multa, valor_juros, valor_total,"
                + " situacao" + coluna + ") VALUES (?, 1, ?, DATE '2026-12-10', 10, 'REAL',"
                + " 30, 0, 0, 0, 30, 'ABERTA'" + valor + ")", UUID.randomUUID(), referencia);
    }
}
