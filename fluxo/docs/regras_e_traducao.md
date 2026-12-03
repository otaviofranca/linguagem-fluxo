# Compilador Fluxo: regras e tradução

<div class="subtitulo">Projeto final – Etapa 2: Desenvolvimento (itens a e b)<br>Teresina, 2026</div>

## 1. Arquitetura do compilador

```txt
  código-fonte .flx (entrada padrão)
          │
          ▼
  ┌───────────────────┐  FluxoLexer (gerado do Fluxo.g4)
  │ 1. Análise léxica │──────────────────────────────────► tokens
  └─────────┬─────────┘
            ▼
  ┌───────────────────┐  FluxoParser (gerado do Fluxo.g4)
  │ 2. Análise        │──────────────────────────────────► árvore sintática
  │    sintática      │
  └─────────┬─────────┘
            ▼
  ┌───────────────────┐  semantico.py + tipos.py
  │ 3. Análise        │  (tabela de símbolos, escopos) ──► árvore anotada
  │    semântica      │
  └─────────┬─────────┘
            ▼
  ┌───────────────────┐  gerador.py
  │ 4. Geração de     │──────────────────────────────────► programa.ll (LLVM IR)
  │    código LLVM IR │
  └─────────┬─────────┘
            ▼
  ┌───────────────────┐  clang (LLVM)
  │ 5. Montagem e     │──────────────────────────────────► programa.exe
  │    ligação        │
  └───────────────────┘
```

| Arquivo | Papel |
|---|---|
| `Fluxo.g4` | gramática ANTLR 4.13.2: regras léxicas (tokens) e sintáticas |
| `gerado/` | lexer, parser e visitor em Python gerados pelo ANTLR a partir do `Fluxo.g4` |
| `tipos.py` | representação dos tipos, símbolos (variáveis, constantes, parâmetros), moldes e tarefas |
| `semantico.py` | analisador semântico: tabela de símbolos com pilha de escopos, verificação de tipos e anotação da árvore |
| `gerador.py` | tradução dirigida pela sintaxe da árvore anotada para LLVM IR (texto) |
| `dicas.py` | dicas acrescentadas às mensagens de erro quando o código usa construções de outras linguagens |
| `fluxo.py` | programa de linha de comando: lê a entrada padrão, reporta erros com a linha, imprime o IR e chama o `clang` |

Cada fase só começa se a anterior não encontrou erros. Os erros são escritos na saída padrão no formato `[linha N] Erro <fase>: <mensagem>`, e o compilador termina com código 1.

---

## 2. Regras léxicas

