"""Leitor de Java, com os mapeadores XML do MyBatis.

Separa o fonte em símbolos e acompanha chaves e parênteses; não compila nem abre as
dependências. O tipo de uma variável vem da declaração no próprio arquivo. O que
só se resolve olhando outro arquivo (repositório -> entidade -> tabela) fica para o índice.
"""
import html
import re

from .comum import analisar_sql, espacos

NOME_LEITOR = "java"
EXTENSOES = (".java", ".xml")
SENSIVEL = True
PARAGRAFOS_TECNICOS = [r"\.(?:equals|hashCode|toString)$"]

PALAVRAS = set("""abstract assert break case catch class const continue default do else enum extends final
finally for goto if implements import instanceof interface native new package private protected public return
static strictfp super switch synchronized this throw throws transient try void volatile while""".split())
MODIFICADORES = set("""public private protected static final abstract native synchronized transient volatile
strictfp default sealed non-sealed""".split())
PRIMITIVOS_NUM = set("""int long short byte double float Integer Long Short Byte Double Float BigDecimal BigInteger
Money MonetaryAmount AtomicInteger AtomicLong Number""".split())
BIGNUM = {"BigDecimal", "BigInteger", "Money", "MonetaryAmount"}
JDK = PRIMITIVOS_NUM | set("""String StringBuilder StringBuffer Object Boolean boolean char Character List Set Map
Collection ArrayList LinkedList HashMap LinkedHashMap TreeMap HashSet LinkedHashSet TreeSet Queue Deque Iterator Iterable
Optional Stream Collectors Arrays Collections Objects Math Date Calendar LocalDate LocalDateTime LocalTime Instant
ZonedDateTime OffsetDateTime ZoneId Duration Period DateTimeFormatter SimpleDateFormat DecimalFormat NumberFormat Locale UUID
System Thread Runnable Executors ExecutorService CompletableFuture Pattern Matcher File Files Path Paths InputStream
OutputStream Reader Writer Scanner ResultSet PreparedStatement Statement Connection CallableStatement Exception Throwable
Class Enum Void Function Supplier Consumer Predicate BiFunction HttpServletRequest HttpServletResponse HttpSession Model
ModelMap ModelAndView RedirectAttributes BindingResult Errors ResponseEntity Logger Log LoggerFactory LogFactory
ObjectMapper JsonNode Gson Lock ReentrantLock ConcurrentHashMap ConcurrentMap AtomicBoolean AtomicReference
StringUtils CollectionUtils Environment ApplicationContext""".split())
CONSTRAINTS = set("""NotNull NotBlank NotEmpty Size Min Max DecimalMin DecimalMax Pattern Email Positive PositiveOrZero
Negative NegativeOrZero Past PastOrPresent Future FutureOrPresent Digits AssertTrue AssertFalse Length Range
CPF CNPJ CreditCardNumber URL Null""".split())
AUTORIZACAO = {"PreAuthorize", "PostAuthorize", "Secured", "RolesAllowed", "PermitAll", "DenyAll"}
HTTP = {"GetMapping": "GET", "PostMapping": "POST", "PutMapping": "PUT", "DeleteMapping": "DELETE", "PatchMapping": "PATCH",
        "GET": "GET", "POST": "POST", "PUT": "PUT", "DELETE": "DELETE", "PATCH": "PATCH", "HEAD": "HEAD"}
GATILHOS = {"Scheduled": "AGENDA", "Schedule": "AGENDA", "KafkaListener": "FILA", "JmsListener": "FILA", "RabbitListener": "FILA",
            "SqsListener": "FILA", "StreamListener": "FILA", "EventListener": "EVENTO", "TransactionalEventListener": "EVENTO",
            "Incoming": "FILA", "MessageMapping": "FILA"}
SQL_ANOT = {"Query", "NamedQuery", "NamedNativeQuery", "Select", "Insert", "Update", "Delete", "NativeQuery", "SQLInsert",
            "SQLUpdate", "SQLDelete", "SqlQuery", "SqlUpdate", "Formula", "SQLRestriction", "Where", "Subselect"}
T_JDBC = re.compile(r"(?:JdbcTemplate|JdbcOperations|JdbcClient|DatabaseClient|SqlSession|QueryRunner)$")
T_DADO = re.compile(r"(?:Repository|Repositories|Repo|Dao|DAO|EntityManager|MongoTemplate|MongoOperations|RedisTemplate|"
                    r"SimpleJdbcInsert|SimpleJdbcCall|ElasticsearchOperations)$|Repository(?:Impl|Wrapper|Custom)$")
T_MAPPER = re.compile(r"Mapper$")
T_INTEG = re.compile(r"(?:RestTemplate|RestOperations|RestClient|WebClient|HttpClient|OkHttpClient|KafkaTemplate|JmsTemplate|"
                     r"RabbitTemplate|AmqpTemplate|StreamBridge|SqsClient|SqsTemplate|SnsClient|SnsTemplate|S3Client|AmazonS3|"
                     r"JavaMailSender|MailSender|WebServiceTemplate|ApplicationEventPublisher|FTPClient|FeignClient|"
                     r"JCoDestination|ECIRequest|JavaGateway|MQQueue)$")
T_VALID = re.compile(r"Valid(?:ator|ation|ador|acao)?(?:Builder|Helper|Utils?)?$|Validat")
CRUD = [("APAGAR", re.compile(r"^(?:delete|remove|purge|exclu|apag|remov)", re.I)),
        ("GRAVAR", re.compile(r"^(?:save|insert|update|persist|merge|add|create|store|put|upsert|set|replace|"
                              r"increment|decrement|grav|salv|inser|atualiz|alter|cria|incl)", re.I)),
        ("LER", re.compile(r"^(?:find|get|select|load|query|count|exists|read|list|search|fetch|retrieve|stream|all|"
                           r"busc|consult|obt|list|ler|pesquis|cont|exist)", re.I))]
CHAVE_MSG = re.compile(r"^(?:.*[._-])?(?:message|msg|error|erro|errors|mensagem|aviso|warning|success|sucesso|info|alert|"
                       r"\w*(?:Message|Msg|Error|Mensagem|Erro))$")
M_MSG = re.compile(r"^(?:reject(?:Value)?|addError|addErrors|addMessage|addFieldError|addGlobalError|addActionError|addActionMessage|"
                   r"set(?:Error|Success|Status|Return|Info)?(?:Message|Msg)|set(?:Mensagem|Erro|Msg)\w*|add(?:Mensagem|Erro)\w*|"
                   r"showMessageDialog|sendError|buildConstraintViolationWithTemplate|errorMessage|withMessage)$")
M_MSG_PAR = {"addAttribute", "addFlashAttribute", "setAttribute", "put", "addObject"}
M_NUM = {"multiply", "divide", "subtract", "setScale", "remainder", "negate", "divideToIntegralValue", "movePointLeft",
         "movePointRight", "minus", "plus", "multipliedBy", "dividedBy", "percentageOf"}
M_DATA = re.compile(r"^(?:plus|minus)(?:Days|Weeks|Months|Years|Hours|Minutes|Seconds)$|^with(?:DayOfMonth|DayOfYear|Month)$")
M_SOMA = {"add", "pow", "max", "min"}
VALOR = re.compile(r"amount|valor|total|balance|saldo|price|preco|interest|juro|principal|fee|tarifa|tax|multa|desconto|discount", re.I)
M_FILTRO = {"filter", "anyMatch", "allMatch", "noneMatch", "removeIf", "takeWhile", "dropWhile", "ifPresent", "partitioningBy"}
SQL_INICIO = re.compile(r"^[\s(]*(?:SELECT\b.*?(?:\bFROM\b|\{)|INSERT\s+INTO\b|UPDATE\s+\S+\s+(?:\w+\s+)?SET\b|UPDATE\s+\S+\s*$|"
                        r"DELETE\s+(?:\w+\s+)?FROM\b|MERGE\s+INTO\b|WITH\s+\w+\s+AS\s*\(|\{?\s*(?:\?\s*=\s*)?CALL\s+[\w.]+\s*\()", re.I | re.S)
