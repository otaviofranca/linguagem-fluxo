"""Representacao de tipos e simbolos da linguagem Fluxo."""


class Tipo:
    """Tipos: inteiro, real, texto, logico, vazio, erro, vetor, molde."""

    BASICOS = ("inteiro", "real", "texto", "logico")

    def __init__(self, kind, elem=None, tam=None, molde=None):
        self.kind = kind      # nome do tipo
        self.elem = elem      # vetor: tipo do elemento
        self.tam = tam        # vetor: tamanho (None = parametro sem tamanho)
        self.molde = molde    # molde: objeto Molde

    # ---- consultas ----
    @property
    def basico(self):
        return self.kind in Tipo.BASICOS

    @property
    def numerico(self):
        return self.kind in ("inteiro", "real")

    @property
    def erro(self):
        return self.kind == "erro"

    def __eq__(self, outro):
        if not isinstance(outro, Tipo) or self.kind != outro.kind:
            return False
        if self.kind == "vetor":
            return self.elem == outro.elem and self.tam == outro.tam
        if self.kind == "molde":
            return self.molde is outro.molde
        return True

    def __hash__(self):
        return hash(self.kind)

    def __str__(self):
        if self.kind == "vetor":
            return f"{self.elem}{{{'' if self.tam is None else self.tam}}}"
        if self.kind == "molde":
            return self.molde.nome
        return self.kind


INTEIRO = Tipo("inteiro")
REAL = Tipo("real")
TEXTO = Tipo("texto")
LOGICO = Tipo("logico")
VAZIO = Tipo("vazio")
ERRO = Tipo("erro")

BASE = {"inteiro": INTEIRO, "real": REAL, "texto": TEXTO,
        "logico": LOGICO, "lógico": LOGICO}


def atribuivel(destino, origem):
    """origem pode fluir para destino? (inteiro -> real e permitido)"""
    if destino.erro or origem.erro:
        return True
    if destino.kind == "vetor" or origem.kind == "vetor":
        return False          # vetor inteiro nao e copiado com '->'
    if destino == origem:
        return True
    return destino.kind == "real" and origem.kind == "inteiro"


class Molde:
    """Registro (struct) declarado com 'molde'."""

    def __init__(self, nome, linha):
        self.nome = nome
        self.linha = linha
        self.campos = {}      # nome -> Tipo (ordem de insercao = ordem no struct)
        self.ll = None        # nome do tipo no LLVM (preenchido pelo gerador)

    def indice(self, campo):
        return list(self.campos).index(campo)


class Simbolo:
    """Variavel, constante ou parametro."""

    def __init__(self, nome, tipo, categoria, linha, global_=False):
        self.nome = nome
        self.tipo = tipo
        self.categoria = categoria   # 'var' | 'const' | 'param' | 'contador' (so leitura)
        self.linha = linha
        self.global_ = global_
        # preenchidos pelo gerador de codigo
        self.end = None      # endereco (ptr) da variavel
        self.vlen = None     # vetor-parametro: valor i32 com o tamanho


class Tarefa:
    """Funcao declarada com 'tarefa'."""

    def __init__(self, nome, params, retorno, linha, ctx):
        self.nome = nome
        self.params = params      # lista de (nome, Tipo, linha)
        self.retorno = retorno    # Tipo (VAZIO se nao gera valor)
        self.linha = linha
        self.ctx = ctx
        self.simbolos = []        # Simbolos dos parametros (preenchido na analise)
        self.usa = set()          # globais que a tarefa declarou com 'usa'
        self.ll = None            # nome da funcao no LLVM (preenchido pelo gerador)


# funcoes nativas: nome -> descricao (verificacao feita no analisador)
NATIVAS = ("raiz", "abs", "trunca", "arredonda", "tamanho", "maximo", "minimo",
           "quociente", "resto")