| Categoria | Tokens / padrão (expressão regular) | Exemplos |
|---|---|---|
| Palavras-chave | `molde crie fixo vale tarefa usa gera faca fim quando outro ciclo durante rumo salto vezes rompe encerra resposta teclado tela inteiro real texto logico verdadeiro falso nega` (também `faça` e `lógico`) | `crie`, `faça` |
| Fluxo | `=>` | `x => tela` |
| Comparação | `=?` `<>?` `<?` `<=?` `>?` `>=?` (todas terminam com `?`) | `a >=? b` |
| Lógicos | `/\` (e) `\/` (ou) | `a /\ b` |
| Aritméticos | `+ - * / ^` | `2 ^ 10` |
| Menos no início da linha | `MENOS_LINHA`: um `-` precedido só de espaços na linha (predicado `inicio_de_linha()` no lexer) | `-5 => x` |
| Delimitadores | `< >` (argumentos) `{ }` (índice/vetor) `[ ]` (molde) `( )` `,` `:` `@` `\|` | `f<x>`, `v{0}`, `a@nome` |
| Número inteiro | `[0-9]+` | `42` |
| Número real | `[0-9]+ '.' [0-9]+` | `3.14` |
| Texto | `'"' ( '\\' [nt"\\] \| ~["\\\r\n] )* '"'` | `"Olá\n"` |
| Identificador | `[\p{L}_] [\p{L}\p{N}_]*` (aceita letras acentuadas) | `média`, `x1` |
| Ignorados | espaços, tabulações, quebras de linha; comentários `~~ ...` e `~* ... *~` | |

* Palavras-chave têm prioridade sobre identificadores (`tela` nunca é um nome de variável).
* O lexer usa o casamento mais longo: `<=?` é um token só, e `<` sozinho é o delimitador de argumentos. Por isso `<`/`>` não conflitam com as comparações.
* Qualquer caractere fora dessas regras (`;`, `$`, `&`, `%`, `=` sozinho…) gera erro léxico com a linha. Texto sem aspas de fechamento e comentário `~*` sem `*~` também são erros léxicos. Só o primeiro erro léxico de cada linha é mostrado (`==` geraria dois).
* Quando o símbolo vem de outra linguagem, a mensagem traz uma dica: `[linha 4] Erro lexico: simbolo invalido '%'; dica: nao ha operador de resto, use 'resto<a, b>' (regra R8)`.

---

## 3. Regras sintáticas

A gramática completa está em `Fluxo.g4` e em EBNF na especificação. As regras principais:

```ebnf
programa  = { molde | tarefa | declaracao | comando } EOF ;
comando   = fonte "=>" etapa { "=>" etapa }                 (* fluxo *)
          | ID "<" [ args ] ">"                             (* chamada *)
          | "quando" guarda { guarda } "fim"                (* seleção *)
          | "ciclo" expr "rumo" expr [ "salto" expr ] "=>" ID "faca" bloco "fim"
          | "ciclo" expr "=>" ID "faca" bloco "fim"
          | "ciclo" expr "vezes" "faca" bloco "fim"
          | "ciclo" "durante" expr "faca" bloco "fim"
          | "rompe" | "encerra" ;