JPQL_FROM = re.compile(r"^\s*FROM\s+[A-Z]\w+(?:\s+(?:AS\s+)?\w+)?(?:\s+(?:WHERE|LEFT|INNER|JOIN|ORDER)\b.*)?$", re.S)
SQL_ABERTO = re.compile(r"^[\s(]*SELECT\b(?:\s*$|(?=.*(?:\w\.\w|\bAS\b|[(*,{]))|\s+\d+$)", re.I | re.S)
SQL_PEDACO = re.compile(r"^(?:\{[^{}]*\}|[\s)])*(?:WHERE|AND|OR|ORDER\s+BY|GROUP\s+BY|HAVING|LEFT\s+(?:OUTER\s+)?JOIN|INNER\s+JOIN|RIGHT\s+JOIN|JOIN|FROM|"
                        r"UNION|SET|LIMIT|VALUES)(?=[\s(])(?=.*(?:[=?<>(]|\bBY\b|\bIN\b|\bIS\b|\bLIKE\b|:\w|\s\w+\s+\w+\s*$))|"
                        r"\b(?:FROM|JOIN)\s+[a-z]\w*_\w+\b|\bJOIN\s+\w+\s+\w+\s+ON\b", re.I | re.S)

SIMBOLO = re.compile(r'''
  (?P<esp>\s+)
 |(?P<com>//[^\n]*|/\*.*?\*/)
 |(?P<txt>"""(?:\\.|[^\\])*?""")
 |(?P<str>"(?:\\.|[^"\\\n])*")
 |(?P<chr>'(?:\\.|[^'\\\n])+')
 |(?P<num>(?:0[xXbB][\da-fA-F_]+|(?:\d[\d_]*\.?[\d_]*|\.\d[\d_]*)(?:[eE][+-]?\d+)?)[lLfFdD]?)
 |(?P<id>[^\W\d][\w$]*|\$[\w$]*)
 |(?P<op>->|::|\.\.\.|\+\+|--|&&|\|\||==|!=|<=|>=|\+=|-=|\*=|/=|%=|&=|\|=|\^=|<<|[-+*/%=<>!?:;,.(){}\[\]@&|^~])
''', re.X | re.S)
FECHA = {"(": ")", "[": "]", "{": "}"}


class S:
    __slots__ = ("t", "v", "a", "b", "n")

    def __init__(self, t, v, a, b, n):
        self.t, self.v, self.a, self.b, self.n = t, v, a, b, n


def separar_simbolos(texto):
    """(símbolos, texto sem comentários, problemas)"""
    sim, limpo, prob, i, n = [], [], [], 0, 1
    while i < len(texto):
        m = SIMBOLO.match(texto, i)
        if not m:
            if texto[i] not in "\x1a\ufeff":
                aberto = texto.startswith("/*", i) or texto[i] in "\"'"
                prob.append({"linha": n, "motivo": "comentário ou texto sem fechamento" if aberto
                             else f"símbolo não reconhecido: {texto[i]!r}"})
                if len(prob) > 20:
                    break
            limpo.append(texto[i])
            i += 1
            continue
        t, v = m.lastgroup, m.group()
        if t == "com":
            limpo.append(re.sub(r"[^\n]", " ", v))
        else:
            limpo.append(v)
            if t != "esp":
                sim.append(S("str" if t == "txt" else t, v, i, m.end(), n))
        n += v.count("\n")
        i = m.end()
    return sim, "".join(limpo) + texto[i:], prob


def valor_texto(v):
    if v.startswith('"""'):
        return re.sub(r"\\\n\s*", "", v[3:-3])
    return re.sub(r"\\(.)", lambda m: {"n": " ", "t": " ", "r": " "}.get(m.group(1), m.group(1)), v[1:-1])


