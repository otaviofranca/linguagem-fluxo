# Linguagem Fluxo

Fluxo é uma linguagem de programação com sintaxe e regras próprias, criada como projeto final da disciplina de Compiladores (Ciência da Computação, UFPI, 2026.2). O compilador lê um programa Fluxo, verifica erros léxicos, sintáticos e semânticos, gera código intermediário LLVM IR e produz um executável.

Na Fluxo, todo dado se move por um fluxo `=>`, da esquerda para a direita:

```
crie nome : texto
teclado => nome
"Ola, ", nome => tela
```

## Conteúdo

| Pasta | O que tem |
|---|---|
| [`fluxo/`](fluxo/) | o compilador (Python + ANTLR), exemplos, testes e o [manual de uso](fluxo/README.md) |
| [`fluxo/docs/`](fluxo/docs/) | regras léxicas, sintáticas, semânticas e de tradução para LLVM IR |
| [`especificacao/`](especificacao/) | a especificação da linguagem (PDF e fonte em Markdown) |
| [`aplicacao/`](aplicacao/) | a aplicação com uma LLM: o arquivo que ensina a linguagem, os três programas gerados pela LLM e o PDF da etapa 3 ([como executar](aplicacao/README.md)) |

## Começo rápido

Requisitos: Python 3.10+, `pip install antlr4-python3-runtime==4.13.2` e o `clang` (no Windows, o [llvm-mingw](https://github.com/mstorsjo/llvm-mingw/releases)). Detalhes no [manual](fluxo/README.md).

No Prompt de Comando do Windows, dentro de `fluxo/`:

```
python fluxo.py -o programa < exemplos\1_iniciante\iniciante_ok.flx
.\programa.exe
python fluxo.py --fases < demo\fases.flx
python testar.py
```

Autor: Otávio da Conceição França.