guarda    = "|" ( expr | "outro" ) "faca" bloco ;
```

* Sem terminador de comando. A gramática não precisa de `;` porque todo comando começa por uma palavra-chave (`quando`, `ciclo`…), por um identificador seguido de `<` (chamada) ou por uma fonte, e todo fluxo termina num destino (`tela`, `resposta` ou alvo). Após um destino nenhum operador pode continuar a expressão. O único caso ambíguo era uma chamada `f<x>` seguida de uma linha começando com `-`: `f<x>` + `-5 => y` poderia virar `f<x> - 5 => y`. Por isso o `-` no início da linha é o token `MENOS_LINHA`, que só pode ser o menos unário: ele sempre começa um novo comando.
* Blocos são delimitados por `faca` … `fim`. Nas guardas, o próximo `|` ou o `fim` encerra o bloco anterior, porque `|` não inicia nenhum comando.
* Precedência e associatividade ficam codificadas na ordem das alternativas da regra `expr` (recurso de recursão à esquerda do ANTLR 4). A primeira alternativa liga mais forte: `primario` > `^` (associativo à direita) > `-` unário > `* /` > `+ -` > comparações > `nega` > `/\` > `\/`.
* Erros sintáticos são traduzidos para português com a linha e os tokens esperados. Só o primeiro é mostrado, porque os seguintes costumam ser consequência dele: `[linha 3] Erro sintatico: 'x' inesperado; era esperado: '|'`. Construções de outras linguagens ganham dica (`dicas.py`): `se x >? 3 entao` → `...; dica: em Fluxo a selecao e 'quando | condicao faca ... fim'`; `f(3)` → `chamada de tarefa usa < >`; `v[0]` → `indice de vetor usa chaves`.

---

## 4. Regras semânticas

O analisador (`semantico.py`) visita a árvore em três passadas: (1) registra os moldes e seus campos; (2) registra as assinaturas das tarefas, o que permite chamar uma tarefa antes da declaração e fazer recursão; (3) visita tudo em ordem textual com uma pilha de escopos (o índice 0 é o escopo global, e cada tarefa e cada bloco empilham um novo).

| # | Regra semântica | Exemplo de mensagem de erro |
|---|---|---|
| S1 | Todo nome deve ser declarado antes do uso, e não pode haver dois iguais no mesmo escopo | `'total' nao foi declarado` / `'x' ja foi declarado neste escopo (linha 1)` |
| S2 | Tipos no fluxo: a fonte deve ser compatível com o destino. `inteiro → real` é convertido automaticamente; `real → inteiro` é proibido | `tipo incompativel: valor 'real' nao pode fluir para 'x' do tipo 'inteiro' (use trunca<...>...)` |
| S3 | Formas do fluxo (R2/R3): 1 valor → N destinos; N valores → N destinos; vários valores → 1 `texto`; `tela`/`resposta` devem ser destino único | `2 valores nao combinam com 3 destino(s)` |
| S4 | Vetor não flui inteiro e não vai para a tela; molde só flui para molde do mesmo tipo | `vetor nao flui inteiro para outro vetor; use um ciclo` |
| S5 | Constantes `fixo` e contadores de ciclo são somente leitura | `'i' e o contador do ciclo e so pode ser lido` |
| S6 | `teclado` só lê `inteiro`, `real` ou `texto`, e só flui para variáveis | `teclado so le inteiro, real ou texto` |
| S7 | Operadores: aritméticos exigem números; `/` produz `real` (R8); `quociente`/`resto` exigem inteiros e o divisor não pode ser o literal `0`; comparações exigem números com números ou texto com texto; `/\ \/ nega` exigem `logico` | `operador '*' exige numeros, recebeu 'texto' e 'inteiro'` / `divisao por zero: o divisor de quociente<a, b> e 0` |
| S8 | Condições de `quando` e `ciclo durante` devem ser `logico`; `\| outro` deve ser a última guarda | `condicao do 'quando' deve ser logico, mas e 'inteiro'` |
| S9 | Limites e salto de `ciclo ... rumo` e a quantidade de `vezes` são `inteiro`; o salto não pode ser o literal `0`; `ciclo v => x` exige variável vetor | `so vetores fluem elemento a elemento` / `o salto do ciclo nao pode ser zero` |
| S10 | `rompe` só dentro de ciclo | `'rompe' so pode ser usado dentro de ciclo` |
| S11 | Chamadas: número e tipo dos argumentos iguais aos parâmetros. Vetor e molde devem ser variáveis (passagem por referência); `T{}` aceita qualquer tamanho | `parametro 'v' da tarefa 'media' espera 'real{}', recebeu 'inteiro{3}'` |
| S12 | Tarefa sem `gera` não pode ser usada em expressão nem como estágio do meio | `tarefa 'incrementa' nao gera valor e nao pode ser usada em expressao` |
| S13 | Retorno: tarefa com `gera T` precisa de algum `valor => resposta` compatível com `T`; `resposta` não existe fora de tarefa nem em tarefa sem `gera`. Um caminho que chega ao `fim` sem resposta devolve o valor padrão de `T` | `tarefa 'media' gera 'real' mas nenhum valor flui para 'resposta'` |
| S14 | Regra do `usa` (R10): dentro de uma tarefa, uma variável global só é visível se declarada em `usa`. Constantes `fixo` são sempre visíveis | `a tarefa 'f' so pode usar a variavel global 'total' se declarar 'usa total'` |
| S15 | Índice de vetor é `inteiro` e o tamanho vai de 1 a 2147483647; campo `@c` deve existir no molde; um molde não pode conter a si mesmo | `molde 'Ponto' nao possui campo 'z'` |

Nomes desconhecidos que vêm de outras linguagens também ganham dica: `tarefa 'print' nao foi declarada; dica: em Fluxo a saida e um fluxo: 'valores => tela'` e `tipo 'int' nao existe ...; dica: os tipos basicos sao inteiro, real, texto e logico`.

O analisador anota a árvore para o gerador: `fx_tipo` (tipo de cada expressão), `fx_sim` (símbolo referenciado), `fx_tarefa`/`fx_nativa` (o que é chamado) e `fx_modo` (a forma de cada fluxo: `tela`, `resposta`, `texto`, `espalha`, `pares`, `chamada`, `teclado`).

---

## 5. Regras de tradução para LLVM IR (item b)

A tradução é dirigida pela sintaxe: o gerador (`gerador.py`) visita a árvore anotada e cada nó emite instruções LLVM em texto, no estilo do código de três endereços (cada instrução tem um resultado e até dois operandos, em temporários `%tN`). Toda expressão devolve o par *(valor, tipo)*.

### 5.1 Tipos

| Fluxo | LLVM | Observação |
|---|---|---|
| `inteiro` | `i32` | |
| `real` | `double` | constantes em hexadecimal exato (`0x3FF8000000000000` = 1.5) |
| `logico` | `i1` | |
| `texto` | `ptr` | aponta para bytes UTF-8 terminados em `\0` |
| `T{N}` | `[N x T]` | parâmetro `T{}` vira o par `ptr, i32 tamanho` |
| `molde M` | `%"M.M" = type { ... }` | parâmetro molde vira `ptr` (referência) |

### 5.2 Declarações e armazenamento

| Construção | Tradução |
|---|---|
| global `crie x : T` | `@g.x = global T <padrão>`; se houver valor inicial calculado, um `store` no início de `main` |
| `fixo K : T vale literal` | `@g.K = constant T literal` |
| local / parâmetro básico | `%x.N = alloca T` no bloco `entry` da função, seguido de `store` |
| `molde` | definição `%"M.Nome" = type { campos }` no topo do módulo |
| acesso `v{i}` | `call @fluxo.circular(i, N)` (regra R7) + `getelementptr [N x T], ptr v, i32 0, i32 idx` |
| acesso `m@campo` | `getelementptr %"M.Nome", ptr m, i32 0, i32 <posição do campo>` |
| vetor / molde sem valor inicial | global: `zeroinitializer`; local: `call @llvm.memset` com o tamanho em bytes calculado pelo próprio LLVM (`getelementptr T, ptr null, i32 1` + `ptrtoint`). Um `texto` lido de elemento ou campo passa por `call @fluxo.texto`, que troca o ponteiro nulo por `""` (o padrão de `texto`) |
| nomes | identificadores com acento viram ASCII (`média` → `@g.media`); se dois nomes ficarem iguais (`ação` e `acao`), o segundo recebe um sufixo (`@g.acao.2`) |

### 5.3 Expressões

| Fluxo | LLVM IR |
|---|---|
| `a + b`, `a - b`, `a * b` (inteiros) | `add` / `sub` / `mul i32` |
| idem com algum real | `sitofp` nos inteiros + `fadd` / `fsub` / `fmul double` |
| `a / b` (R8) | sempre `sitofp` + `fdiv double` |
| `quociente<a,b>` / `resto<a,b>` | `sdiv` / `srem i32`; se o divisor não for uma constante, antes vem o teste de zero (seção 5.6) |
| `a ^ b` | inteiros: `call @fluxo.potencia` (expoente negativo dá a parte inteira: `2 ^ -1 = 0`); reais: `call @pow` |
| `-a` | `sub i32 0, a` ou `fneg double a` |
| comparação de inteiros | `icmp eq/ne/slt/sle/sgt/sge i32` |
| comparação de reais (R9) | `call i32 @fluxo.compara(a, b)` (−1, 0 ou 1 com tolerância) + `icmp <op> i32 c, 0` |
| comparação de textos | `call @strcmp` + `icmp <op> i32 c, 0` |
| `a /\ b`, `a \/ b` | curto-circuito: `br i1` para avaliar o lado direito só quando necessário + `phi i1` |
| `nega a` | `xor i1 a, true` |
| `f<x, y>` | `call T @t.f(args)` (vetor: `ptr, i32 tam`; molde: `ptr`) |

### 5.4 Comandos

| Fluxo | Tradução |
|---|---|
| `v => x` | avalia `v`, converte se preciso, `store` em `x` |
| `a => b` (molde inteiro) | `call @llvm.memcpy` com o tamanho do molde; na troca `a, b => b, a`, cada molde é copiado antes para um temporário |
| `v => x, y` (R2) | um único valor, um `store` por destino |
| `a, b => x, y` (R2) | avalia todos os valores antes dos `store` (por isso a troca funciona) |
| `a, b, c => t` (R3) | `snprintf(null, 0, fmt, ...)` mede, `malloc` aloca e `snprintf` escreve o texto |
| `v => f => g => x` (R4) | `call @t.f(v)` e o resultado vira argumento de `call @t.g(...)` |
| `a, b => tela` | uma chamada `printf` com formato montado em compilação (`%d`, `%.10g`, `%s`) e `\n` |
| `teclado => x, y` | `scanf("%d")`, `scanf("%lf")` ou `malloc(256)` + `scanf(" %255[^\n]")`, conforme o tipo; o retorno de cada `scanf` vai para `call @fluxo.leitura(lidos, linha)` |
| `valor => resposta` | `ret T valor` |
| `quando \| c1 faca B1 \| c2 faca B2 \| outro faca B3 fim` (R5) | cadeia de `br i1 cK, label %guarda.sim, label %guarda.nao`; cada bloco termina com `br label %quando.fim` |
| `ciclo a rumo b salto s => i` (R6) | `store a` em `i`; blocos `ciclo.teste` (`icmp sle`, ou `sge` se o salto for negativo), `ciclo.corpo`, `ciclo.salto` (`add`) e `ciclo.fim`. Salto calculado: o sinal é decidido com `select` e o zero gera erro de execução |
| `ciclo v => x` | contador oculto de 0 a N−1; a cada volta, `load` de `v{idx}` e `store` em `x` (molde: `memcpy`) |
| `ciclo N vezes` | contador oculto de 1 a N |
| `ciclo durante c` | blocos `durante.teste` / `durante.corpo` / `durante.fim` |
| `rompe` / `encerra` | `br label %<fim do ciclo>` / `ret` |
| programa principal | função `@main` que termina com `ret i32 0`; no Windows chama `SetConsoleOutputCP(65001)` para a acentuação aparecer certa |

### 5.5 Exemplo de tradução

```flx
crie total : inteiro vale 0
tarefa dobro<n : inteiro> usa total gera inteiro faca
    total + 1 => total
    n * 2 => resposta