class Leitura:
    """Percorre um arquivo. `par[i]` é o índice do símbolo que fecha (ou abre) o i-ésimo."""

    def __init__(self, texto):
        self.sim, self.limpo, self.problemas = separar_simbolos(texto)
        self.fatos, self.paragrafos, self.classes = [], [], []
        self.par = {}
        pilha = []
        for i, s in enumerate(self.sim):
            if s.t != "op":
                continue
            if s.v in FECHA:
                pilha.append(i)
            elif s.v in ")]}":
                if not pilha or FECHA[self.sim[pilha[-1]].v] != s.v:
                    self.problemas.append({"linha": s.n, "motivo": f"'{s.v}' sem abertura correspondente"})
                    return
                j = pilha.pop()
                self.par[i], self.par[j] = j, i
        if pilha:
            self.problemas.append({"linha": self.sim[pilha[-1]].n, "motivo": f"'{self.sim[pilha[-1]].v}' sem fechamento"})
            return
        self.imports = {}
        self.pacote = ""
        self.arquivo()

    # ---- utilidades
    def v(self, i):
        return self.sim[i].v if 0 <= i < len(self.sim) else ""

    def t(self, i):
        return self.sim[i].t if 0 <= i < len(self.sim) else ""

    def nome(self, i):
        return self.t(i) == "id" and self.v(i) not in PALAVRAS

    def trecho(self, a, b):
        """Texto de a até b, inclusive, sem comentários."""
        return espacos(self.limpo[self.sim[a].a:self.sim[b].b]) if a <= b < len(self.sim) else ""

    def linha_fim(self, i):
        s = self.sim[i]
        return s.n + s.v.count("\n")

    def fato(self, tipo, a, b, dono, **dados):
        self.fatos.append({"tipo": tipo, "inicio": self.sim[a].n, "fim": self.linha_fim(b), "paragrafo": dono, **dados})

    def genericos(self, i):
        """Índice depois de <...>, ou None se o '<' for comparação."""
        nivel, j = 0, i
        while j < len(self.sim) and j - i < 200:
            v = self.v(j)
            if v == "<":
                nivel += 1
            elif v == "<<":
                return None
            elif v == ">":
                nivel -= 1
                if not nivel:
                    return j + 1
            elif not (self.t(j) == "id" or v in (",", ".", "?", "&", "[", "]", "@")):
                return None
            j += 1
        return None

    def tipo_em(self, i):
        """(nome simples do tipo, texto dos genéricos, índice seguinte) ou None."""
        while self.v(i) == "@" and self.nome(i + 1):
            i = self.pular_anotacao(i)
        if self.t(i) != "id" or (self.v(i) in PALAVRAS and self.v(i) != "void"):
            return None
        nome, gen, i = self.v(i), "", i + 1
        while True:
            if self.v(i) == "<":
                j = self.genericos(i)
                if j is None:
                    return None
                gen, i = self.trecho(i + 1, j - 2) if j - 2 > i else "", j
            elif self.v(i) == "." and self.nome(i + 1):
                nome, i = self.v(i + 1), i + 2
            else:
                break
        while self.v(i) == "[" and self.v(i + 1) == "]":
            nome, i = nome + "[]", i + 2
        if self.v(i) == "...":
            nome, i = nome + "[]", i + 1
        return nome, gen, i

    def pular_anotacao(self, i):
        i += 2
        while self.v(i) == "." and self.t(i + 1) == "id":
            i += 2
        return self.par[i] + 1 if self.v(i) == "(" else i

    def anotacao(self, i):
        """({nome, args, literais, a, b}, próximo)"""
        fim = self.pular_anotacao(i)
        j = i + 1
        while self.v(j + 1) == "." and self.t(j + 2) == "id" and j + 2 < fim:
            j += 2
        tem = self.v(j + 1) == "(" and j + 1 < fim
        return {"nome": self.v(j), "args": self.trecho(j + 2, fim - 2) if tem and fim - 2 >= j + 2 else "",
                "ini": j + 2, "a": i, "b": fim - 1}, fim

    def arg(self, an, *chaves):
        """Texto de um argumento da anotação; o primeiro nome vale também para o valor sem nome."""
        for ch in chaves:
            m = re.search(rf"(?:^|,\s*){ch}\s*=\s*(\{{[^}}]*\}}|\"[^\"]*\"(?:\s*\+\s*\"[^\"]*\")*|[^,]+)", an["args"])
            if m:
                return m.group(1).strip()
        return an["args"] if an["args"] and not re.match(r"\w+\s*=", an["args"]) else ""

    def literal_de(self, texto):
        return ", ".join(re.findall(r'"([^"]*)"', texto)) or texto

    # ---- arquivo e tipos
    def arquivo(self):
        i, anot = 0, []
        while i < len(self.sim):
            v = self.v(i)
            if v == "package":
                j = i
                while self.v(j) != ";":
                    j += 1
                self.pacote = self.trecho(i + 1, j - 1).replace(" ", "")
                i = j + 1
            elif v == "import":
                j = i
                while self.v(j) != ";":
                    j += 1
                caminho = self.trecho(i + 1, j - 1)
                if not caminho.startswith("static "):
                    self.imports[caminho.split(".")[-1]] = caminho
                i = j + 1
            elif v == "@" and self.v(i + 1) != "interface":
                a, i = self.anotacao(i)
                anot.append(a)
            elif (k := self.abre_tipo(i)) is not None:
                i = self.ler_tipo(i, k, anot, None)
                anot = []
            else:
                if v == ";":
                    anot = []
                i += 1

    def abre_tipo(self, i):
        """Índice do nome quando i está em class/interface/enum/record/@interface."""
        v = self.v(i)
        if v in ("class", "interface", "enum") and self.nome(i + 1) and self.v(i - 1) != ".":
            return i + 1
        if v == "record" and self.nome(i + 1) and self.v(i + 2) in ("(", "<"):
            return i + 1
        if v == "@" and self.v(i + 1) == "interface":
            return i + 2
        return None

    def ler_tipo(self, i, k, anot, pai):
        especie = "anotacao" if self.v(i) == "@" else self.v(i)
        nome = self.v(k)
        j, estende, parametros = k + 1, [], {}
        if self.v(j) == "<":
            j = self.genericos(j) or j + 1
        if especie == "record" and self.v(j) == "(":
            parametros = self.parametros(j, self.par[j])
            comp = (j, self.par[j])
            j = self.par[j] + 1
        else:
            comp = None
        while j < len(self.sim) and self.v(j) != "{":
            t = self.tipo_em(j) if self.nome(j) else None
            if t:
                estende.append((t[0], t[1]))
                j = t[2]
            elif self.v(j) == "@":
                j = self.pular_anotacao(j)
            else:
                j += 1
        if j >= len(self.sim):
            return j
        cls = {"nome": f"{pai['nome']}.{nome}" if pai else nome, "simples": nome, "especie": especie, "anot": anot,
               "estende": estende, "campos": dict(parametros), "pai": pai, "consts": {}, "transacional": any(
                   a["nome"] == "Transactional" for a in anot)}
        self.classes.append(cls)
        self.paragrafos.append({"nome": cls["nome"], "tipo": especie, "secao": pai["nome"] if pai else None,
                                "inicio": self.sim[anot[0]["a"]].n if anot else self.sim[i].n, "fim": self.sim[self.par[j]].n})
        self.anotacoes_da_classe(cls)
        if comp:
            self.anotacoes_de_parametros(comp[0], comp[1], cls["nome"])
        self.corpo_tipo(cls, j + 1, self.par[j])
        return self.par[j] + 1

    def rota_base(self, cls):
        base = ""
        while cls:
            for a in cls["anot"]:
                if a["nome"] in ("RequestMapping", "Path", "RestController", "FeignClient") and (
                        a["nome"] in ("RequestMapping", "Path") or "path" in a["args"]):
                    base = self.literal_de(self.arg(a, "value", "path")) + base
            cls = cls["pai"]
        return base

    def anotacoes_da_classe(self, cls):
        for a in cls["anot"]:
            if a["nome"] in AUTORIZACAO:
                self.fato("VALID", a["a"], a["b"], cls["nome"], verbo="AUTORIZACAO", texto=self.trecho(a["a"], a["b"]))
            elif a["nome"] == "WebServlet":
                self.fato("ROTA", a["a"], a["b"], cls["nome"], verbo="SERVLET", texto=self.literal_de(self.arg(a, "value", "urlPatterns")))
            self.sql_da_anotacao(a, cls["nome"], cls)
        nomes = {a["nome"]: a for a in cls["anot"]}
        for t, gen in cls["estende"]:
            if gen and re.search(r"Repository$|Dao$", t):
                cls["repositorio"] = re.split(r"[<,]", gen)[0].strip()
        if "RepositoryDefinition" in nomes:
            m = re.search(r"domainClass\s*=\s*(\w+)", nomes["RepositoryDefinition"]["args"])
            cls["repositorio"] = m.group(1) if m else None

    @staticmethod
    def constante(cls, expr):
        """Texto de uma constante do próprio arquivo, ou {expressão} quando não dá para saber."""
        while cls:
            valor = cls["consts"].get(expr.split(".")[-1])
            if valor and re.fullmatch(r'(?:"(?:\\.|[^"\\])*"\s*\+?\s*)+', valor):
                return "".join(valor_texto(x) for x in re.findall(r'"(?:\\.|[^"\\])*"', valor))
            cls = cls["pai"]
        return "{" + expr + "}"

    def sql_da_anotacao(self, an, dono, cls):
        """@Query, @Select...: todos os textos do argumento formam um comando."""
        if an["nome"] in ("NamedQueries", "NamedNativeQueries"):
            i = an["a"]
            for j in range(an["ini"], an["b"]):
                if self.v(j) == "@" and j > i:
                    dentro, i = self.anotacao(j)
                    self.sql_da_anotacao(dentro, dono, cls)
            return
        if an["nome"] not in SQL_ANOT:
            return
        if an["nome"] == "Where" and "clause" not in an["args"]:
            return
        lit, j = [], an["ini"]
        while j < an["b"]:
            # nome=, countQuery=: só o texto da consulta interessa aqui; contagem vira comando próprio.
            if self.t(j) == "id" and self.v(j + 1) == "=" and self.v(j) not in ("value", "query", "statement", "clause", "sql", "countQuery"):
                j += 2
                nivel = 0
                while j < an["b"] and not (self.v(j) == "," and not nivel):
                    nivel += (self.v(j) in FECHA) - (self.v(j) in (")", "]", "}"))
                    j += 1
            elif self.v(j) == "countQuery":
                break
            else:
                if self.t(j) == "str":
                    lit.append(valor_texto(self.v(j)))
                elif self.t(j) == "id" and self.v(j) not in ("value", "query", "statement", "clause", "sql", "true", "false"):
                    lit.append(self.constante(cls, self.v(j)))
                j += 1
        texto = espacos(re.sub(r"</?script>|<(\w+)[^>]*>|</\w+>", " ", html.unescape(" ".join(lit))))
        if texto:
            nativa = an["nome"] in ("NamedQuery", "Query") and not re.search(r"nativeQuery\s*=\s*true", an["args"])
            self.emitir_sql(texto, an["a"], an["b"], dono, f"@{an['nome']}", jpql=nativa,
                            fragmento=an["nome"] in ("Where", "SQLRestriction", "Formula"))

    # ---- membros
    def parametros(self, a, b):
        """{nome: tipo} dos parâmetros entre os parênteses a e b."""
        saida, i = {}, a + 1
        while i < b:
            while self.v(i) in ("final", ","):
                i += 1
            t = self.tipo_em(i)
            if not t:
                i += 1
                continue
            if self.t(t[2]) == "id":
                saida[self.v(t[2])] = t[0]
            i, nivel = t[2] + 1, 0
            while i < b and not (self.v(i) == "," and not nivel):
                nivel += (self.v(i) in FECHA) - (self.v(i) in (")", "]", "}"))
                i += 1
        return saida

    def anotacoes_de_parametros(self, a, b, dono):
        i = a + 1
        while i < b:
            if self.v(i) == "@" and self.t(i + 1) == "id":
                an, prox = self.anotacao(i)
                if an["nome"] in CONSTRAINTS:
                    j = prox
                    while self.v(j) == "@" or self.v(j) == "final":
                        j = self.pular_anotacao(j) if self.v(j) == "@" else j + 1
                    t = self.tipo_em(j)
                    self.fato("VALID", i, prox - 1, dono, verbo=an["nome"], alvo=self.v(t[2]) if t else "",
                              texto=self.trecho(i, prox - 1))
                i = prox
            else:
                i += 1

    def corpo_tipo(self, cls, i, fim):
        if cls["especie"] == "enum":
            i = self.constantes_enum(cls, i, fim)
        # Campos primeiro: os métodos podem usar um campo declarado abaixo.
        membros, colunas = [], []
        while i < fim:
            if self.v(i) == ";":
                i += 1
                continue
            anot, mods, ini = [], set(), i
            while i < fim:
                if self.v(i) == "@" and self.v(i + 1) != "interface":
                    a, i = self.anotacao(i)
                    anot.append(a)
                elif self.v(i) in MODIFICADORES or (self.v(i) == "non" and self.v(i + 1) == "-"):
                    mods.add(self.v(i))
                    i += 3 if self.v(i) == "non" else 1
                else:
                    break
            if i >= fim:
                break
            k = self.abre_tipo(i)
            if k is not None:
                i = self.ler_tipo(i, k, anot, cls)
                continue
            if self.v(i) == "{":
                membros.append(("inicializador", ini, i, self.par[i], anot, mods, {}, None))
                i = self.par[i] + 1
                continue
            if self.v(i) == "<":
                i = self.genericos(i) or i + 1
            if self.nome(i) and self.v(i) == cls["simples"] and self.v(i + 1) in ("(", "{"):
                t = (None, "", i)  # construtor; "{" é o compacto de record
            else:
                t = self.tipo_em(i)
            if not t or self.t(t[2]) != "id":
                self.problemas.append({"linha": self.sim[i].n, "motivo": f"membro não reconhecido em {cls['nome']}: {self.v(i)}"})
                while i < fim and self.v(i) not in (";", "{"):
                    i = self.par.get(i, i) + 1 if self.v(i) == "(" else i + 1
                i = self.par[i] + 1 if self.v(i) == "{" else i + 1
                continue
            n = t[2]
            if self.v(n + 1) == "(" or (t[0] is None and self.v(n + 1) == "{"):
                par = self.parametros(n + 1, self.par[n + 1]) if self.v(n + 1) == "(" else {}
                j = self.par[n + 1] + 1 if self.v(n + 1) == "(" else n + 1
                while j < fim and self.v(j) not in ("{", ";"):
                    j = self.pular_anotacao(j) if self.v(j) == "@" else j + 1
                b = self.par[j] if self.v(j) == "{" else j
                membros.append((self.v(n) if t[0] else "<construtor>", ini, j, b, anot, mods, par, n))
                i = b + 1
                continue
            # campo, com um ou mais nomes
            j, nivel = n, 0
            nomes = [n]
            while j < fim and not (self.v(j) == ";" and not nivel):
                if self.v(j) in FECHA:
                    j = self.par[j]
                elif self.v(j) == "<" and self.genericos(j):
                    j = self.genericos(j) - 1
                elif self.v(j) == "," and self.nome(j + 1):
                    nomes.append(j + 1)
                j += 1
            for x in nomes:
                cls["campos"][self.v(x)] = t[0]
            self.campo(cls, anot, mods, t[0], n, ini, j, colunas)
            i = j + 1
        if any(a["nome"] in ("Entity", "MappedSuperclass", "Embeddable", "Document") for a in cls["anot"]):
            self.entidade(cls, colunas)
        for m in membros:
            self.metodo(cls, *m)

    def constantes_enum(self, cls, i, fim):
        while i < fim and self.v(i) != ";":
            if self.v(i) == "@":
                i = self.pular_anotacao(i)
            elif self.nome(i):
                a = i
                if self.v(i + 1) == "(":
                    i = self.par[i + 1]
                self.fato("ENUM", a, i, cls["nome"], texto=self.trecho(a, i))
                i += 1
                if self.v(i) == "{":
                    self.corpo_tipo({**cls, "nome": f"{cls['nome']}.{self.v(a)}", "especie": "class", "anot": [],
                                     "campos": dict(cls["campos"])}, i + 1, self.par[i])
                    i = self.par[i] + 1
            else:
                i += 1
        return i + 1

    def campo(self, cls, anot, mods, tipo, n, ini, fim, colunas):
        dono, nome = cls["nome"], self.v(n)
        an = {a["nome"]: a for a in anot}
        for a in anot:
            if a["nome"] in CONSTRAINTS:
                self.fato("VALID", a["a"], a["b"], dono, verbo=a["nome"], alvo=nome, texto=self.trecho(a["a"], a["b"]))
            self.sql_da_anotacao(a, dono, cls)
        if "static" not in mods and "transient" not in mods and "Transient" not in an and "Formula" not in an:
            col = next((an[x] for x in ("Column", "JoinColumn", "PrimaryKeyJoinColumn") if x in an), None)
            colecao = {"OneToMany", "ManyToMany", "ElementCollection"} & set(an)
            if not colecao and not (("OneToOne" in an) and "mappedBy" in an["OneToOne"]["args"]):
                m = re.search(r'\bname\s*=\s*"([^"]+)"', col["args"]) if col else None
                c = {"campo": nome, "coluna": (m.group(1) if m else nome).strip('`"').upper(), "tipo": tipo}
                if not m:
                    c["inferida"] = True
                if "Embedded" in an or "EmbeddedId" in an:
                    c["embutido"] = tipo
                restr = re.findall(r"(?:nullable|unique|length|updatable|insertable|precision|scale)\s*=\s*\w+", col["args"]) if col else []
                if restr:
                    c["restricoes"] = restr
                colunas.append(c)
        if self.v(n + 1) == "=":
            valor = self.trecho(n + 2, fim - 1)
            if "static" in mods and "final" in mods or cls["especie"] == "interface":
                cls["consts"][nome] = valor
                if self.t(n + 2) == "str" and n + 3 == fim and re.search(r"MSG|MENS|MESSAGE|ERRO", nome) and " " in self.v(n + 2):
                    self.fato("MSG", ini, fim - 1, dono, texto=valor_texto(self.v(n + 2)), destino=nome)
                elif self.t(n + 2) in ("num", "str") and fim - n < 5 and nome != "serialVersionUID":
                    self.fato("CONST", ini, fim - 1, dono, texto=f"{nome} = {valor}")
            self.corpo(cls, dono, n + 2, fim, {}, False)

    def entidade(self, cls, colunas):
        an = {a["nome"]: a for a in cls["anot"]}
        tab = next((an[x] for x in ("Table", "Document", "Entity") if x in an and an[x]["args"]), None)
        m = re.search(r'\b(?:name|collection|value)\s*=\s*"([^"]+)"', tab["args"]) if tab else None
        if tab and not m:
            m = re.match(r'"([^"]+)"', tab["args"])
        a = cls["anot"][0]
        self.fato("ENTIDADE", a["a"], cls["anot"][-1]["b"], cls["nome"], verbo=next(
            x for x in ("Entity", "Document", "MappedSuperclass", "Embeddable") if x in an), alvo=cls["simples"],
            tabela=(m.group(1) if m else cls["simples"]).strip('`"').split(".")[-1].upper(), colunas=colunas,
            estende=[x[0] for x in cls["estende"]], texto=f"{len(colunas)} colunas",
            **({} if m else {"tabela_inferida": True}))

    def metodo(self, cls, nome, ini, a, b, anot, mods, params, n):
        curto = nome
        if nome == "<construtor>":
            nome = cls["simples"]
        dono = f"{cls['nome']}.{nome}"
        p = {"nome": dono, "tipo": "metodo", "secao": cls["nome"], "inicio": self.sim[ini].n, "fim": self.linha_fim(b)}
        if n is not None and self.v(n + 1) == "(":
            p["parametros"] = ", ".join(params.values())
        nomes = {x["nome"]: x for x in anot}
        transacional = "Transactional" in nomes or cls["transacional"]
        if transacional:
            p["transacional"] = True
        if n is not None:
            self.paragrafos.append(p)
        base = self.rota_base(cls)
        feign = any(x["nome"] == "FeignClient" for x in cls["anot"])
        sub = self.literal_de(self.arg(nomes["Path"], "value")) if "Path" in nomes else ""
        for x in anot:
            nm = x["nome"]
            if nm in HTTP or (nm == "RequestMapping"):
                verbo = HTTP.get(nm) or ", ".join(re.findall(r"RequestMethod\.(\w+)", x["args"])) or "QUALQUER"
                caminho = (self.literal_de(self.arg(x, "value", "path")) if nm not in ("GET", "POST", "PUT", "DELETE", "PATCH", "HEAD") else sub)
                if re.match(r"\w+\s*=", caminho):
                    caminho = ""
                self.fato("INTEG" if feign else "ROTA", x["a"], x["b"], dono, verbo=verbo, texto=re.sub("/+", "/", f"{base}/{caminho}") or "/",
                          **({"alvo": f"{cls['simples']}.{nome}"} if feign else {}))
            elif nm in GATILHOS:
                self.fato("ROTA", x["a"], x["b"], dono, verbo=GATILHOS[nm], texto=x["args"] or nm)
            elif nm in AUTORIZACAO:
                self.fato("VALID", x["a"], x["b"], dono, verbo="AUTORIZACAO", texto=self.trecho(x["a"], x["b"]))
            elif nm in CONSTRAINTS:
                self.fato("VALID", x["a"], x["b"], dono, verbo=nm, texto=self.trecho(x["a"], x["b"]))
            self.sql_da_anotacao(x, dono, cls)
        if n is not None and self.v(n + 1) == "(":
            self.anotacoes_de_parametros(n + 1, self.par[n + 1], dono)
            if curto == "main" and "static" in mods:
                self.fato("ROTA", n, n, dono, verbo="MAIN", texto="linha de comando")
            elif curto in ("doGet", "doPost", "doPut", "doDelete") and any(t.endswith("Servlet") for t, _ in cls["estende"]):
                self.fato("ROTA", n, n, dono, verbo=curto[2:].upper(), texto="servlet")
        if self.v(a) != "{":
            repo = cls.get("repositorio")
            if cls["especie"] == "interface" and repo and not SQL_ANOT & set(nomes) and "default" not in mods:
                self.fato("DADO", n, a, dono, verbo=self.crud(nome) or "LER", alvo=repo, meio="consulta pelo nome do método", texto=nome)
            return
        antes = len(self.fatos)
        self.corpo(cls, dono, a + 1, b, params, True)
        novos = self.fatos[antes:]
        if transacional and not any(f["tipo"] in ("DADO", "SQL") and f["verbo"] in ("GRAVAR", "APAGAR", "INSERT", "UPDATE", "DELETE")
                                    for f in novos):
            sets = [i for i in range(a, b) if self.v(i) == "." and re.match(r"(?:set|add|update|change)[A-Z]", self.v(i + 1))
                    and self.v(i + 2) == "(" and self.nome(i - 1)]
            if sets and any(f["tipo"] == "DADO" for f in novos):
                self.problemas.append({"linha": self.sim[sets[0]].n, "aviso": True, "motivo":
                                       f"{dono} é transacional e altera objeto sem save: com JPA a gravação é automática"})

    @staticmethod
    def crud(nome):
        return next((v for v, r in CRUD if r.match(nome)), None)

    # ---- corpo de método
    def variaveis(self, a, b):
        """{nome: tipo} das variáveis locais, inclusive for e try."""
        saida = {}
        i = a
        while i < b:
            if self.nome(i) and (self.v(i - 1) in ("{", "}", ";", "(", ")", "->", "final", ":", ",") or self.v(i - 1) in ("final",)):
                t = self.tipo_em(i)
                if t and self.nome(t[2]) and self.v(t[2] + 1) in ("=", ";", ":", ",", ")") and t[2] > i:
                    tipo = t[0]
                    if tipo == "var" and self.v(t[2] + 1) == "=" and self.v(t[2] + 2) == "new":
                        x = self.tipo_em(t[2] + 3)
                        tipo = x[0] if x else tipo
                    saida[self.v(t[2])] = tipo
                    i = t[2]
            i += 1
        return saida

    def tipo_var(self, cls, locais, nome):
        """(tipo, é campo)"""
        if nome in locais:
            return locais[nome], False
        while cls:
            if nome in cls["campos"]:
                return cls["campos"][nome], True
            cls = cls["pai"]
        return None, False

    def inicio_expr(self, i, piso):
        """Primeiro símbolo da expressão que termina antes de i."""
        j = i - 1
        while j >= piso:
            if self.v(j) in (")", "]", "}"):
                if self.v(j) == "}" :
                    return j + 1
                j = self.par[j]
            elif self.v(j) in ("(", "[", "{", ";", ",", "=", "->", "return", "?", ":", "+=", "-=", "*=", "/="):
                return j + 1
            j -= 1
        return piso

    def raiz(self, i, piso):
        """Início da cadeia a.b().c que chega ao nome de método em i."""
        j = i
        while j - 1 > piso and self.v(j - 1) in (".", "::"):
            j -= 2
            while self.v(j) in (")", "]") and j > piso:
                j = self.par[j]
                if self.v(j) == "(" and (self.t(j - 1) == "id" and self.v(j - 1) not in PALAVRAS):
                    j -= 1
                elif self.v(j) == "[":
                    j -= 1
                else:
                    break
        if self.v(j - 1) == "new":
            j -= 1
        return j

    def corpo(self, cls, dono, a, b, params, metodo):
        """Percorre os símbolos de a até b (exclusive) e registra os fatos."""
        locais = {**params, **self.variaveis(a, b)}
        calcs, sql_vars, nos_logs, usados = set(), {}, set(), set()
        seletores = []
        inst = a  # início da instrução corrente
        i = a
        while i < b:
            v, t = self.v(i), self.t(i)
            while seletores and i > seletores[-1][1]:
                seletores.pop()
            if v in (";", "{", "}", "->") or (v in ("else", "do", "try", "finally") and t == "id"):
                inst = i + 1
            elif t == "id" and v in ("if", "while") and self.v(i + 1) == "(":
                f = self.par[i + 1]
                texto = self.trecho(i + 2, f - 1)
                tec = None
                if v == "while" and (re.search(r"\b(?:hasNext|next|hasMoreElements|hasMoreTokens|readLine|read)\s*\(", texto) or texto == "true"):
                    tec = "controle de laço"
                elif re.fullmatch(r"!?\s*(?:this\s*\.\s*)?(?:log|logger|LOG|LOGGER)\s*\.\s*is\w+Enabled\(\s*\)", texto):
                    tec = "só liga o log"
                self.fato("COND", i, f, dono, verbo=v.upper(), texto=texto, **({"tecnico": tec} if tec else {}))
                calcs.add(i)
                inst = f + 1
            elif t == "id" and v == "for" and self.v(i + 1) == "(":
                inst = self.par[i + 1] + 1
                usados.update(range(i + 1, inst))  # contas de índice do laço
            elif t == "id" and v == "switch" and self.v(i + 1) == "(":
                f = self.par[i + 1]
                texto = self.trecho(i + 2, f - 1)
                self.fato("COND", i, f, dono, verbo="SWITCH", texto=texto, tecnico="seletor; contam os CASE")
                if self.v(f + 1) == "{":
                    seletores.append((texto, self.par[f + 1]))
            elif t == "id" and v == "case" or (v == "default" and self.v(i + 1) in (":", "->")):
                j = i + 1
                while j < b and self.v(j) not in (":", "->"):
                    j = self.par[j] + 1 if self.v(j) in FECHA else j + 1
                sel = seletores[-1][0] if seletores else ""
                self.fato("COND", i, max(i, j - 1), dono, verbo=v.upper(), texto=f"{sel}: {self.trecho(i, max(i, j - 1))}")
                i = j
                inst = j + 1
            elif t == "id" and v == "catch" and self.v(i + 1) == "(":
                f = self.par[i + 1]
                corpo = [self.v(x) for x in range(f + 2, self.par[f + 1])]
                self.fato("COND", i, f, dono, verbo="CATCH", texto=self.trecho(i + 2, f - 1),
                          **({"tecnico": "a falha é repassada"} if "throw" in corpo else
                             {"observacao": "a falha não é repassada" + ("; corpo vazio" if not corpo else "")}))
                inst = f + 1
            elif v == "?" and t == "op" and not (self.v(i - 1) in ("<", ",") and self.v(i + 1) in ("extends", "super", ">", ",")):
                j = self.inicio_expr(i, a)
                fim = i + 1
                nivel = 0
                while fim < b and not (nivel == 0 and self.v(fim) in (";", ",", ")", "]", "}")):
                    fim = self.par[fim] + 1 if self.v(fim) in FECHA else fim + 1
                self.fato("COND", j, fim - 1, dono, verbo="TERNARIO", texto=self.trecho(j, fim - 1))
            elif t == "id" and v == "throw":
                self.excecao(i, dono, b)
            elif t == "id" and v in ("return", "yield") and self.v(i + 1) != ";":
                self.retorno(i, b, dono)
            elif t == "id" and v == "new" and re.search(r"(?:Exception|Error)$", self.nome_novo(i)) and i not in usados:
                self.excecao(i, dono, b, criada=True)
            if self.nome(i) and self.v(i + 1) == "(" and self.v(i - 1) != "new" and self.v(i - 1) != "@":
                self.chamada(cls, dono, i, a, b, locais, nos_logs, calcs, inst)
            if v in ("super", "this") and self.v(i + 1) == "(" and re.search(r"(?:Exception|Error)$", cls["simples"]):
                lit = self.literais(i + 1, self.par[i + 1])
                if lit:
                    self.fato("MSG", i, self.par[i + 1], dono, texto=" … ".join(lit), destino=cls["simples"])
            if self.nome(i) and self.v(i + 1) == "=" and self.v(i + 3) == ";" and self.valor_fixo(i + 2, i + 3) and self.v(i - 1) in (
                    ".", ";", "{", "}", ")", "else", "->", ":") and (self.v(i - 1) == "." or self.tipo_var(cls, locais, v)[1]):
                self.fato("FIXO", i, i + 2, dono, alvo=v, texto=self.trecho(i, i + 2))
            if t == "str" and i not in usados and i not in nos_logs:
                self.texto(cls, dono, i, a, b, sql_vars, usados)
            elif t == "op" and v in ("*", "/", "%", "-", "+", "+=", "-=", "*=", "/=", "%=") and i not in usados and i not in nos_logs:
                self.conta(cls, dono, i, inst, b, locais, calcs)
            if v == "throw":
                usados.add(i + 1)
            i += 1

    def valor_fixo(self, a, b):
        """Um literal, true/false ou uma constante (Situacao.ABERTA) entre a e b, exclusive."""
        if b - a == 1:
            return self.t(a) in ("str", "num", "chr") and self.v(a) != '""' or self.v(a) in ("true", "false") or \
                bool(re.fullmatch(r"[A-Z][A-Z0-9_]{2,}", self.v(a)))
        if b - a == 2:
            return self.v(a) == "-" and self.t(a + 1) == "num"
        return b - a in (3, 5) and self.v(a)[:1].isupper() and self.v(b - 2) == "." and bool(re.fullmatch(r"[A-Z][A-Z0-9_]+", self.v(b - 1)))

    def nome_novo(self, i):
        t = self.tipo_em(i + 1)
        return t[0] if t else ""

    def literais(self, a, b):
        return [valor_texto(self.v(x)) for x in range(a, b) if self.t(x) == "str"]

    def excecao(self, i, dono, b, criada=False):
        k = i if criada else i + 1
        if self.v(k) == "new":
            nome = self.nome_novo(k)
            p = self.tipo_em(k + 1)[2]
            fim = self.par[p] if self.v(p) == "(" else p
            if fim >= b:
                fim = b - 1
            self.fato("ERRO", i, fim, dono, verbo="CRIA" if criada else "THROW", alvo=nome,
                      texto=" … ".join(self.literais(p, fim)) or self.trecho(k, fim))
        else:
            fim = k
            while fim < b and self.v(fim) != ";":
                fim = self.par[fim] + 1 if self.v(fim) in FECHA else fim + 1
            simples = fim == k + 1
            self.fato("ERRO", i, fim - 1, dono, verbo="THROW", alvo="", texto=self.trecho(k, fim - 1),
                      **({"tecnico": "repassa a exceção recebida"} if simples else {}))

    def retorno(self, i, b, dono):
        """Devolução de uma condição: regra escondida em método boolean."""
        j, op = i + 1, False
        while j < b and self.v(j) != ";":
            v = self.v(j)
            if v == "?" or v in ("->", "{", "switch"):
                return
            if v == "<":
                g = self.genericos(j)
                if g:
                    j = g
                    continue
                op = True
            elif v in ("==", "!=", "<=", ">=", ">", "&&", "||", "instanceof") or (v == "!" and j == i + 1):
                op = True
            elif v in FECHA:
                j = self.par[j]
            j += 1
        if op:
            self.fato("COND", i, j - 1, dono, verbo="RETORNO", texto=self.trecho(i + 1, j - 1))

    def chamada(self, cls, dono, i, piso, b, locais, nos_logs, calcs, inst):
        nome, abre, fecha = self.v(i), i + 1, self.par[i + 1]
        if re.match(r"set[A-Z]", nome) and not M_MSG.match(nome) and self.valor_fixo(abre + 1, fecha):
            self.fato("FIXO", i, fecha, dono, alvo=nome[3:], texto=self.trecho(i, fecha))
        if self.v(i - 1) not in (".",):
            if nome not in ("super", "this") and not self.v(i - 1) == "::":
                self.fato("PERFORM", i, i, dono, alvo=nome)
            return
        r = self.raiz(i, piso - 1)
        x = r + 2 if self.v(r) == "this" and self.v(r + 1) == "." else r
        raiz_nome = self.v(x) if self.nome(x) else self.v(x)
        tipo, campo = self.tipo_var(cls, locais, raiz_nome)
        if self.v(r) == "new":
            tipo = self.nome_novo(r)
        estatico = tipo is None and raiz_nome[:1].isupper()
        tp = tipo or (raiz_nome if estatico else "")
        base = tp.replace("[]", "")
        # Só a primeira chamada da cadeia é feita no objeto declarado.
        direto = i == x + 2 or (self.v(r) == "new" and self.v(i - 2) == ")" and self.par[i - 2] > r and self.raiz(i, piso - 1) == r)
        texto = self.trecho(r, fecha)
        if re.fullmatch(r"(?:Logger|Log|XLogger|FluentLogger)", base) or re.fullmatch(r"(?i)log|logger|_?log(?:ger)?", raiz_nome):
            nos_logs.update(range(abre, fecha))
            if direto:
                self.fato("LOG", i, fecha, dono, verbo=nome, texto=" … ".join(self.literais(abre, fecha)) or texto)
            return
        if nome in M_FILTRO and self.v(abre + 1) != ")":
            self.fato("COND", i, fecha, dono, verbo="FILTRO", texto=f"{nome}({self.trecho(abre + 1, fecha - 1)})")
        lit = self.literais(abre, fecha)
        if M_MSG.match(nome) and lit:
            self.fato("MSG", i, fecha, dono, texto=" … ".join(lit), destino=nome)
        elif nome in M_MSG_PAR and self.t(abre + 1) == "str" and CHAVE_MSG.match(valor_texto(self.v(abre + 1))) and self.v(abre + 2) == ",":
            self.fato("MSG", i, fecha, dono, destino=valor_texto(self.v(abre + 1)),
                      texto=" … ".join(lit[1:]) or self.trecho(abre + 3, fecha - 1))
        numerico = nome in M_NUM or M_DATA.match(nome) or (nome in M_SOMA and (
            base in BIGNUM or base == "Math" or VALOR.search(self.v(i - 2) if self.v(i - 2) != ")" else self.v(self.par[i - 2] - 1))
            or re.search(r"\b(?:multiply|divide|subtract|setScale)\b", self.trecho(r, i))))
        if numerico and nome != "plus" or numerico and tp:
            self.conta(cls, dono, i, inst, b, locais, calcs, forcar=True)
        elif base == "Math" and nome not in ("random",):
            self.conta(cls, dono, i, inst, b, locais, calcs, forcar=True)
        if T_VALID.search(base) or (estatico and (base in ("Assert", "Preconditions", "Validate", "Verify") or
                                                  base == "Objects" and nome.startswith("requireNonNull"))):
            # Validador fluente: uma ficha com a cadeia inteira, na última chamada dela.
            if self.v(fecha + 1) != ".":
                self.fato("VALID", r, fecha, dono, verbo=base, texto=texto)
            return
        if not direto or not tp:
            return
        if T_JDBC.search(base):
            self.fato("DADO", i, fecha, dono, verbo=self.crud(nome) or "EXECUTAR", alvo=base, meio=nome, texto=texto[:300],
                      tecnico="o SQL tem ficha própria")
        elif T_DADO.search(base) or (T_MAPPER.search(base) and base not in ("ObjectMapper", "ModelMapper", "RowMapper", "XmlMapper", "JsonMapper")
                                     and campo and self.crud(nome)) or \
                base == "Session" and "hibernate" in self.imports.get("Session", ""):
            verbo = self.crud(nome) or "EXECUTAR"
            tec = {"tecnico": "o SQL tem ficha própria"} if nome in ("createQuery", "createNativeQuery", "createNamedQuery") else {}
            if nome in ("flush", "clear", "detach", "getReference", "getCriteriaBuilder", "unwrap", "refresh"):
                tec = {"tecnico": "controle do gerenciador de persistência"}
            arg = self.v(abre + 1) if self.nome(abre + 1) and self.v(abre + 2) in (")", ",") else ""
            targ = (self.tipo_var(cls, locais, arg)[0] or "") if arg else ""
            m = re.search(r"\b(\w+)\.class\b", self.trecho(abre, fecha))
            self.fato("DADO", i, fecha, dono, verbo=verbo, alvo=base, meio=nome, texto=texto[:300],
                      **({"objeto": m.group(1) if m else targ} if m or targ else {}), **tec)
        elif T_INTEG.search(base):
            self.fato("INTEG", i, fecha, dono, verbo=nome, alvo=base, texto=texto[:400])
        elif base in JDK or re.search(r"(?:Builder|Mapper|Comparator|Type|Collector)$", base):
            return
        elif campo:
            self.fato("CALL", i, fecha, dono, alvo=f"{base}.{nome}", dinamico=False)
        elif not re.match(r"(?:get|set|is|has|to|of|builder|valueOf|values|name|equals|hashCode|class)(?:[A-Z]|$)", nome):
            self.fato("CALL", i, fecha, dono, alvo=f"{base}.{nome}", dinamico=False,
                      tecnico="chamada estática" if estatico else "chamada a objeto local")

    def conta(self, cls, dono, i, inst, b, locais, calcs, forcar=False):
        """Uma ficha por instrução que faz conta."""
        if inst in calcs or inst >= b:
            return
        v = self.v(i)
        if not forcar:
            if v in ("-", "+") and (self.v(i - 1) in ("(", "=", ",", "return", "?", ":", "[", "case", "->", "{", "&&", "||", "==", "!=",
                                                      "<", ">", "<=", ">=", "+", "-", "*", "/") or i == inst):
                return  # sinal
            if v == "*" and self.v(i - 1) == ".":
                return
            lados = [self.v(i - 1), self.v(i + 1)]
            if v in ("+", "+="):
                fim = i
                while fim < b and self.v(fim) not in (";", "{", "}"):
                    fim += 1
                if any(self.t(x) == "str" for x in range(inst, fim)):
                    return
                tipos = [self.tipo_var(cls, locais, x)[0] for x in lados]
                if "String" in tipos or not (any(x in PRIMITIVOS_NUM for x in tipos if x) or
                                             any(self.t(x) == "num" for x in (i - 1, i + 1))):
                    return
        fim, nivel = i, 0
        while fim < b and self.v(fim) not in (";", "{", "}"):
            fim = self.par[fim] + 1 if self.v(fim) == "(" and self.par[fim] < b else fim + 1
        fim = max(min(fim, b) - 1, i)
        texto = self.trecho(inst, fim)
        calcs.add(inst)
        indice = not forcar and v in ("+", "-", "+=", "-=") and self.v(i + 1) == "1" and \
            len(re.findall(r"[-+*/%]", re.sub(r'"[^"]*"', "", texto))) == 1
        self.fato("CALC", inst, fim, dono, texto=texto[:500], **({"tecnico": "contador ou índice"} if indice else {}))

    # ---- textos e SQL
    def texto(self, cls, dono, i, a, b, sql_vars, usados):
        """Junta a concatenação de que o texto em i faz parte e registra se for SQL."""
        ini = i
        while ini - 2 >= a and self.v(ini - 1) == "+" and self.v(ini - 2) != "+":
            k = ini - 2
            if self.v(k) in (")", "]"):
                k = self.par[k]
                if self.v(k) == "(" and self.t(k - 1) == "id":
                    k = self.raiz(k - 1, a - 1)
            elif self.v(k - 1) == ".":
                k = self.raiz(k, a - 1)
            if k < a or self.t(k) == "op" and self.v(k) != "(":
                break
            ini = k
        partes, j, ultimo = [], ini, i
        while j < b:
            if self.t(j) == "str":
                partes.append(valor_texto(self.v(j)))
                usados.add(j)
                j += 1
            else:
                k = j
                while k < b and not (self.v(k) in ("+", ";", ",", ")", "}", "]", "?", ":")):
                    k = self.par[k] + 1 if self.v(k) in FECHA else k + 1
                if k == j:
                    break
                expr = self.trecho(j, k - 1)
                partes.append(self.constante(cls, expr))
                j = k
            ultimo = j - 1
            if self.v(j) != "+":
                break
            j += 1
        texto = espacos("".join(partes))
        # StringBuilder e +=: pedaços do mesmo comando ficam numa ficha só.
        var = None
        if self.v(ini - 1) == "(" and self.v(ini - 2) in ("append", "StringBuilder", "StringBuffer"):
            r = self.raiz(ini - 2, a - 1)
            if self.v(ini - 2) != "append":
                r = ini - 3
                while r > a and self.v(r) not in (";", "{", "}", "="):
                    r -= 1
                var = self.v(r - 1) if self.v(r) == "=" else None
            elif self.v(r) == "new":
                var = self.v(r - 2) if self.v(r - 1) == "=" else None
            else:
                var = self.v(r)
        elif self.v(ini - 1) in ("=", "+=") and self.nome(ini - 2):
            var = self.v(ini - 2)
            if self.v(ini - 1) == "=" and not re.search(rf"\{{{re.escape(var)}\}}", texto):
                sql_vars.pop(var, None)
        if var and var in sql_vars:
            f = self.fatos[sql_vars[var]]
            f["fim"] = max(f["fim"], self.linha_fim(ultimo))
            novo = espacos(f["texto"] + " " + texto.replace("{" + var + "}", ""))
            self.fatos[sql_vars[var]] = {**f, **self.analisar(novo), "montado": True}
        elif self.parece_sql(texto) or SQL_ABERTO.match(texto) and (var or len(texto) > 7):
            self.emitir_sql(texto, ini, ultimo, dono, "texto")
            if var:
                sql_vars[var] = len(self.fatos) - 1

    @staticmethod
    def parece_sql(texto):
        return len(texto) > 7 and bool(SQL_INICIO.match(texto) or JPQL_FROM.match(texto) or SQL_PEDACO.search(texto))

    @staticmethod
    def analisar(texto, fragmento=False):
        inicio = SQL_INICIO.match(texto) or re.match(r"[\s(]*(?:SELECT|UPDATE|DELETE)\b", texto, re.I)
        if not fragmento and re.match(r"\s*\(", texto):
            texto = texto.strip().lstrip("( ")
        if JPQL_FROM.match(texto) and not inicio:
            d = analisar_sql("SELECT * " + texto)
            d["texto"] = texto
        elif inicio and not fragmento:
            d = analisar_sql(re.sub(r"^\s*DELETE\s+(?!FROM\b)(\w+)\s+(?!FROM\b|WHERE\b)", r"DELETE FROM \1 ", re.sub(
                r"^\s*\{\s*(?:\?\s*=\s*)?", "", texto), flags=re.I))
            d["texto"] = texto
        else:
            d = {**analisar_sql("SELECT * " + texto), "verbo": "FRAGMENTO", "texto": texto}
        if d["verbo"] == "WITH":
            d["verbo"] = "SELECT"
        if d["verbo"] == "NAO_IDENTIFICADO":
            d["verbo"] = "FRAGMENTO"
        d["tabelas"] = [t for t in d["tabelas"] if not t.isdigit()]
        return d

    def emitir_sql(self, texto, a, b, dono, meio, jpql=False, fragmento=False):
        d = self.analisar(texto, fragmento)
        self.fato("SQL", a, b, dono, meio=meio, **({"jpql": True} if jpql else {}), **d)


