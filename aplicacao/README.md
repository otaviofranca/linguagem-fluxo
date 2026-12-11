# Aplicação: a linguagem Fluxo com uma LLM

Etapa 3 do projeto. Uma LLM aprendeu a linguagem Fluxo pela especificação e escreveu três programas, que foram compilados com o compilador Fluxo e executados.

O relatório completo, com o modelo, os prompts, os códigos e as saídas, está em [`aplicacao_fluxo.pdf`](aplicacao_fluxo.pdf).

| Arquivo | O que é |
|---|---|
| `Modelfile` | o arquivo anexado à conversa com a LLM: regras, especificação completa e exemplos. As dez primeiras linhas são configurações do Ollama, para onde ele foi preparado primeiro |
| `ensinar_fluxo.md` | o mesmo texto do `Modelfile`, sem as linhas do Ollama, para usar com qualquer LLM |
| `media.flx` | média de 10 números |
| `maior.flx` | maior dentre 20 números |
| `fibonacci.flx` | 15 primeiros termos da série de Fibonacci |
| `aplicacao_fluxo.pdf` | relatório da etapa 3 |

LLM utilizada: Claude Opus 5.5 (Anthropic), no claude.ai, com esforço de raciocínio médio. Os três programas são a primeira resposta da LLM e compilaram sem erros.

## Como compilar e executar

Os pré-requisitos são os do compilador (veja o [manual](../fluxo/README.md)). No Prompt de Comando do Windows, dentro desta pasta:

```
python ..\fluxo\fluxo.py -o media < media.flx
.\media.exe

python ..\fluxo\fluxo.py -o maior < maior.flx
.\maior.exe

python ..\fluxo\fluxo.py -o fibonacci < fibonacci.flx
.\fibonacci.exe
```

O `media.exe` espera 10 números e o `maior.exe` espera 20, um por linha (reais com ponto: `7.5`). O `fibonacci.exe` não lê dados e mostra:

```
Fibonacci: 0 1 1 2 3 5 8 13 21 34 55 89 144 233 377
```