fim
crie v : real{3} vale {1.5, 2, 3}
crie x : real
ciclo 1 rumo 3 => i faca
    quando
      | v{i} >? 1.9 /\ i <>? 2 faca
            v{i} / 2, dobro<i> => x, total
    fim
fim
```

Trecho do LLVM IR gerado (`python fluxo.py --so-ir < mini.flx`):

```txt
define i32 @t.dobro(i32 %p.n) {                 ; tarefa dobro (usa total)
entry:
  %n.1 = alloca i32
  store i32 %p.n, ptr %n.1
  %t1 = load i32, ptr @g.total                  ; global liberada pelo 'usa'
  %t2 = add i32 %t1, 1
  store i32 %t2, ptr @g.total
  %t3 = load i32, ptr %n.1
  %t4 = mul i32 %t3, 2
  ret i32 %t4                                   ; n * 2 => resposta
}
...
ciclo.teste.3:                                  ; ciclo 1 rumo 3 => i
  %t10 = load i32, ptr %i.2
  %t11 = icmp sle i32 %t10, 3
  br i1 %t11, label %ciclo.corpo.4, label %ciclo.fim.6
ciclo.corpo.4:
  %t12 = load i32, ptr %i.2
  %t13 = call i32 @fluxo.circular(i32 %t12, i32 3)          ; R7: vetor circular
  %t14 = getelementptr inbounds [3 x double], ptr @g.v, i32 0, i32 %t13
  %t15 = load double, ptr %t14
  %t17 = call i32 @fluxo.compara(double %t15, double 0x3FFE666666666666) ; R9
  %t16 = icmp sgt i32 %t17, 0                   ; v{i} >? 1.9
  br i1 %t16, label %e.dir.8, label %e.fim.9    ; /\ em curto-circuito