# --------------------------------------------------------------- MyBatis XML

def extrair_mybatis(texto):
    fatos, prob = [], []
    sem = re.sub(r"<!--.*?-->", lambda m: re.sub(r"[^\n]", " ", m.group()), texto, flags=re.S)
    m = re.search(r"<(?:mapper|sqlMap)\b[^>]*\bnamespace\s*=\s*\"([^\"]+)\"", sem)
    espaco = m.group(1).split(".")[-1] if m else ""
    linha = lambda p: sem.count("\n", 0, p) + 1
    comandos, paragrafos = 0, []
    for m in re.finditer(r"<(select|insert|update|delete|sql|procedure|statement)\b([^>]*)>(.*?)</\1>", sem, re.S):
        ident = (re.search(r"\bid\s*=\s*\"([^\"]+)\"", m.group(2)) or ["", "?"])[1]
        dono = f"{espaco}.{ident}" if espaco else ident
        ini, fim = linha(m.start()), linha(m.end())
        paragrafos.append({"nome": dono, "tipo": m.group(1), "secao": espaco or None, "inicio": ini, "fim": fim})
        corpo = m.group(3)
        for c in re.finditer(r"<(if|when|isNotNull|isNotEmpty|isEqual|isNull|isGreaterThan)\b([^>]*)>", corpo):
            p = m.start(3) + c.start()
            teste = re.search(r"\btest\s*=\s*(\"[^\"]*\"|'[^']*')", c.group(2))
            fatos.append({"tipo": "COND", "inicio": linha(p), "fim": linha(m.start(3) + c.end()), "paragrafo": dono, "verbo": c.group(1).upper(),
                          "texto": html.unescape(teste.group(1)[1:-1] if teste else espacos(c.group(2)))})
        t = re.sub(r"<include\b[^>]*refid\s*=\s*\"([^\"]+)\"[^>]*/?>", r" {include \1} ", corpo)
        t = re.sub(r"<selectKey\b.*?</selectKey>", " ", t, flags=re.S)
        t = re.sub(r"<set\b[^>]*>", " SET ", t)
        t = re.sub(r"<where\b[^>]*>", " WHERE ", t)
        t = re.sub(r"<trim\b[^>]*prefix\s*=\s*\"([^\"]*)\"[^>]*>", r" \1 ", t)
        t = re.sub(r"<!\[CDATA\[(.*?)\]\]>", lambda x: html.escape(x.group(1), quote=False), t, flags=re.S)
        t = espacos(html.unescape(re.sub(r"</?[a-zA-Z][^>]*>", " ", t)))
        for k in re.finditer(r"<selectKey\b[^>]*>(.*?)</selectKey>", corpo, re.S):
            p = m.start(3) + k.start()
            fatos.append({"tipo": "SQL", "inicio": linha(p), "fim": linha(m.start(3) + k.end()), "paragrafo": dono, "meio": "selectKey",
                          **Leitura.analisar(espacos(k.group(1)))})
        comandos += 1
        d = Leitura.analisar(t, fragmento=m.group(1) == "sql")
        if m.group(1) != "sql" and d["verbo"] == "FRAGMENTO" and "{include" not in t:
            prob.append({"linha": ini, "motivo": f"comando {ident} não identificado: {t[:80]}"})
        fatos.append({"tipo": "SQL", "inicio": ini, "fim": fim, "paragrafo": dono, "meio": f"<{m.group(1)}>", **d})
    bruto = len(re.findall(r"<(?:select|insert|update|delete|sql|procedure|statement)\b", sem))
    if bruto != comandos:
        prob.append({"linha": 1, "motivo": f"{bruto} comandos no XML, {comandos} extraídos"})
    fatos.sort(key=lambda f: (f["inicio"], f["fim"]))
    return {"program_id": None, "paragrafos": paragrafos, "fatos": fatos, "problemas": prob}


