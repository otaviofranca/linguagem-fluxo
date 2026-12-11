# Linguagem Fluxo

Fluxo é uma linguagem de programação com sintaxe e regras próprias, criada como projeto final da disciplina de Compiladores (Ciência da Computação, UFPI, 2026.2, Prof. Glauber Dias Gonçalves).
Aluno: Otávio da Conceição França.

Na Fluxo, todo dado se move por um fluxo `=>`, da esquerda para a direita:

```
crie nome : texto
teclado => nome
"Ola, ", nome => tela
```

O compilador lê um programa Fluxo da **entrada padrão** e:

* se houver erro **léxico, sintático ou semântico**, mostra na saída padrão o erro e a linha onde ocorreu (código de saída 1);
* se não houver erro, **imprime o código intermediário LLVM IR** na saída padrão, grava `programa.ll` e gera o **executável** `programa.exe` com o `clang`.

---

## Começo rápido (Windows)

1. Descompacte o ZIP (botão direito > **Extrair tudo**). Pode ser em qualquer pasta.
2. Abra um terminal dentro da pasta `fluxo`: no Explorer, clique com o botão direito num espaço vazio da pasta e escolha **Abrir no Terminal**.
3. Rode os testes automáticos e um exemplo. Os comandos funcionam no PowerShell e no Prompt de Comando; copie e cole um de cada vez:

```
python testar.py
cmd /c "python fluxo.py -o programa < exemplos\1_iniciante\iniciante_ok.flx"
cmd /c ".\programa.exe < exemplos\1_iniciante\iniciante_ok.entrada"
```

O `testar.py` deve terminar com `33 passaram, 0 falharam, de 33 programas`. O `cmd /c "..."` é necessário porque o PowerShell não aceita o `<` (veja a seção 2).

---

## Onde está cada item do trabalho

| Item do enunciado | Onde está |
|---|---|
| 3.1 Especificação (itens I a V) | [`especificacao/especificacao_fluxo.pdf`](especificacao/especificacao_fluxo.pdf) e os exemplos de cada item em [`especificacao/exemplos/`](especificacao/exemplos/) |
| 3.2 a) Regras léxicas, sintáticas e semânticas | [`fluxo/docs/regras_e_traducao.pdf`](fluxo/docs/regras_e_traducao.pdf), seções 2 a 4, e a gramática [`fluxo/Fluxo.g4`](fluxo/Fluxo.g4) |
| 3.2 b) Tradução da árvore para LLVM IR | [`fluxo/docs/regras_e_traducao.pdf`](fluxo/docs/regras_e_traducao.pdf), seção 5, e o gerador [`fluxo/gerador.py`](fluxo/gerador.py) |
| 3.2 c) Compilador em linha de comando e manual | [`fluxo/fluxo.py`](fluxo/fluxo.py) e este README (seções 1 a 5) |
| 3.2 d) Exemplos de nível iniciante | [`fluxo/exemplos/1_iniciante/`](fluxo/exemplos/1_iniciante/) |
| 3.2 e) Exemplos de nível intermediário | [`fluxo/exemplos/2_intermediario/`](fluxo/exemplos/2_intermediario/) |
| 3.2 f) Exemplos de nível avançado | [`fluxo/exemplos/3_avancado/`](fluxo/exemplos/3_avancado/) |
| 3.3 Aplicação com uma LLM | [`aplicacao/`](aplicacao/): relatório em PDF, os três programas gerados pela LLM e o [README da aplicação](aplicacao/README.md) (seção 6) |

---

## 1. Instalação

### 1.1 Windows

