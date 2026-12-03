"""Compilador da linguagem Fluxo.

Uso (le o codigo-fonte da ENTRADA PADRAO):
    python fluxo.py [-o nome] < programa.flx

- Em caso de erro lexico/sintatico/semantico: imprime o erro e a linha na
  saida padrao e termina com codigo 1.
- Sem erros: imprime o codigo intermediario LLVM IR na saida padrao, grava
  nome.ll e gera o executavel nome.exe com o clang (codigo de saida 0).
- Codigo de saida 2: problema do ambiente ou do proprio compilador (clang
  nao encontrado, falha interna), nunca um erro do programa Fluxo.
"""
import argparse
import glob
import os
import re
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

try:
    from antlr4 import InputStream, CommonTokenStream              # noqa: E402
    from antlr4.error.ErrorListener import ErrorListener            # noqa: E402
except ImportError:
    print("ERRO: biblioteca do ANTLR nao instalada neste Python:\n  " + sys.executable +
          "\nInstale com:\n  \"" + sys.executable + "\" -m pip install antlr4-python3-runtime==4.13.2")
    sys.exit(2)
from gerado.FluxoLexer import FluxoLexer                            # noqa: E402
from gerado.FluxoParser import FluxoParser                          # noqa: E402
from semantico import AnalisadorSemantico                           # noqa: E402
from gerador import GeradorLLVM                                     # noqa: E402
import dicas                                                        # noqa: E402
import fases                                                        # noqa: E402

NOMES_TOKENS = {
    "ID": "identificador", "NUM_INT": "numero inteiro", "NUM_REAL": "numero real",
    "CADEIA": "texto entre aspas", "<EOF>": "fim do arquivo",
}


SIMBOLOS = {
    "FLUXO": "=>", "IGUAL": "=?", "DIFER": "<>?", "MENORIG": "<=?", "MAIORIG": ">=?",
    "MENOR": "<?", "MAIOR": ">?", "E": "/\\", "OU": "\\/", "POT": "^", "MULT": "*",
    "DIV": "/", "MAIS": "+", "MENOS": "-", "MENOS_LINHA": "-", "ANG": "<", "FANG": ">",
    "BARRA": "|",
    "ARROBA": "@", "DOISP": ":", "VIRG": ",", "APAR": "(", "FPAR": ")",
    "ACOL": "[", "FCOL": "]", "ACH": "{", "FCH": "}",
}


def nome_token(n):
    n = n.strip()
    if n in NOMES_TOKENS:
        return NOMES_TOKENS[n]
    if n in SIMBOLOS:
        return f"'{SIMBOLOS[n]}'"
    if re.fullmatch(r"[A-Z_]+", n):          # palavra-chave: FACA -> 'faca'
        return "'" + n.replace("_T", "").lower() + "'"
    return n


def traduz_esperado(lista):
    """Traduz o conjunto 'expecting {...}' do ANTLR para portugues.
    Os itens sao literais entre aspas simples (que podem conter ',') ou nomes."""
    itens = re.findall(r"'(?:[^'\\]|\\.)*'|<EOF>|[A-Za-z_]+", lista)
    nomes = list(dict.fromkeys(nome_token(i) for i in itens))   # sem repetidos
    if len(nomes) <= 1:
        return "".join(nomes)
    return ", ".join(nomes[:-1]) + " ou " + nomes[-1]