e.dir.8:
  %t18 = load i32, ptr %i.2
  %t19 = icmp ne i32 %t18, 2                    ; i <>? 2
  br label %e.fim.9
e.fim.9:
  %t20 = phi i1 [ false, %ciclo.corpo.4 ], [ %t19, %e.dir.8 ]
  br i1 %t20, label %guarda.sim.10, label %guarda.nao.11
guarda.sim.10:                                  ; v{i} / 2, dobro<i> => x, total
  ...
  %t25 = fdiv double %t24, %t26                 ; R8: '/' sempre real
  %t28 = call i32 @t.dobro(i32 %t27)
  store double %t25, ptr @g.x                   ; R2: pares, depois de avaliar tudo
  store i32 %t28, ptr @g.total
  br label %quando.fim.7
```

### 5.6 Erros de execução

Divisão inteira por zero, salto de ciclo igual a zero e leitura que falha (valor do tipo errado ou fim da entrada) não travam o programa nem seguem com lixo: o gerador emite um teste que, se falhar, chama `@fluxo.erro` com a linha do código-fonte. Cada `scanf` tem o retorno conferido por `@fluxo.leitura`. Trecho real de `quociente<a, b> => tela` (linha 3):

```txt
  %t5 = icmp eq i32 %t4, 0                       ; divisor e zero?
  br i1 %t5, label %erro.zero.1, label %nao.zero.2