O único programa que precisa ser instalado é o **Python 3.10 ou superior** (https://www.python.org; na instalação, marque *Add python.exe to PATH*). Para conferir, no Prompt de Comando:

```
python --version
```

O resto já vem no ZIP:

| Componente | Onde está | Para quê |
|---|---|---|
| Biblioteca do ANTLR 4.13.2 (`antlr4-python3-runtime`) | `fluxo/antlr4/` | lexer e parser do compilador |
| LLVM / `clang` (llvm-mingw, Windows 64 bits) | `ferramentas/llvm/` | transformar o LLVM IR em executável |

O compilador encontra o `clang` sozinho, nesta ordem: variável de ambiente `FLUXO_CLANG`, pasta `ferramentas/llvm/*/bin/` e `PATH`. Para usar outro `clang`:

```
set FLUXO_CLANG=C:\caminho\para\clang.exe
```

### 1.2 Linux (Ubuntu/Debian)

O `clang` incluído no ZIP é só para Windows. No Linux, instale-o pelo sistema, na **versão 15 ou superior** (o LLVM IR gerado usa ponteiros `ptr`, padrão a partir do LLVM 15):

```
sudo apt install python3 clang
clang --version
```

Se a versão for menor que 15 (o Ubuntu 22.04 instala o 14), use `sudo apt install clang-15` e indique-o com `export FLUXO_CLANG=clang-15`.

A biblioteca do ANTLR já vem em `fluxo/antlr4/`. No Linux, o IR é gerado sem as chamadas específicas do Windows e o executável sai sem a extensão `.exe`. Nos comandos deste README, use `python3` no lugar de `python`, `/` no lugar de `\` e `./programa` no lugar de `.\programa.exe`.

### 1.3 Regenerar o parser (só se `Fluxo.g4` for alterado)

Requer Java 17+ e o `antlr-4.13.2-complete.jar` (https://www.antlr.org/download.html). Dentro da pasta `fluxo`:

```
java -jar antlr-4.13.2-complete.jar -Dlanguage=Python3 -visitor -no-listener -o gerado Fluxo.g4
```

---

## 2. Como compilar um programa

Todos os comandos desta seção são digitados **dentro da pasta `fluxo`**. O código-fonte é lido da **entrada padrão** (redirecionamento `<`):

| Terminal | Comando |
|---|---|
| Prompt de Comando (cmd) | `python fluxo.py -o programa < programa.flx` ou `fluxo -o programa < programa.flx` |
| PowerShell | `cmd /c "python fluxo.py -o programa < programa.flx"` |
| Linux / Git Bash | `python3 fluxo.py -o programa < programa.flx` |

> **PowerShell:** o PowerShell não aceita o `<` (mostra "Operador '<' reservado para uso futuro"). Use o Prompt de Comando ou a forma `cmd /c "..."` da tabela.

Opções:

* `-o nome`: nome do executável gerado (padrão: `programa`, que gera `programa.ll` e `programa.exe`).
* `--so-ir`: só verifica o programa e imprime o LLVM IR, sem gerar executável.
* `--tokens`, `--arvore`, `--simbolos`: mostram o resultado de cada análise do compilador: a lista de tokens (léxica), a árvore sintática anotada com os tipos (sintática) e a tabela de símbolos (semântica). `--fases` mostra as três em ordem.

```
python fluxo.py --fases < demo\fases.flx
python fluxo.py --arvore < demo\arvore.flx
```

No Windows, o executável é gerado com pilha de 64 MB (o padrão é 1 MB), para aguentar recursão profunda e vetores grandes dentro de tarefas.

---

## 3. Como executar o programa gerado

```
.\programa.exe                       (digitando a entrada no teclado)
.\programa.exe < entrada.txt         (no cmd, entrada vinda de um arquivo)
```

Números reais são digitados com ponto: `7.5`.

> **PowerShell:** para enviar um arquivo como entrada, use `cmd /c ".\programa.exe < entrada.txt"`. O pipe do PowerShell (`"10" | .\programa.exe`) coloca caracteres invisíveis (BOM) antes do primeiro valor, e a leitura do número falha. Digitar no teclado funciona normalmente.

---

## 4. Exemplos

Os exemplos ficam em `fluxo/exemplos/`, um diretório por nível. Cada nível tem um programa correto (`_ok`) e um programa com cada tipo de erro (`_erro_lexico`, `_erro_sintatico`, `_erro_semantico`). Cada programa correto tem um `.entrada` (o que é digitado) e um `.esperado` (a saída correta). Os programas com erro têm no `.esperado` as mensagens do compilador.

| Pasta | Conteúdo |
|---|---|
| `0_especificacao/` | os exemplos dos itens I a V da especificação, o programa completo e um teste de todas as regras |
| `1_iniciante/` | declaração, operações, entrada e saída com todos os operadores e tipos; e um programa extra, `multiplicacao.flx`, que multiplica dois inteiros por somas repetidas |
| `2_intermediario/` | atribuição (fluxos) e controle de fluxo: seleção e todas as repetições |
| `3_avancado/` | tarefas com tipos básicos e derivados, escopo local/global, `usa`, constantes e recursão |

A pasta `fluxo/testes/` tem testes de regressão de casos de borda: texto vazio em vetor e molde, divisão por zero, valor digitado do tipo errado, fim da entrada, potência com expoente negativo, nomes com acento, moldes aninhados, troca e cópia de moldes grandes, vetor local de 1 milhão de elementos, recursão com 50 mil chamadas, ciclos sem voltas, ciclo escrito com as palavras do VisuAlg (`ate`, `passo`), linha começando com `-` e uma expressão com 1500 termos.

### 4.1 Compilação com sucesso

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

### 4.2 Erro léxico

```
> python fluxo.py < exemplos\1_iniciante\iniciante_erro_lexico.flx
[linha 3] Erro lexico: simbolo invalido ';'; dica: a Fluxo nao usa ';', cada comando fica em sua linha
[linha 4] Erro lexico: simbolo invalido '$'
Compilacao falhou: 2 erro(s).
```

Quando o erro vem de uma construção de outra linguagem (`%`, `!=`, `f(x)`, `v[0]`, `se ... entao`, `print`...), a mensagem traz uma **dica** de como escrever em Fluxo.

### 4.3 Erro sintático

```
> python fluxo.py < exemplos\2_intermediario\intermediario_erro_sintatico.flx
[linha 3] Erro sintatico: 'x' inesperado; era esperado: '|'
Compilacao falhou: 1 erro(s).
```

### 4.4 Erros semânticos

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

### 4.5 Erro de execução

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

## 5. Testes automáticos

Dentro da pasta `fluxo`:

```
python testar.py
```

Compila todos os programas de `exemplos/` e `testes/`, roda os executáveis com os arquivos `.entrada` e compara com os `.esperado`. Os programas com `_erro` no nome devem falhar na compilação com exatamente as mensagens esperadas; os com `_falha_execucao` devem compilar e terminar com erro de execução. Ao final é mostrado o total (atualmente 33 de 33 passam: 20 exemplos e 13 testes de regressão).

---

## 6. Aplicação com uma LLM (etapa 3)

Uma LLM aprendeu a linguagem pelo arquivo `aplicacao/Modelfile`, que contém a especificação, e escreveu três programas: média de 10 números, maior dentre 20 números e 15 termos da série de Fibonacci. A LLM usada foi o **Claude Opus 5.5** (claude.ai), com esforço de raciocínio médio. Os três programas compilaram e executaram corretamente na primeira tentativa.

| Arquivo | O que é |
|---|---|
| [`aplicacao/aplicacao_fluxo.pdf`](aplicacao/aplicacao_fluxo.pdf) | relatório: modelo, prompts, códigos, comandos e saídas |
| [`aplicacao/prompts_e_comandos.txt`](aplicacao/prompts_e_comandos.txt) | os prompts para colar na LLM e os comandos para compilar e executar |
| [`aplicacao/README.md`](aplicacao/README.md) | detalhes da aplicação |

Para compilar e executar os três programas, abra um terminal **dentro da pasta `aplicacao`** (botão direito num espaço vazio da pasta > **Abrir no Terminal**). Os comandos funcionam no PowerShell e no Prompt de Comando:

```
cmd /c "python ..\fluxo\fluxo.py -o media < media.flx"
.\media.exe

cmd /c "python ..\fluxo\fluxo.py -o maior < maior.flx"
.\maior.exe

cmd /c "python ..\fluxo\fluxo.py -o fibonacci < fibonacci.flx"
.\fibonacci.exe
```

O comando de compilação é o que está entre aspas; o `cmd /c` na frente faz ele funcionar também no PowerShell. O `media.exe` espera 10 números e o `maior.exe` espera 20, digitados um por linha. No Git Bash, use `python ../fluxo/fluxo.py -o media < media.flx` e `./media.exe`.

---

## 7. Estrutura do projeto

```
README.md               este manual
especificacao/          especificação da linguagem (PDF) e os exemplos de cada item
fluxo/                  o compilador
├── fluxo.py            programa principal (linha de comando)
├── fluxo.bat           atalho para o cmd do Windows
├── Fluxo.g4            gramática ANTLR (regras léxicas e sintáticas)
├── gerado/             lexer/parser/visitor gerados pelo ANTLR (Python)
├── antlr4/             biblioteca do ANTLR 4.13.2 (incluída no ZIP)
├── tipos.py            tipos, símbolos, moldes e tarefas
├── semantico.py        análise semântica (tabela de símbolos, escopos, tipos)
├── gerador.py          tradução da árvore para LLVM IR
├── fases.py            visualização das análises (--tokens, --arvore, --simbolos)
├── dicas.py            dicas nas mensagens de erro (construções de outras linguagens)
├── testar.py           testes automáticos dos exemplos e dos testes de regressão
├── exemplos/           programas de exemplo (acerto e erro) por nível
├── testes/             testes de regressão de casos de borda
├── demo/               programas curtos para mostrar as análises (--fases, --arvore)
└── docs/               regras léxicas, sintáticas, semânticas e de tradução (PDF)
aplicacao/              etapa 3: Modelfile, prompts, os três programas da LLM e o relatório
ferramentas/llvm/       clang (llvm-mingw) para Windows 64 bits (incluído no ZIP)
```
