# Aplicação: a linguagem Fluxo com uma LLM

Etapa 3 do projeto. Uma LLM aprendeu a linguagem Fluxo pela especificação e escreveu três programas, que foram compilados com o compilador Fluxo e executados.

O relatório completo, com o modelo, os prompts, os códigos e as saídas, está em [`aplicacao_fluxo.pdf`](aplicacao_fluxo.pdf).

| Arquivo | O que é |
|---|---|
| `Modelfile` | o arquivo anexado à conversa com a LLM: regras, especificação completa e exemplos. As dez primeiras linhas são configurações do Ollama, para onde ele foi preparado primeiro |
| `prompts_e_comandos.txt` | os três prompts para colar na LLM, junto com o `Modelfile`, e os comandos para compilar e executar |
| `media.flx` | média de 10 números |
| `maior.flx` | maior dentre 20 números |
| `fibonacci.flx` | 15 primeiros termos da série de Fibonacci |
| `aplicacao_fluxo.pdf` | relatório da etapa 3 |

LLM utilizada: Claude Opus 5.5 (Anthropic), no claude.ai, com esforço de raciocínio médio. Os três programas são a primeira resposta da LLM e compilaram sem erros.

## Como compilar e executar

No Windows, basta ter o Python instalado: o ZIP já traz o `clang` e a biblioteca do ANTLR (veja a seção 1 do [README principal](../README.md)).

Abra um terminal dentro desta pasta: no Explorer, clique com o botão direito num espaço vazio da pasta `aplicacao` e escolha **Abrir no Terminal**. Os comandos abaixo funcionam no PowerShell e no Prompt de Comando; copie e cole um de cada vez:

```
cmd /c "python ..\fluxo\fluxo.py -o media < media.flx"
.\media.exe

cmd /c "python ..\fluxo\fluxo.py -o maior < maior.flx"
.\maior.exe

cmd /c "python ..\fluxo\fluxo.py -o fibonacci < fibonacci.flx"
.\fibonacci.exe
```

O comando de compilação é o que está entre aspas (`python ..\fluxo\fluxo.py -o media < media.flx`). O `cmd /c` na frente faz ele funcionar também no PowerShell, que não aceita o `<`.

Ao compilar, o compilador mostra o código LLVM IR na tela e termina com a linha `Executavel gerado: media.exe`, que indica sucesso. Se aparecer "O sistema não pode encontrar o arquivo especificado", o terminal não está dentro da pasta `aplicacao`: entre nela com `cd aplicacao`.

No Git Bash (terminal `MINGW64`), use barras normais: `python ../fluxo/fluxo.py -o media < media.flx` e `./media.exe`.

O `media.exe` espera 10 números e o `maior.exe` espera 20, digitados um por linha (reais com ponto: `7.5`). O `fibonacci.exe` não lê dados e mostra:

```
Fibonacci: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
```
