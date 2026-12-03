"""Dicas acrescentadas as mensagens de erro quando o programa usa construcoes
de outras linguagens (C, Python, Java, VisuAlg/Portugol...).

As dicas so aparecem junto de um erro que ja existe; nunca aceitam o codigo.
Exemplo: [linha 2] Erro lexico: simbolo invalido '%'; dica: nao ha operador...
"""

# palavra de outra linguagem -> como se escreve em Fluxo
PALAVRAS = {}


def _registra(palavras, dica):
    for p in palavras.split():
        PALAVRAS[p] = dica


_registra("se if", "em Fluxo a selecao e 'quando | condicao faca ... fim'")
_registra("senao else elif elsif", "em Fluxo use '| outro faca' dentro do 'quando'")
_registra("entao then", "a guarda do 'quando' e '| condicao faca'")
_registra("enquanto while", "em Fluxo use 'ciclo durante condicao faca ... fim'")
_registra("para for", "em Fluxo use 'ciclo inicio rumo final => i faca ... fim'")
_registra("ate até", "o intervalo do ciclo usa 'rumo': ciclo 1 rumo 10 => i faca")
_registra("passo", "o incremento do ciclo usa 'salto': ciclo 0 rumo 10 salto 2 => i faca")
_registra("repita repeat do", "em Fluxo use 'ciclo durante condicao faca ... fim'")
_registra("retorne retorna return", "em Fluxo o resultado flui para a resposta: 'valor => resposta'")
_registra("escreva escreval imprima mostre print println printf puts",
          "em Fluxo a saida e um fluxo: 'valores => tela'")
_registra("leia input scanf read", "em Fluxo a entrada e um fluxo: 'teclado => variavel'")
_registra("var let", "declare com 'crie nome : tipo'")
_registra("const", "constante se declara com 'fixo NOME : tipo vale valor'")
_registra("funcao procedimento function def func void",
          "declare com 'tarefa nome<p : tipo> gera tipo faca ... fim'")
_registra("fimse fimpara fimenquanto fimfuncao end endif", "todo bloco termina com 'fim'")
_registra("break", "para sair do ciclo use 'rompe'")
_registra("e and", "o 'e' logico e '/\\'")
_registra("ou or", "o 'ou' logico e '\\/'")
_registra("nao not", "a negacao logica e 'nega'")
_registra("mod", "o resto da divisao e 'resto<a, b>'")
_registra("div", "a divisao inteira e 'quociente<a, b>'")
_registra("struct class record registro", "registro se declara com 'molde Nome [ campo : tipo ]'")

# nomes de tipo de outras linguagens
TIPOS = set("int integer float double string str bool boolean char caractere cadeia "
            "inteira logica decimal long".split())


def palavra(nome):
    """Dica para um nome de outra linguagem, ou ''."""
    return PALAVRAS.get(nome, "")


def tipo(nome):
    if nome in TIPOS:
        return "os tipos basicos sao inteiro, real, texto e logico"
    return ""


# primeiro caractere de um erro lexico -> dica
SIMBOLOS = {
    "=": "use '=>' para guardar (5 => x), 'vale' ao declarar (crie x : inteiro vale 5) "
         "e '=?' para comparar",
    ".": "campo de molde usa '@' (p@nome) e numero real precisa do zero (0.5)",
    "%": "nao ha operador de resto, use 'resto<a, b>' (regra R8)",
    ";": "a Fluxo nao usa ';', cada comando fica em sua linha",
    "!": "a negacao e 'nega' e o diferente e '<>?'",
    "&": "o 'e' logico e '/\\'",
    "'": "texto usa aspas duplas: \"...\"",
    "#": "comentarios usam '~~'",
}


def simbolo(c):
    return SIMBOLOS.get(c, "")


def junta(msg, dica):
    """Acrescenta a dica a mensagem, se houver."""
    return f"{msg}; dica: {dica}" if dica else msg