class ColetorErros(ErrorListener):
    """Recebe erros do lexer e do parser e os reescreve em portugues."""

    def __init__(self, tipo):
        self.tipo = tipo
        self.erros = []

    def syntaxError(self, recognizer, simbolo, linha, coluna, msg, e):
        if self.tipo == "lexico":
            m = re.search(r"at: '(.*)'$", msg, re.S)
            txt = m.group(1) if m else msg
            if txt.startswith('"'):
                texto = "texto sem aspas de fechamento"
            elif txt.startswith("~*"):
                texto = "comentario '~*' sem o fechamento '*~'"
            else:
                c = txt[:1]          # o ANTLR inclui o caractere seguinte: '= '
                mostra = f'"{c}"' if c == "'" else f"'{c}'"
                texto = dicas.junta(f"simbolo invalido {mostra}", dicas.simbolo(c))
            self.erros.append((linha, f"Erro lexico: {texto}"))
            return
        tok = simbolo.text if simbolo is not None else "?"
        tokens = recognizer.getInputStream()
        i = simbolo.tokenIndex if simbolo is not None else 0
        ant = tokens.get(i - 1) if i > 0 else None
        if tok == "<EOF>":
            tok = "fim do arquivo"
            if ant is not None:          # o erro esta no ultimo comando, nao depois dele
                linha = ant.line
        else:
            tok = f"'{tok}'"
        esperado = ""
        if msg.startswith("missing"):
            esperado = traduz_esperado(re.match(r"missing (.*?) at", msg).group(1))
            texto = f"falta {esperado} antes de {tok}"
        elif "expecting" in msg:
            esp = msg.split("expecting", 1)[1]
            if esp.count(",") >= 6:      # lista enorme nao ajuda: so o token
                texto = f"{tok} inesperado"
            else:
                texto = f"{tok} inesperado; era esperado: {traduz_esperado(esp)}"
        elif msg.startswith("extraneous"):
            texto = f"{tok} inesperado (sobrando)"
        else:
            texto = f"comando ou expressao invalida perto de {tok}"
        texto = dicas.junta(texto, self.dica_sintatica(tokens, simbolo, ant, esperado))
        self.erros.append((linha, f"Erro sintatico: {texto}"))

    @staticmethod
    def dica_sintatica(tokens, simbolo, ant, esperado):
        """Sugestao para enganos comuns vindos de outras linguagens."""
        if simbolo is None:
            return ""
        dica = dicas.palavra(simbolo.text) or (dicas.palavra(ant.text) if ant else "")
        if dica:
            return dica
        P = FluxoParser
        tipos = (P.ID, P.INTEIRO_T, P.REAL_T, P.TEXTO_T, P.LOGICO_T)
        i = simbolo.tokenIndex
        prox = tokens.get(i + 1) if i + 1 < len(tokens.tokens) else None
        if ant is not None and ant.type == P.ID and simbolo.text == "(":
            return "chamada de tarefa usa < >: nome<valores>"
        if ant is not None and ant.type in tipos and simbolo.text == "[":
            return "vetor usa chaves: v{i} e real{10}"
        for a, b in ((ant, simbolo), (simbolo, prox)):     # pares de simbolos
            if a is None or b is None:
                continue
            if a.text == b.text == "|":
                return "o 'ou' logico e '\\/'"
            if a.text == "/" and b.text in ("/", "*"):
                return "comentarios usam '~~' ou '~* ... *~'; divisao inteira e quociente<a, b>"
        # '<-' (atribuicao do VisuAlg/R) desde a linha do token anterior ao erro
        inicio = ant.line if ant is not None else simbolo.line
        j = i
        while j > 0 and tokens.get(j - 1).line >= inicio:
            j -= 1
        while j < i:
            t, seg = tokens.get(j), tokens.get(j + 1)
            if t.type == P.ANG and seg.type in (P.MENOS, P.MENOS_LINHA) and seg.start == t.stop + 1:
                return "'<-' nao existe: para guardar use '=>' (5 => x)"
            j += 1
        if esperado == "'>'":
            return "se for comparacao, use '<?', '>?', '<=?' ou '>=?' (terminam com '?')"
        return ""


def acha_clang():
    if os.environ.get("FLUXO_CLANG"):
        return os.environ["FLUXO_CLANG"]
    candidatos = glob.glob(os.path.join(AQUI, "..", "ferramentas", "llvm", "*", "bin", "clang.exe"))
    if candidatos:
        return os.path.abspath(candidatos[0])
    return shutil.which("clang")