erro.zero.1:
  call void @fluxo.erro(i32 3, ptr @.str.2)      ; "divisao por zero em quociente<a, b>"
  unreachable
nao.zero.2:
  %t6 = sdiv i32 %t3, %t4
```

Ao executar: `Erro de execucao na linha 3: divisao por zero em quociente<a, b>`, com código de saída 1. Com divisor constante (`quociente<x, 2>`) o teste não é emitido, e o divisor literal `0` já é recusado na compilação (S7).

### 5.7 Rotinas de apoio (incluídas em todo módulo)

| Rotina | Regra | Implementação |
|---|---|---|
| `@fluxo.circular(i, n)` | R7 | `r = srem i, n`; se `r < 0`, `r + n` |
| `@fluxo.compara(a, b)` | R9 | iguais se `\|a − b\| ≤ 10⁻⁹; max(1, \|a\|, \|b\|)`; senão −1 ou 1 |
| `@fluxo.potencia(b, e)` | `^` inteiro | laço com `phi` multiplicando `e` vezes; com `e < 0`, a parte inteira de `1 / b^\|e\|` |
| `@fluxo.texto(t)` | padrão de `texto` | ponteiro nulo (vetor/molde ainda não preenchido) vira `""` |
| `@fluxo.erro(linha, msg)` | erros de execução | `printf` da linha e da mensagem + `exit(1)` |
| `@fluxo.leitura(lidos, linha)` | leitura do teclado | se o `scanf` não leu 1 valor: erro "o valor digitado nao combina com o tipo da variavel" ou, no fim da entrada, "a entrada terminou antes desta leitura" |

Bibliotecas externas usadas pelo IR: `printf`, `scanf`, `snprintf`, `malloc`, `strcmp`, `pow`, `sqrt`, `fabs`, `round`, `abs`, `exit` (biblioteca C) e, no Windows, `SetConsoleOutputCP`/`SetConsoleCP` (kernel32). Também são usados os intrínsecos `llvm.memset` e `llvm.memcpy`. O `clang` liga tudo e gera o executável nativo; no Windows, com pilha de 64 MB (o padrão é 1 MB), para recursão profunda e vetores grandes dentro de tarefas.