# ------------------------------------------------------------------- entrada

def e_programa(caminho, linhas):
    if caminho.suffix.lower() == ".xml":
        return any(re.search(r"<(?:mapper|sqlMap)\b", l) for l in linhas[:60])
    return caminho.name not in ("package-info.java", "module-info.java")


def formas(caminho, linhas):
    if caminho.suffix.lower() == ".xml":
        return [linhas]
    return [separar_simbolos("\n".join(linhas))[1].split("\n")]


def extrair(caminho, linhas):
    texto = "\n".join(linhas)
    if caminho.suffix.lower() == ".xml":
        return {"tipo": "mybatis", **extrair_mybatis(texto)}
    x = Leitura(texto)
    prob = x.problemas
    if not [p for p in prob if not p.get("aviso")]:
        # Prova de contagem: nenhum if, case ou throw do fonte pode ficar sem ficha.
        for palavra, tipo, verbo in (("if", "COND", "IF"), ("throw", "ERRO", "THROW"), ("catch", "COND", "CATCH")):
            bruto = sum(1 for i, s in enumerate(x.sim) if s.t == "id" and s.v == palavra)
            obtido = sum(1 for f in x.fatos if f["tipo"] == tipo and f["verbo"] == verbo)
            if bruto != obtido:
                prob.append({"linha": 1, "motivo": f"{bruto} '{palavra}' no fonte, {obtido} extraídos"})
    if re.search(r"\b(?:CriteriaBuilder|JPAQueryFactory|DSLContext|DetachedCriteria)\b|\bSpecification<", x.limpo):
        prob.append({"linha": 1, "aviso": True, "motivo": "consulta montada por código (Criteria, QueryDSL ou jOOQ): leia à mão, não vira ficha de SQL"})
    x.fatos.sort(key=lambda f: (f["inicio"], f["fim"]))
    repos = {c["simples"]: c["repositorio"] for c in x.classes if c.get("repositorio")}
    return {"tipo": "java", "program_id": None, "pacote": getattr(x, "pacote", ""),
            "classes": [{"nome": c["simples"], "especie": c["especie"], "estende": [t for t, _ in c["estende"]]} for c in x.classes],
            **({"repositorios": repos} if repos else {}),
            "paragrafos": x.paragrafos, "fatos": x.fatos, "problemas": prob}
