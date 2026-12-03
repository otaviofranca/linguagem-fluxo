"""Analisador semantico da linguagem Fluxo (versao 2).

Percorre a arvore sintatica (visitor do ANTLR), mantem a tabela de simbolos
(pilha de escopos), verifica as regras semanticas e ANOTA a arvore:
    ctx.fx_tipo   -> Tipo de uma expressao / alvo
    ctx.fx_sim    -> Simbolo referenciado (acesso, alvo, contador de ciclo)
    ctx.fx_sims   -> Simbolos declarados (crie / fixo)
    ctx.fx_tarefa -> Tarefa chamada / declarada
    ctx.fx_nativa -> nome da funcao nativa chamada
    ctx.fx_modo   -> como um fluxo '=>' termina (tela, resposta, texto, ...)
O gerador de codigo usa essas anotacoes.
"""
import dicas
from gerado.FluxoParser import FluxoParser as P
from gerado.FluxoVisitor import FluxoVisitor
from tipos import (Tipo, Molde, Simbolo, Tarefa, NATIVAS, BASE, atribuivel,
                   INTEIRO, REAL, TEXTO, LOGICO, VAZIO, ERRO)

LEITURA = ("inteiro", "real", "texto")


class AnalisadorSemantico(FluxoVisitor):

    def __init__(self):
        self.erros = []           # (linha, mensagem)
        self.moldes = {}          # nome -> Molde
        self.tarefas = {}         # nome -> Tarefa
        self.escopos = [{}]       # pilha; escopos[0] = global
        self.tarefa_atual = None  # Tarefa sendo analisada (None = principal)
        self.ciclos = 0           # profundidade de ciclos (para 'rompe')
        self.tem_resposta = False
        self.registro = []        # (escopo, Simbolo) de tudo que foi declarado (--simbolos)

    # ================================================================ util
    def erro(self, ctx_ou_linha, msg):
        linha = ctx_ou_linha if isinstance(ctx_ou_linha, int) else ctx_ou_linha.start.line
        self.erros.append((linha, msg))

    def abre(self):
        self.escopos.append({})

    def fecha(self):
        self.escopos.pop()

    def nome_escopo(self):
        """Descricao do escopo atual, para a tabela de simbolos."""
        if len(self.escopos) == 1:
            return "global"
        if self.tarefa_atual is not None:
            dentro = "" if len(self.escopos) == 2 else " (bloco)"
            return f"tarefa {self.tarefa_atual.nome}{dentro}"
        return "bloco do principal"

    def declara(self, sim, ctx):
        self.registro.append((self.nome_escopo(), sim))
        escopo = self.escopos[-1]
        if sim.nome in escopo:
            self.erro(ctx, f"'{sim.nome}' ja foi declarado neste escopo "
                           f"(linha {escopo[sim.nome].linha})")
        elif sim.nome in self.tarefas or sim.nome in NATIVAS:
            self.erro(ctx, f"'{sim.nome}' ja e o nome de uma tarefa")
        escopo[sim.nome] = sim

    def procura(self, nome):
        """Busca sem verificar regras (local -> global)."""
        for escopo in reversed(self.escopos):
            if nome in escopo:
                return escopo[nome]
        return None

    def busca(self, nome, ctx):
        """Busca aplicando a REGRA DO 'usa': dentro de uma tarefa, uma variavel
        global so e visivel se a tarefa declarou 'usa nome' (constantes 'fixo'
        sao sempre visiveis)."""
        for escopo in reversed(self.escopos[1:]):
            if nome in escopo:
                return escopo[nome]
        sim = self.escopos[0].get(nome)
        t = self.tarefa_atual
        if sim is not None and t is not None and sim.categoria != "const" and nome not in t.usa:
            self.erro(ctx, f"a tarefa '{t.nome}' so pode usar a variavel global '{nome}' "
                           f"se declarar 'usa {nome}'")
        return sim

    def resolve_tipo(self, tctx, aceita_sem_tamanho=False):
        nome = tctx.tipoBase().getText()
        if nome in BASE:
            base = BASE[nome]
        elif nome in self.moldes:
            base = Tipo("molde", molde=self.moldes[nome])
        else:
            self.erro(tctx, dicas.junta(f"tipo '{nome}' nao existe (nenhum molde com esse nome)",
                                        dicas.tipo(nome)))
            return ERRO
        if tctx.ACH() is None:
            return base
        if tctx.NUM_INT() is None:
            if not aceita_sem_tamanho:
                self.erro(tctx, "vetor precisa de tamanho, ex.: inteiro{10}")
                return ERRO
            return Tipo("vetor", elem=base, tam=None)
        tam = int(tctx.NUM_INT().getText())
        if tam <= 0:
            self.erro(tctx, "tamanho do vetor deve ser maior que zero")
        elif tam > 2**31 - 1:            # indices e tamanhos sao 'inteiro' (32 bits)
            self.erro(tctx, f"tamanho do vetor {tam} muito grande (max 2147483647)")
        return Tipo("vetor", elem=base, tam=tam)

    # ============================================================ programa
    def visitPrograma(self, ctx):
        itens = ctx.item()
        # 1a passada: moldes (nomes, depois campos -> permite referencia adiante)
        decls = [i.declMolde() for i in itens if i.declMolde()]
        for m in decls:
            nome = m.ID().getText()
            if nome in self.moldes or nome in BASE:
                self.erro(m, f"molde '{nome}' ja declarado")
            self.moldes[nome] = Molde(nome, m.start.line)
        for m in decls:
            molde = self.moldes[m.ID().getText()]
            for c in m.campo():
                nomec = c.ID().getText()
                if nomec in molde.campos:
                    self.erro(c, f"campo '{nomec}' repetido no molde '{molde.nome}'")
                molde.campos[nomec] = self.resolve_tipo(c.tipo())
        self.verifica_ciclo_moldes()

        # 2a passada: assinaturas das tarefas (permite chamar antes de declarar)
        for i in itens:
            t = i.declTarefa()
            if not t:
                continue
            nome = t.ID(0).getText()
            if nome in self.tarefas or nome in NATIVAS:
                self.erro(t, f"tarefa '{nome}' ja declarada (ou e funcao nativa)")
            params = [(p.ID().getText(), self.resolve_tipo(p.tipo(), True), p.start.line)
                      for p in t.param()]
            ret = VAZIO
            if t.tipo():
                ret = self.resolve_tipo(t.tipo())
                if not ret.basico and not ret.erro:
                    self.erro(t, "uma tarefa so pode gerar tipo basico "
                                 "(inteiro, real, texto, logico)")
                    ret = ERRO
            tarefa = Tarefa(nome, params, ret, t.start.line, t)
            t.fx_tarefa = tarefa
            self.tarefas[nome] = tarefa

        # 3a passada: tudo em ordem textual
        for i in itens:
            if i.declMolde() is None:
                self.visit(i)
        return self.erros

    def verifica_ciclo_moldes(self):
        def visita(m, caminho):
            for t in m.campos.values():
                while t.kind == "vetor":
                    t = t.elem
                if t.kind == "molde":
                    if t.molde in caminho:
                        self.erro(m.linha, f"molde '{m.nome}' contem a si mesmo")
                        return
                    visita(t.molde, caminho | {t.molde})
        for m in self.moldes.values():
            visita(m, {m})

    # ======================================================== declaracoes
    def visitDeclCrie(self, ctx):
        tipo = self.resolve_tipo(ctx.tipo())
        ini = ctx.inicial()
        if ini is not None:
            if isinstance(ini, P.IniVetorContext):
                if tipo.kind != "vetor":
                    self.erro(ini, f"lista {{...}} so pode iniciar vetor, nao '{tipo}'")
                else:
                    valores = ini.expr()
                    if len(valores) > tipo.tam:
                        self.erro(ini, f"{len(valores)} valores para vetor de tamanho {tipo.tam}")
                    for e in valores:
                        te = self.visit(e)
                        if not atribuivel(tipo.elem, te):
                            self.erro(e, f"valor '{te}' nao combina com vetor de '{tipo.elem}'")
            else:
                te = self.visit(ini.expr())
                if not atribuivel(tipo, te):
                    self.erro(ini, f"nao e possivel iniciar '{tipo}' com valor '{te}'")
        global_ = len(self.escopos) == 1
        ctx.fx_sims = []
        for idn in ctx.ID():
            sim = Simbolo(idn.getText(), tipo, "var", idn.symbol.line, global_)
            self.declara(sim, ctx)
            ctx.fx_sims.append(sim)

    def visitDeclFixo(self, ctx):
        tipo = self.resolve_tipo(ctx.tipo())
        if not tipo.basico and not tipo.erro:
            self.erro(ctx, "constante 'fixo' deve ser de tipo basico")
        te = self.visit(ctx.expr())
        if not atribuivel(tipo, te):
            self.erro(ctx, f"nao e possivel iniciar constante '{tipo}' com valor '{te}'")
        sim = Simbolo(ctx.ID().getText(), tipo, "const", ctx.start.line,
                      len(self.escopos) == 1)
        self.declara(sim, ctx)
        ctx.fx_sims = [sim]

    def visitDeclTarefa(self, ctx):
        tarefa = ctx.fx_tarefa
        # REGRA DO 'usa': globais acessiveis precisam ser declarados
        for idn in ctx.ID()[1:]:
            nome = idn.getText()
            sim = self.escopos[0].get(nome)
            if sim is None:
                self.erro(ctx, f"'usa {nome}': nao existe variavel global '{nome}' "
                               "declarada antes da tarefa")
            tarefa.usa.add(nome)
        self.tarefa_atual = tarefa
        self.tem_resposta = False
        self.abre()
        tarefa.simbolos = []
        for nome, tipo, linha in tarefa.params:
            sim = Simbolo(nome, tipo, "param", linha)
            self.declara(sim, linha)
            tarefa.simbolos.append(sim)
        self.visit(ctx.bloco())
        self.fecha()
        if tarefa.retorno.kind not in ("vazio", "erro") and not self.tem_resposta:
            self.erro(ctx.stop.line, f"tarefa '{tarefa.nome}' gera '{tarefa.retorno}' "
                                     "mas nenhum valor flui para 'resposta'")
        self.tarefa_atual = None

    # ================================================== comando de fluxo
    def nome_estagio(self, etapa):
        """Se a etapa e so o nome de uma tarefa/nativa, devolve esse nome."""
        dests = etapa.destino()
        if len(dests) != 1 or not isinstance(dests[0], P.DestAlvoContext):
            return None
        alvo = dests[0].alvo()
        nome = alvo.ID().getText()
        if alvo.sufixo() or self.procura(nome) is not None:
            return None
        if nome in self.tarefas or nome in NATIVAS:
            return nome
        return None

    def visitCmdFluxo(self, ctx):
        fonte, etapas = ctx.fonte(), ctx.etapa()

        # ---- teclado => a, b, c : le cada destino em sequencia
        if isinstance(fonte, P.FonteTecladoContext):
            ctx.fx_modo = "teclado"
            if len(etapas) > 1:
                self.erro(ctx, "o teclado so pode fluir direto para variaveis")
                return
            for d in etapas[0].destino():
                if not isinstance(d, P.DestAlvoContext):
                    self.erro(d, f"teclado nao pode fluir para '{d.getText()}'")
                    continue
                t = self.visit_alvo(d.alvo(), alterar=True)
                if not t.erro and t.kind not in LEITURA:
                    self.erro(d, f"teclado so le inteiro, real ou texto ('{d.getText()}' e '{t}')")
            return

        exprs = fonte.expr()
        tipos = [self.visit(e) for e in exprs]
        ctxs = list(exprs)

        # ---- estagios intermediarios: os valores entram como argumentos
        for et in etapas[:-1]:
            nome = self.nome_estagio(et)
            if nome is None:
                self.erro(et, f"no meio de um fluxo so pode haver tarefa; '{et.getText()}' "
                              "nao e tarefa")
                return
            t = self.checa_args(et, nome, tipos, ctxs)
            if t.kind == "vazio":
                self.erro(et, f"tarefa '{nome}' nao gera valor, entao nada flui depois dela")
                t = ERRO
            tipos, ctxs = [t], [None]

        ultima = etapas[-1]
        nome = self.nome_estagio(ultima)
        if nome is not None:                       # ... => tarefa (procedimento)
            ctx.fx_modo = "chamada"
            self.checa_args(ultima, nome, tipos, ctxs)
            return

        dests = ultima.destino()
        n = len(tipos)
        especiais = [d for d in dests if not isinstance(d, P.DestAlvoContext)]
        if especiais:
            if len(dests) > 1:
                self.erro(ctx, f"'{especiais[0].getText()}' deve ser o unico destino do fluxo")
                return
            if isinstance(dests[0], P.DestTelaContext):
                ctx.fx_modo = "tela"
                for e, t in zip(ctxs, tipos):
                    if not t.basico and not t.erro:
                        self.erro(e or ctx, f"tela so mostra tipos basicos; '{t}' deve ser "
                                            "mostrado campo a campo / elemento a elemento")
                return
            ctx.fx_modo = "resposta"                  # ... => resposta
            self.tem_resposta = True
            tarefa = self.tarefa_atual
            if tarefa is None:
                self.erro(ctx, "'resposta' so existe dentro de tarefa (use 'encerra')")
            elif tarefa.retorno.kind == "vazio":
                self.erro(ctx, f"tarefa '{tarefa.nome}' nao gera valor; use 'encerra'")
            elif n != 1:
                self.erro(ctx, "so um valor pode fluir para 'resposta'")
            elif not atribuivel(tarefa.retorno, tipos[0]):
                self.erro(ctx, f"tarefa '{tarefa.nome}' gera '{tarefa.retorno}' mas recebe "
                               f"'{tipos[0]}' em resposta")
            return

        tdest = [self.visit_alvo(d.alvo(), alterar=True) for d in dests]
        m = len(tdest)
        if m == 1 and tdest[0].kind == "texto" and (n > 1 or tipos[0].kind != "texto"):
            ctx.fx_modo = "texto"                     # REGRA: fontes viram um texto
            for e, t in zip(ctxs, tipos):
                if not t.basico and not t.erro:
                    self.erro(e or ctx, f"'{t}' nao pode ser convertido em texto")
            return
        if n == 1:
            ctx.fx_modo = "espalha"                   # 1 valor -> varios destinos
            pares = [(tipos[0], td, d) for td, d in zip(tdest, dests)]
        elif n == m:
            ctx.fx_modo = "pares"                     # n valores -> n destinos
            pares = list(zip(tipos, tdest, dests))
        else:
            self.erro(ctx, f"{n} valores nao combinam com {m} destino(s); use 1 valor "
                           f"ou {m} valores")
            return
        for ts, td, d in pares:
            if ts.kind == "vetor" or td.kind == "vetor":
                if not (ts.erro or td.erro):
                    self.erro(d, "vetor nao flui inteiro para outro vetor; use um ciclo")
            elif not atribuivel(td, ts):
                dica = (" (use trunca<...>, arredonda<...> ou quociente<a, b>)"
                        if ts.kind == "real" and td.kind == "inteiro" else "")
                self.erro(d, f"tipo incompativel: valor '{ts}' nao pode fluir para "
                             f"'{d.getText()}' do tipo '{td}'{dica}")

    # =========================================================== comandos
    def visitCmdChamada(self, ctx):
        args = ctx.argumentos().expr() if ctx.argumentos() else []
        self.checa_args(ctx, ctx.ID().getText(), [self.visit(a) for a in args], list(args))

    def checa_cond(self, e, onde):
        t = self.visit(e)
        if not t.erro and t.kind != "logico":
            self.erro(e, f"condicao do '{onde}' deve ser logico, mas e '{t}'")

    def bloco_novo(self, bloco):
        self.abre()
        self.visit(bloco)
        self.fecha()

    def visitCmdQuando(self, ctx):
        guardas = ctx.guarda()
        for i, g in enumerate(guardas):
            if g.OUTRO() is not None:
                if i != len(guardas) - 1:
                    self.erro(g, "'| outro' deve ser a ultima guarda do 'quando'")
            else:
                self.checa_cond(g.expr(), "quando")
            self.bloco_novo(g.bloco())

    def corpo_ciclo(self, ctx, contador=None):
        self.abre()
        if contador is not None:
            self.registro.append((self.nome_escopo(), contador))
            self.escopos[-1][contador.nome] = contador
            ctx.fx_sim = contador
        self.ciclos += 1
        self.visit(ctx.bloco())
        self.ciclos -= 1
        self.fecha()

    @staticmethod
    def literal_inteiro(e):
        """Valor de um literal inteiro (ex.: 0, -5), ou None se nao for literal."""
        if e is None:
            return None
        sinal = 1
        if isinstance(e, P.ENegContext):
            sinal, e = -1, e.expr()
        if isinstance(e, P.EPrimContext) and isinstance(e.primario(), P.PIntContext):
            return sinal * int(e.primario().getText())
        return None

    def visitCmdIntervalo(self, ctx):
        for e in ctx.expr():
            t = self.visit(e)
            if not t.erro and t.kind != "inteiro":
                self.erro(e, f"limites e salto do ciclo devem ser inteiro, mas e '{t}'")
        if len(ctx.expr()) == 3 and self.literal_inteiro(ctx.expr(2)) == 0:
            self.erro(ctx.expr(2), "o salto do ciclo nao pode ser zero")
        self.corpo_ciclo(ctx, Simbolo(ctx.ID().getText(), INTEIRO, "contador", ctx.start.line))

    def visitCmdCada(self, ctx):
        t = self.visit(ctx.expr())
        elem = ERRO
        if t.kind == "vetor":
            if isinstance(ctx.expr().getChild(0), P.PAcessoContext):
                elem = t.elem
            else:
                self.erro(ctx, "o ciclo de elementos precisa de uma variavel vetor")
        elif not t.erro:
            self.erro(ctx, f"so vetores fluem elemento a elemento; '{ctx.expr().getText()}' "
                           f"e '{t}'")
        self.corpo_ciclo(ctx, Simbolo(ctx.ID().getText(), elem, "contador", ctx.start.line))

    def visitCmdVezes(self, ctx):
        t = self.visit(ctx.expr())
        if not t.erro and t.kind != "inteiro":
            self.erro(ctx, f"a quantidade de vezes deve ser inteiro, mas e '{t}'")
        self.corpo_ciclo(ctx)

    def visitCmdDurante(self, ctx):
        self.checa_cond(ctx.expr(), "ciclo durante")
        self.corpo_ciclo(ctx)

    def visitCmdRompe(self, ctx):
        if self.ciclos == 0:
            self.erro(ctx, "'rompe' so pode ser usado dentro de ciclo")

    def visitCmdEncerra(self, ctx):
        t = self.tarefa_atual
        if t is not None and t.retorno.kind not in ("vazio", "erro"):
            self.erro(ctx, f"tarefa '{t.nome}' gera '{t.retorno}': termine com "
                           "'valor => resposta'")

    # =================================================== acesso / alvo
    def resolve_acesso(self, ctx, idn, sufixos):
        nome = idn.getText()
        sim = self.busca(nome, ctx)
        if sim is None:
            if nome in self.tarefas or nome in NATIVAS:
                self.erro(ctx, f"tarefa '{nome}' deve ser chamada com < >: {nome}<...>")
            else:
                self.erro(ctx, dicas.junta(f"'{nome}' nao foi declarado", dicas.palavra(nome)))
            ctx.fx_tipo = ERRO
            return None, ERRO
        ctx.fx_sim = sim
        t = sim.tipo
        for s in sufixos:
            if t.erro:
                break
            if isinstance(s, P.SufIndiceContext):
                ti = self.visit(s.expr())
                if t.kind != "vetor":
                    self.erro(s, f"'{nome}' nao e vetor; nao pode usar {{indice}}")
                    t = ERRO
                    break
                if not ti.erro and ti.kind != "inteiro":
                    self.erro(s, f"indice de vetor deve ser inteiro, mas e '{ti}'")
                t = t.elem
            else:
                campo = s.ID().getText()
                if t.kind != "molde":
                    self.erro(s, f"'{t}' nao e molde; nao possui campo '@{campo}'")
                    t = ERRO
                    break
                if campo not in t.molde.campos:
                    self.erro(s, f"molde '{t.molde.nome}' nao possui campo '{campo}'")
                    t = ERRO
                    break
                t = t.molde.campos[campo]
        ctx.fx_tipo = t
        return sim, t

    def visit_alvo(self, ctx, alterar=False):
        sim, t = self.resolve_acesso(ctx, ctx.ID(), ctx.sufixo())
        if alterar and sim is not None:
            if sim.categoria == "const":
                self.erro(ctx, f"'{sim.nome}' e constante (fixo) e nao pode receber fluxo")
            elif sim.categoria == "contador":
                self.erro(ctx, f"'{sim.nome}' e o contador do ciclo e so pode ser lido")
        return t

    # ========================================================= chamadas
    def checa_args(self, ctx, nome, tipos, ctxs):
        """Verifica chamada de tarefa/nativa com argumentos de tipos 'tipos'.
        ctxs[i] e a expressao do argumento (ou None se veio de outro estagio)."""
        if nome in NATIVAS:
            ctx.fx_nativa = nome
            return self.checa_nativa(ctx, nome, tipos, ctxs)
        tarefa = self.tarefas.get(nome)
        if tarefa is None:
            self.erro(ctx, dicas.junta(f"tarefa '{nome}' nao foi declarada", dicas.palavra(nome)))
            return ERRO
        ctx.fx_tarefa = tarefa
        if len(tipos) != len(tarefa.params):
            self.erro(ctx, f"tarefa '{nome}' espera {len(tarefa.params)} valor(es), "
                           f"recebeu {len(tipos)}")
            return tarefa.retorno
        for (pnome, ptipo, _), a, ta in zip(tarefa.params, ctxs, tipos):
            if ptipo.erro or ta.erro:
                continue
            eh_var = a is not None and isinstance(a.getChild(0), P.PAcessoContext)
            if ptipo.kind == "vetor":
                ok = (ta.kind == "vetor" and ta.elem == ptipo.elem and eh_var
                      and (ptipo.tam is None or ptipo.tam == ta.tam))
            elif ptipo.kind == "molde":
                ok = ta == ptipo and eh_var
            else:
                ok = atribuivel(ptipo, ta)
            if not ok:
                self.erro(a or ctx, f"parametro '{pnome}' da tarefa '{nome}' espera '{ptipo}', "
                                    f"recebeu '{ta}'")
        return tarefa.retorno

    def checa_nativa(self, ctx, nome, tipos, ctxs):
        n = 2 if nome in ("maximo", "minimo", "quociente", "resto") else 1
        if len(tipos) != n:
            self.erro(ctx, f"funcao nativa '{nome}' espera {n} valor(es)")
            return ERRO
        if any(t.erro for t in tipos):
            return ERRO
        if nome == "tamanho":
            if tipos[0].kind != "vetor" or ctxs[0] is None:
                self.erro(ctx, "tamanho<...> espera um vetor")
                return ERRO
            return INTEIRO
        if nome in ("quociente", "resto"):
            if not all(t.kind == "inteiro" for t in tipos):
                self.erro(ctx, f"{nome}<a, b> exige dois inteiros")
                return ERRO
            if self.literal_inteiro(ctxs[1]) == 0:
                self.erro(ctx, f"divisao por zero: o divisor de {nome}<a, b> e 0")
            return INTEIRO
        if not all(t.numerico for t in tipos):
            self.erro(ctx, f"funcao nativa '{nome}' espera numero(s)")
            return ERRO
        if nome == "raiz":
            return REAL
        if nome in ("trunca", "arredonda"):
            return INTEIRO
        if nome == "abs":
            return tipos[0]
        return INTEIRO if all(t.kind == "inteiro" for t in tipos) else REAL

    # ======================================================= expressoes
    def visitEPrim(self, ctx):
        ctx.fx_tipo = self.visit(ctx.primario())
        return ctx.fx_tipo

    def _num(self, ctx, op, *tipos):
        if any(t.erro for t in tipos):
            return ERRO
        if not all(t.numerico for t in tipos):
            self.erro(ctx, f"operador '{op}' exige numeros, recebeu "
                           + " e ".join(f"'{t}'" for t in tipos))
            return ERRO
        return INTEIRO if all(t.kind == "inteiro" for t in tipos) else REAL

    def visitEPot(self, ctx):
        ctx.fx_tipo = self._num(ctx, "^", self.visit(ctx.expr(0)), self.visit(ctx.expr(1)))
        return ctx.fx_tipo

    def visitENeg(self, ctx):
        ctx.fx_tipo = self._num(ctx, "-", self.visit(ctx.expr()))
        return ctx.fx_tipo

    def visitEMul(self, ctx):
        a, b, op = self.visit(ctx.expr(0)), self.visit(ctx.expr(1)), ctx.op.text
        t = self._num(ctx, op, a, b)
        if op == "/" and not t.erro:
            t = REAL                  # REGRA: '/' e sempre divisao real
        ctx.fx_tipo = t
        return t

    def visitESoma(self, ctx):
        a, b = self.visit(ctx.expr(0)), self.visit(ctx.expr(1))
        if a.kind == "texto" or b.kind == "texto":
            self.erro(ctx, "texto nao se soma; para juntar textos faca-os fluir para uma "
                           "variavel texto: \"a\", x => msg")
            ctx.fx_tipo = ERRO
            return ERRO
        ctx.fx_tipo = self._num(ctx, ctx.op.text, a, b)
        return ctx.fx_tipo

    def visitERel(self, ctx):
        a, b, op = self.visit(ctx.expr(0)), self.visit(ctx.expr(1)), ctx.op.text
        ctx.fx_tipo = LOGICO
        if a.erro or b.erro:
            return LOGICO
        ok = (a.numerico and b.numerico) or (a.kind == b.kind == "texto")
        if op in ("=?", "<>?") and a.kind == b.kind == "logico":
            ok = True
        if not ok:
            self.erro(ctx, f"nao e possivel comparar '{a}' {op} '{b}'")
        return LOGICO

    def _logico(self, ctx, op, *tipos):
        for t in tipos:
            if not t.erro and t.kind != "logico":
                self.erro(ctx, f"operador '{op}' exige logico, recebeu '{t}'")
        ctx.fx_tipo = LOGICO
        return LOGICO

    def visitENega(self, ctx):
        return self._logico(ctx, "nega", self.visit(ctx.expr()))

    def visitEE(self, ctx):
        return self._logico(ctx, "/\\", self.visit(ctx.expr(0)), self.visit(ctx.expr(1)))

    def visitEOu(self, ctx):
        return self._logico(ctx, "\\/", self.visit(ctx.expr(0)), self.visit(ctx.expr(1)))

    # ---------------------------------------------------------- primarios
    def visitPInt(self, ctx):
        if int(ctx.getText()) > 2**31 - 1:
            self.erro(ctx, f"inteiro {ctx.getText()} muito grande (max 2147483647)")
        ctx.fx_tipo = INTEIRO
        return INTEIRO

    def visitPReal(self, ctx):
        ctx.fx_tipo = REAL
        return REAL

    def visitPTexto(self, ctx):
        ctx.fx_tipo = TEXTO
        return TEXTO

    def visitPLogico(self, ctx):
        ctx.fx_tipo = LOGICO
        return LOGICO

    def visitPParen(self, ctx):
        ctx.fx_tipo = self.visit(ctx.expr())
        return ctx.fx_tipo

    def visitPAcesso(self, ctx):
        _, t = self.resolve_acesso(ctx, ctx.ID(), ctx.sufixo())
        return t

    def visitPChamada(self, ctx):
        nome = ctx.ID().getText()
        args = ctx.argumentos().expr() if ctx.argumentos() else []
        t = self.checa_args(ctx, nome, [self.visit(a) for a in args], list(args))
        if t.kind == "vazio":
            self.erro(ctx, f"tarefa '{nome}' nao gera valor e nao pode ser usada em expressao")
            t = ERRO
        ctx.fx_tipo = t
        return t
