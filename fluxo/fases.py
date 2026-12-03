"""Mostra o resultado das tres analises do compilador (front-end):

    1. analise lexica    -> a sequencia de tokens        (python fluxo.py --tokens)
    2. analise sintatica -> a arvore sintatica           (python fluxo.py --arvore)
    3. analise semantica -> a tabela de simbolos e tipos (python fluxo.py --simbolos)

    python fluxo.py --fases < programa.flx   mostra as tres, em ordem.

A arvore e impressa depois da analise semantica, por isso cada expressao
aparece com o tipo que o analisador deduziu (": inteiro", ": real"...).
Cadeias de nos com um unico filho sao mostradas numa linha so, ligadas por
'>' (ex.: ePrim > pInt), para a arvore caber na tela.
"""
from antlr4 import Token
from antlr4.tree.Tree import TerminalNode

from gerado.FluxoLexer import FluxoLexer

CATEGORIAS = {"var": "variavel", "const": "constante", "param": "parametro",
              "contador": "contador"}


def titulo(texto):
    print("=" * 70)
    print(texto)
    print("=" * 70)


# ------------------------------------------------------------ 1. lexica
def mostra_tokens(tokens):
    titulo("1. ANALISE LEXICA: sequencia de tokens")
    print(f"{'linha':>5}  {'token':<12} lexema")
    for t in tokens:
        if t.type == Token.EOF:
            continue
        print(f"{t.line:>5}  {FluxoLexer.symbolicNames[t.type]:<12} {t.text}")
    print()


# --------------------------------------------------------- 2. sintatica
def nome_regra(ctx):
    n = type(ctx).__name__
    n = n[:-len("Context")] if n.endswith("Context") else n
    return n[0].lower() + n[1:]


def rotulo(no):
    """Texto do no e o no cujos filhos serao mostrados (cadeias de um filho
    viram uma linha so)."""
    if isinstance(no, TerminalNode):
        return f"'{no.getText()}'", None
    nomes, tipo = [], None
    while True:
        nomes.append(nome_regra(no))
        t = getattr(no, "fx_tipo", None)
        if tipo is None and t is not None and not t.erro:
            tipo = t
        filhos = list(no.getChildren())
        if len(filhos) == 1 and not isinstance(filhos[0], TerminalNode):
            no = filhos[0]
            continue
        break
    texto = " > ".join(nomes)
    if tipo is not None:
        texto += f"   : {tipo}"
    return texto, no


def filhos_visiveis(no):
    return [f for f in no.getChildren()
            if not (isinstance(f, TerminalNode) and f.symbol.type == Token.EOF)]


def imprime_no(no, prefixo, ultimo, raiz=False):
    texto, expandir = rotulo(no)
    if raiz:
        print(texto)
        filho_prefixo = ""
    else:
        print(prefixo + ("`-- " if ultimo else "|-- ") + texto)
        filho_prefixo = prefixo + ("    " if ultimo else "|   ")
    if expandir is not None:
        filhos = filhos_visiveis(expandir)
        for i, f in enumerate(filhos):
            imprime_no(f, filho_prefixo, i == len(filhos) - 1)


def mostra_arvore(arvore):
    titulo("2. ANALISE SINTATICA: arvore sintatica (anotada com os tipos)")
    imprime_no(arvore, "", True, raiz=True)
    print()


# --------------------------------------------------------- 3. semantica
def assinatura(t):
    params = ", ".join(f"{n} : {tp}" for n, tp, _ in t.params)
    texto = f"{t.nome}<{params}>"
    if t.usa:
        texto += " usa " + ", ".join(sorted(t.usa))
    texto += f" gera {t.retorno}" if t.retorno.kind != "vazio" else "   (procedimento)"
    return texto


def mostra_simbolos(sem):
    titulo("3. ANALISE SEMANTICA: tabela de simbolos")
    print("Moldes (registros):")
    if not sem.moldes:
        print("  (nenhum)")
    for m in sem.moldes.values():
        campos = ", ".join(f"{c} : {t}" for c, t in m.campos.items())
        print(f"  {m.nome} [ {campos} ]   (linha {m.linha})")
    print("Tarefas (funcoes):")
    if not sem.tarefas:
        print("  (nenhuma)")
    for t in sem.tarefas.values():
        print(f"  {assinatura(t)}   (linha {t.linha})")
    print("Variaveis, constantes, parametros e contadores:")
    print(f"  {'escopo':<30} {'nome':<14} {'categoria':<11} {'tipo':<14} linha")
    for escopo, s in sem.registro:
        print(f"  {escopo:<30} {s.nome:<14} {CATEGORIAS.get(s.categoria, s.categoria):<11} "
              f"{str(s.tipo):<14} {s.linha}")
    if sem.erros:
        print(f"\n{len(set(sem.erros))} erro(s) semantico(s): veja abaixo.")
    else:
        print("\nNenhum erro semantico: tipos, escopos e chamadas conferem.")
    print()
