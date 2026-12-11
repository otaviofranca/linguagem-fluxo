# Compilador da linguagem Fluxo

Compilador da linguagem **Fluxo**, projeto final de Compiladores (UFPI, 2026.2, Prof. Glauber Dias Gonçalves).
Aluno: Otávio da Conceição França.

O compilador lê um programa Fluxo da **entrada padrão** e:

* se houver erro **léxico, sintático ou semântico**, mostra na saída padrão o erro e a linha onde ocorreu (código de saída 1);
* se não houver erro, **imprime o código intermediário LLVM IR** na saída padrão, grava `programa.ll` e gera o **executável** `programa.exe` com o `clang`.

A especificação da linguagem está em `especificacao_fluxo.pdf` (no repositório, na pasta `especificacao/`, ao lado de `fluxo/`). As regras léxicas, sintáticas, semânticas e de tradução estão em `docs/regras_e_traducao.pdf`.

---

## 1. Pré-requisitos e instalação

| Programa | Versão | Para quê | Obrigatório? |
|---|---|---|---|
| Python | 3.10 ou superior | executar o compilador | sim |
| `antlr4-python3-runtime` | **4.13.2** | biblioteca do ANTLR usada pelo lexer/parser | sim |
| LLVM / `clang` | 15 ou superior | transformar o LLVM IR em executável | sim |
| Java + `antlr-4.13.2-complete.jar` | Java 17+ | só para **regenerar** o parser se o `Fluxo.g4` mudar | não |

### 1.1 Windows