def compila(fonte, mostrar=()):
    """Devolve (erros, ir). erros = lista de (linha, mensagem).
    mostrar: fases a imprimir ('tokens', 'arvore', 'simbolos'); com alguma
    delas o codigo nao e gerado (ir = None)."""
    lexer = FluxoLexer(InputStream(fonte))
    err_lex = ColetorErros("lexico")
    lexer.removeErrorListeners()
    lexer.addErrorListener(err_lex)
    tokens = CommonTokenStream(lexer)
    parser = FluxoParser(tokens)
    err_sin = ColetorErros("sintatico")
    parser.removeErrorListeners()
    parser.addErrorListener(err_sin)
    arvore = parser.programa()
    if "tokens" in mostrar:
        fases.mostra_tokens(tokens.tokens)
    # se ha erro lexico, mostra so os lexicos (um por linha: '==' daria dois);
    # senao, so o 1o erro sintatico (os seguintes costumam ser cascata)
    lexicos = list({linha: (linha, m) for linha, m in reversed(err_lex.erros)}.values())
    erros = lexicos or err_sin.erros[:1]
    if erros:
        return sorted(erros, key=lambda e: e[0]), None
    sem = AnalisadorSemantico()
    sem.visit(arvore)
    if "arvore" in mostrar:
        fases.mostra_arvore(arvore)
    if "simbolos" in mostrar:
        fases.mostra_simbolos(sem)
    if sem.erros:
        unicos = sorted(set(sem.erros), key=lambda e: (e[0], sem.erros.index(e)))
        return [(l, "Erro semantico: " + m) for l, m in unicos], None
    if mostrar:
        return [], None
    return [], GeradorLLVM(sem, windows=sys.platform == "win32").visit(arvore)


def main():
    ap = argparse.ArgumentParser(description="Compilador da linguagem Fluxo (le da entrada padrao)")
    ap.add_argument("-o", "--saida", default="programa", help="nome do executavel (padrao: programa)")
    ap.add_argument("--so-ir", action="store_true", help="apenas imprime o LLVM IR, sem gerar .exe")
    ap.add_argument("--tokens", action="store_true", help="mostra os tokens (analise lexica)")
    ap.add_argument("--arvore", action="store_true", help="mostra a arvore sintatica com os tipos")
    ap.add_argument("--simbolos", action="store_true", help="mostra a tabela de simbolos (analise semantica)")
    ap.add_argument("--fases", action="store_true", help="mostra as tres analises, em ordem")
    args = ap.parse_args()
    mostrar = {nome for nome in ("tokens", "arvore", "simbolos")
               if getattr(args, nome) or args.fases}

    sys.stdout.reconfigure(encoding="utf-8")
    fonte = sys.stdin.buffer.read().decode("utf-8-sig", errors="replace")

    sys.setrecursionlimit(50000)       # expressoes longas geram arvores profundas
    try:
        erros, ir = compila(fonte, mostrar)
    except RecursionError:
        print("Erro: programa aninhado demais para o compilador (divida a expressao).")
        sys.exit(2)
    except Exception as ex:            # falha do proprio compilador, nao do programa
        print(f"Erro interno do compilador: {type(ex).__name__}: {ex}")
        sys.exit(2)
    if erros:
        for linha, msg in erros:
            print(f"[linha {linha}] {msg}")
        print(f"Compilacao falhou: {len(erros)} erro(s).")
        sys.exit(1)
    if mostrar:                        # so visualizacao das fases: nao gera codigo
        return

    print(ir)
    if args.so_ir:
        return
    base = args.saida[:-4] if args.saida.lower().endswith(".exe") else args.saida
    os.makedirs(os.path.dirname(base) or ".", exist_ok=True)
    with open(base + ".ll", "w", encoding="utf-8") as f:
        f.write(ir)
    clang = acha_clang()
    if clang is None:
        print("ERRO: clang nao encontrado (veja o README).", file=sys.stderr)
        sys.exit(2)
    exe = base + (".exe" if sys.platform == "win32" else "")
    cmd = [clang, base + ".ll", "-o", exe, "-lm", "-Wno-override-module"]
    if sys.platform == "win32":
        cmd.append("-Wl,--stack,67108864")   # pilha de 64 MB (o padrao do Windows e 1 MB)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("ERRO interno ao gerar executavel:\n" + r.stderr, file=sys.stderr)
        sys.exit(2)
    print(f"Executavel gerado: {exe}", file=sys.stderr)


if __name__ == "__main__":
    main()