1. Instale o Python 3 (https://www.python.org, marcando *Add python.exe to PATH*).
2. Instale a biblioteca do ANTLR:
   ```
   pip install antlr4-python3-runtime==4.13.2
   ```
3. Instale o LLVM com `clang`, que também precisa de um *linker* e da biblioteca C. A forma mais simples, sem precisar de administrador nem do Visual Studio, é o **llvm-mingw**:
   * baixe `llvm-mingw-<versão>-ucrt-x86_64.zip` em https://github.com/mstorsjo/llvm-mingw/releases;
   * extraia para a pasta `ferramentas/llvm/`, ao lado da pasta `fluxo/`, de forma que exista `ferramentas/llvm/llvm-mingw-<versão>-ucrt-x86_64/bin/clang.exe`.

   O compilador procura o `clang` nesta ordem: variável de ambiente `FLUXO_CLANG`, pasta `../ferramentas/llvm/*/bin/` e `PATH`. Se o `clang` estiver em outro lugar:
   ```
   set FLUXO_CLANG=C:\caminho\para\clang.exe
   ```

### 1.2 Linux (Ubuntu/Debian)

```
sudo apt install python3 python3-pip clang
pip install antlr4-python3-runtime==4.13.2
```

No Linux, o IR é gerado sem as chamadas específicas do Windows e o executável sai sem a extensão `.exe`.

---

## 2. Como compilar um programa

O código-fonte é lido da **entrada padrão** (redirecionamento `<`):

| Terminal | Comando |
|---|---|
| Prompt de comando (cmd) | `python fluxo.py -o programa < programa.flx` ou `fluxo -o programa < programa.flx` |
| PowerShell | `cmd /c "python fluxo.py -o programa < programa.flx"` |
| Linux / Git Bash | `python3 fluxo.py -o programa < programa.flx` |

Opções:

* `-o nome`: nome do executável gerado (padrão: `programa`, que gera `programa.ll` e `programa.exe`).
* `--so-ir`: só verifica o programa e imprime o LLVM IR, sem gerar executável.
* `--tokens`, `--arvore`, `--simbolos`: mostram o resultado de cada análise do compilador: a lista de tokens (léxica), a árvore sintática anotada com os tipos (sintática) e a tabela de símbolos (semântica). `--fases` mostra as três em ordem. Exemplos: `python fluxo.py --fases < demo\fases.flx` e, para uma árvore pequena de uma expressão, `python fluxo.py --arvore < demo\arvore.flx`.

No Windows, o executável é gerado com pilha de 64 MB (o padrão é 1 MB), para aguentar recursão profunda e vetores grandes dentro de tarefas.

Para executar o programa gerado:

```
.\programa.exe                       (digitando a entrada no teclado)
.\programa.exe < entrada.txt         (no cmd, entrada vinda de arquivo)
```

Números reais são digitados com ponto: `7.5`.

> **Atenção, PowerShell:** o PowerShell 5.1 não aceita `<`, e o pipe (`"10" | .\programa.exe`) insere um caractere invisível (BOM) que atrapalha a leitura de números. Use `cmd /c ".\programa.exe < entrada.txt"` ou digite os valores no teclado.

---

## 3. Exemplos

Os exemplos ficam em `exemplos/`, um diretório por nível. Cada nível tem um programa correto (`_ok`) e um programa com cada tipo de erro (`_erro_lexico`, `_erro_sintatico`, `_erro_semantico`). Cada programa correto tem um `.entrada` (o que é digitado) e um `.esperado` (a saída correta). Os programas com erro têm no `.esperado` as mensagens do compilador.

| Pasta | Conteúdo |
|---|---|
| `0_especificacao/` | os exemplos dos itens I a V da especificação, o programa completo e um teste de todas as regras |
| `1_iniciante/` | declaração, operações, entrada e saída com todos os operadores e tipos; e um programa extra, `multiplicacao.flx`, que multiplica dois inteiros por somas repetidas |
| `2_intermediario/` | atribuição (fluxos) e controle de fluxo: seleção e todas as repetições |
| `3_avancado/` | tarefas com tipos básicos e derivados, escopo local/global, `usa`, constantes e recursão |

A pasta `testes/` tem testes de regressão de casos de borda: texto vazio em vetor e molde, divisão por zero, valor digitado do tipo errado, fim da entrada, potência com expoente negativo, nomes com acento, moldes aninhados, troca e cópia de moldes grandes, vetor local de 1 milhão de elementos, recursão com 50 mil chamadas, ciclos sem voltas, ciclo escrito com as palavras do VisuAlg (`ate`, `passo`), linha começando com `-` e uma expressão com 1500 termos.

### 3.1 Compilação com sucesso

```
> python fluxo.py -o iniciante < exemplos\1_iniciante\iniciante_ok.flx
; ============================================================
;  Codigo LLVM IR gerado pelo compilador Fluxo
; ============================================================
target triple = "x86_64-w64-windows-gnu"
...                                         (todo o LLVM IR é impresso)
define i32 @main() {
...
}
Executavel gerado: iniciante.exe

> .\iniciante.exe < exemplos\1_iniciante\iniciante_ok.entrada
Produto, quantidade e preco:
soma: 12  subtracao: 8
multiplicacao: 25  divisao: 2.5
potencia: 100  negativo: -2.5
quociente: 2  resto: 2
=? verdadeiro  <>? falso  <? verdadeiro
<=? verdadeiro  >? falso  >=? verdadeiro
promocao: verdadeiro  ou falso: verdadeiro  nega: falso
item: Caneta azul x10 = 25
precos: 10.5 20 7.25  ultimo: 7.25
0.1 + 0.2 =? 0.3 -> verdadeiro
```

### 3.2 Erro léxico

```
> python fluxo.py < exemplos\1_iniciante\iniciante_erro_lexico.flx
[linha 3] Erro lexico: simbolo invalido ';'; dica: a Fluxo nao usa ';', cada comando fica em sua linha
[linha 4] Erro lexico: simbolo invalido '$'
Compilacao falhou: 2 erro(s).
```

Quando o erro vem de uma construção de outra linguagem (`%`, `!=`, `f(x)`, `v[0]`, `se ... entao`, `print`...), a mensagem traz uma **dica** de como escrever em Fluxo.

### 3.3 Erro sintático

```
> python fluxo.py < exemplos\2_intermediario\intermediario_erro_sintatico.flx
[linha 3] Erro sintatico: 'x' inesperado; era esperado: '|'
Compilacao falhou: 1 erro(s).
```

### 3.4 Erros semânticos

```
> python fluxo.py < exemplos\3_avancado\avancado_erro_semantico.flx
[linha 6] Erro semantico: a tarefa 'incrementa' so pode usar a variavel global 'contador' se declarar 'usa contador'
[linha 9] Erro semantico: tarefa 'dobro' gera 'inteiro' mas recebe 'real' em resposta
[linha 16] Erro semantico: tarefa 'media' gera 'real' mas nenhum valor flui para 'resposta'
[linha 18] Erro semantico: molde 'Ponto' nao possui campo 'z'
[linha 19] Erro semantico: tarefa 'mostra' nao gera valor; use 'encerra'
[linha 22] Erro semantico: tarefa 'dobro' espera 1 valor(es), recebeu 2
[linha 23] Erro semantico: parametro 'v' da tarefa 'media' espera 'real{}', recebeu 'inteiro{3}'
[linha 24] Erro semantico: parametro 'p' da tarefa 'mostra' espera 'Ponto', recebeu 'inteiro'
[linha 25] Erro semantico: tarefa 'incrementa' nao gera valor e nao pode ser usada em expressao
[linha 26] Erro semantico: tarefa 'fatorial' nao foi declarada
Compilacao falhou: 10 erro(s).
```

Se houver erro léxico, só os erros léxicos são mostrados (um por linha). Se houver erro sintático, só o primeiro é mostrado, porque os seguintes costumam ser consequência dele. Erros semânticos são todos mostrados.

### 3.5 Erro de execução

Divisão inteira por zero, salto de ciclo zero, valor digitado que não combina com o tipo (letras num `inteiro`) e fim da entrada antes de uma leitura não travam o programa nem seguem com lixo: ele mostra a linha e termina com código 1.

```
> python fluxo.py -o divisao < testes\divisao_zero_falha_execucao.flx
...
> .\divisao.exe
10
0
resto: 1
Erro de execucao na linha 6: divisao por zero em quociente<a, b>
```

---

## 4. Testes automáticos

```
python testar.py
```

Compila todos os programas de `exemplos/` e `testes/`, roda os executáveis com os arquivos `.entrada` e compara com os `.esperado`. Os programas com `_erro` no nome devem falhar na compilação com exatamente as mensagens esperadas; os com `_falha_execucao` devem compilar e terminar com erro de execução. Ao final é mostrado o total (atualmente 33 de 33 passam: 20 exemplos e 13 testes de regressão).

---

## 5. Estrutura do projeto

```
fluxo/
├── fluxo.py          programa principal (linha de comando)
├── fluxo.bat         atalho para o cmd do Windows
├── Fluxo.g4          gramática ANTLR (regras léxicas e sintáticas)
├── gerado/           lexer/parser/visitor gerados pelo ANTLR (Python)
├── tipos.py          tipos, símbolos, moldes e tarefas
├── semantico.py      análise semântica (tabela de símbolos, escopos, tipos)
├── gerador.py        tradução da árvore para LLVM IR
├── dicas.py          dicas nas mensagens de erro (construções de outras linguagens)
├── testar.py         testes automáticos dos exemplos e dos testes de regressão
├── exemplos/         programas de exemplo (acerto e erro) por nível
├── testes/           testes de regressão de casos de borda
├── demo/             programas curtos para mostrar as análises (--fases, --arvore)
└── docs/             regras léxicas, sintáticas, semânticas e de tradução
```

### Regenerar o parser (só se `Fluxo.g4` for alterado)

```
java -jar antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor -no-listener -o gerado Fluxo.g4
```

O `.jar` está em https://www.antlr.org/download.html (*Complete ANTLR 4.13.2 Java binaries jar*).
