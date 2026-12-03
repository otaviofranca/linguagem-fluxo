"""Gerador de codigo intermediario LLVM IR para a linguagem Fluxo (versao 2).

Traducao dirigida pela sintaxe: cada no da arvore (ja anotada pelo
analisador semantico) emite instrucoes LLVM em formato texto (.ll).

Mapeamento de tipos:
    inteiro -> i32      real -> double      logico -> i1      texto -> ptr
    molde M -> %"M.M" (struct)              vetor T{N} -> [N x T]
    parametro vetor T{} -> (ptr, i32 tamanho)   parametro molde -> ptr

Erros de execucao (divisao inteira por zero, salto zero, leitura que falha) chamam @fluxo.erro,
que mostra a linha do codigo-fonte e termina o programa com codigo 1.
"""
import struct
import unicodedata
import re

from gerado.FluxoParser import FluxoParser as P
from gerado.FluxoVisitor import FluxoVisitor
from tipos import INTEIRO, REAL, LOGICO

TOLERANCIA = 1e-9   # regra: reais iguais se diferem menos que isso (relativo)


def limpa(nome):
    """Nome da fonte (pode ter acento) -> identificador LLVM ASCII."""
    s = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Za-z0-9_]", "_", s) or "x"


def real_ll(v):
    """Constante double em hexadecimal (representacao exata exigida pelo LLVM)."""
    return "0x%016X" % struct.unpack(">Q", struct.pack(">d", float(v)))[0]


class Local:
    """Posicao de memoria de um acesso (variavel, elemento, campo)."""

    def __init__(self, end, tipo, modo=None, tam=None):
        self.end = end      # ptr
        self.tipo = tipo    # Tipo do valor nesse endereco
        self.modo = modo    # vetor: 'array' ([N x T]) ou 'ptr' (parametro)
        self.tam = tam      # vetor: tamanho (constante ou valor i32)


class Funcao:
    """Acumula o codigo de uma funcao LLVM em construcao."""

    def __init__(self, cabecalho, retorno):
        self.cabecalho = cabecalho
        self.retorno = retorno     # Tipo de retorno (None = main)
        self.allocas = []
        self.corpo = []
        self.terminado = False
        self.bloco = "entry"

    def texto(self):
        return "\n".join([self.cabecalho, "entry:"] + self.allocas + self.corpo + ["}"])


class GeradorLLVM(FluxoVisitor):

    def __init__(self, analisador, windows=True):
        self.sem = analisador
        self.windows = windows     # Windows: triple mingw + console em UTF-8
        self.globais = []          # definicoes de variaveis globais
        self.strings = {}          # texto -> (nome, tamanho)
        self.funcoes = []          # Funcao finalizadas
        self.f = None              # funcao corrente
        self.main = None
        self.n_tmp = 0
        self.n_var = 0             # contador unico de variaveis e rotulos
        self.saidas_ciclo = []     # pilha de rotulos de saida (para 'rompe')
        self.nomes_usados = set()  # nomes globais do modulo (evita 'ação' = 'acao')

    # ============================================================ helpers
    def ll(self, t):
        k = t.kind
        if k == "inteiro":
            return "i32"
        if k == "real":
            return "double"
        if k == "logico":
            return "i1"
        if k == "texto":
            return "ptr"
        if k == "vazio":
            return "void"
        if k == "molde":
            return t.molde.ll
        if k == "vetor":
            return f"[{t.tam} x {self.ll(t.elem)}]" if t.tam is not None else "ptr"
        raise ValueError(k)

    @staticmethod
    def nome_unico(base, usados):
        """base, ou base.2, base.3... se ja usado (nomes com acento podem
        ficar iguais depois de limpos: 'ação' e 'acao' -> 'acao')."""
        nome, n = base, 1
        while nome in usados:
            n += 1
            nome = f"{base}.{n}"
        usados.add(nome)
        return nome

    def tmp(self):
        self.n_tmp += 1
        return f"%t{self.n_tmp}"

    def rotulo(self, prefixo):
        self.n_var += 1
        return f"{prefixo}.{self.n_var}"

    def emite(self, instr):
        if self.f.terminado:              # codigo apos ret/br: bloco inalcancavel
            self.abre_bloco(self.rotulo("morto"))
        self.f.corpo.append("  " + instr)

    def termina(self, instr):
        self.emite(instr)
        self.f.terminado = True

    def abre_bloco(self, nome):
        if not self.f.terminado:
            self.f.corpo.append(f"  br label %{nome}")
        self.f.corpo.append(f"{nome}:")
        self.f.terminado = False
        self.f.bloco = nome

    def alloca(self, nome, tipo):
        self.n_var += 1
        end = f"%{limpa(nome)}.{self.n_var}"
        self.f.allocas.append(f"  {end} = alloca {self.ll(tipo)}")
        return end

    def string(self, s):
        if s not in self.strings:
            dados = s.encode("utf-8") + b"\0"
            self.strings[s] = (f"@.str.{len(self.strings)}", len(dados))
        return self.strings[s][0]

    def valor_padrao(self, t):
        return {"inteiro": "0", "real": real_ll(0), "logico": "false",
                "texto": self.string("")}.get(t.kind, "zeroinitializer")

    def converte(self, val, de, para):
        if de.kind == "inteiro" and para.kind == "real":
            r = self.tmp()
            self.emite(f"{r} = sitofp i32 {val} to double")
            return r
        return val

    def chama(self, ret, nome, args):
        if ret == "void":
            self.emite(f"call void {nome}({args})")
            return None
        r = self.tmp()
        self.emite(f"{r} = call {ret} {nome}({args})")
        return r

    def carrega(self, p, t, pode_ser_nulo=False):
        r = self.tmp()
        self.emite(f"{r} = load {self.ll(t)}, ptr {p}")
        if t.kind == "texto" and pode_ser_nulo:
            # vetores e moldes comecam zerados: texto ainda nao preenchido vale ""
            return self.chama("ptr", "@fluxo.texto", f"ptr {r}")
        return r

    def verifica_zero(self, v, linha, msg):
        """Erro de execucao (com a linha do fonte) se o inteiro v for zero."""
        c = self.tmp()
        erro, ok = self.rotulo("erro.zero"), self.rotulo("nao.zero")
        self.emite(f"{c} = icmp eq i32 {v}, 0")
        self.termina(f"br i1 {c}, label %{erro}, label %{ok}")
        self.abre_bloco(erro)
        self.emite(f"call void @fluxo.erro(i32 {linha}, ptr {self.string(msg)})")
        self.termina("unreachable")
        self.abre_bloco(ok)

    def guarda(self, loc, v, t):
        """Guarda o valor v (tipo t) no endereco loc."""
        if loc.tipo.kind == "molde" and isinstance(v, Local):
            self.copia(loc.end, v.end, loc.tipo)      # molde inteiro: copia a memoria
            return
        v = self.converte(v, t, loc.tipo)
        self.emite(f"store {self.ll(loc.tipo)} {v}, ptr {loc.end}")

    def tamanho_bytes(self, t):
        """Tamanho em bytes do tipo t, calculado pelo proprio LLVM:
        o endereco do 'elemento 1' de um vetor de T que comeca em null."""
        p, n = self.tmp(), self.tmp()
        self.emite(f"{p} = getelementptr {self.ll(t)}, ptr null, i32 1")
        self.emite(f"{n} = ptrtoint ptr {p} to i64")
        return n

    def zera(self, end, t):
        """Zera um vetor/molde local com memset (um 'store' do agregado
        inteiro viraria milhoes de instrucoes num vetor grande)."""
        n = self.tamanho_bytes(t)
        self.emite(f"call void @llvm.memset.p0.i64(ptr {end}, i8 0, i64 {n}, i1 false)")

    def copia(self, dest, orig, t):
        """Copia um molde inteiro (a => b) com memcpy."""
        n = self.tamanho_bytes(t)
        self.emite(f"call void @llvm.memcpy.p0.p0.i64(ptr {dest}, ptr {orig}, i64 {n}, i1 false)")

    def formata(self, vals):
        """Monta formato printf e argumentos para uma lista de (valor, tipo)."""
        fmt, args = "", []
        for v, t in vals:
            if t.kind == "inteiro":
                fmt += "%d"; args.append(f"i32 {v}")
            elif t.kind == "real":
                fmt += "%.10g"; args.append(f"double {v}")
            elif t.kind == "texto":
                fmt += "%s"; args.append(f"ptr {v}")
            else:
                s = self.tmp()
                self.emite(f"{s} = select i1 {v}, ptr {self.string('verdadeiro')}, "
                           f"ptr {self.string('falso')}")
                fmt += "%s"; args.append(f"ptr {s}")
        return fmt, "".join(", " + a for a in args)

    # =========================================================== programa
    def visitPrograma(self, ctx):
        # nomes LLVM dos moldes e tarefas (antes de tudo: uma tarefa pode ser
        # chamada antes de sua declaracao)
        for m in self.sem.moldes.values():
            m.ll = '%"' + self.nome_unico("M." + limpa(m.nome), self.nomes_usados) + '"'
        for t in self.sem.tarefas.values():
            t.ll = "@" + self.nome_unico("t." + limpa(t.nome), self.nomes_usados)
        self.main = Funcao("define i32 @main() {", None)
        self.f = self.main
        if self.windows:
            self.emite("call i32 @SetConsoleOutputCP(i32 65001)")
            self.emite("call i32 @SetConsoleCP(i32 65001)")
        for item in ctx.item():
            if item.declMolde() is None:
                self.visit(item)
        self.f = self.main
        if not self.f.terminado:
            self.termina("ret i32 0")
        return self.monta_modulo()

    def monta_modulo(self):
        out = ["; ============================================================",
               ";  Codigo LLVM IR gerado pelo compilador Fluxo",
               "; ============================================================",
               ""]
        if self.windows:
            out[3:3] = ['target triple = "x86_64-w64-windows-gnu"']
        if self.sem.moldes:
            out.append("; ---- moldes (registros) ----")
            for m in self.sem.moldes.values():
                campos = ", ".join(self.ll(t) for t in m.campos.values())
                out.append(f"{m.ll} = type {{ {campos} }}")
            out.append("")
        out.append("; ---- textos constantes ----")
        self.string("%d"); self.string("%lf"); self.string(" %255[^\n]")
        self.string("verdadeiro"); self.string("falso")
        runtime = (RUNTIME.replace("@@VAZIO@@", self.string(""))
                   .replace("@@FMTERRO@@", self.string("Erro de execucao na linha %d: %s\n"))
                   .replace("@@MSGFIM@@", self.string("a entrada terminou antes desta leitura"))
                   .replace("@@MSGTIPO@@", self.string("o valor digitado nao combina com o "
                                                       "tipo da variavel")))
        for s, (nome, tam) in self.strings.items():
            enc = "".join(chr(b) if 32 <= b < 127 and b not in (34, 92) else "\\%02X" % b
                          for b in s.encode("utf-8") + b"\0")
            out.append(f'{nome} = private unnamed_addr constant [{tam} x i8] c"{enc}"')
        out.append("")
        if self.globais:
            out.append("; ---- variaveis globais ----")
            out.extend(self.globais)
            out.append("")
        out.append("; ---- biblioteca C / Windows ----")
        out += ["declare i32 @printf(ptr, ...)", "declare i32 @scanf(ptr, ...)",
                "declare i32 @snprintf(ptr, i64, ptr, ...)",
                "declare ptr @malloc(i64)", "declare i32 @strcmp(ptr, ptr)",
                "declare double @pow(double, double)",
                "declare double @sqrt(double)", "declare double @fabs(double)",
                "declare double @round(double)", "declare i32 @abs(i32)",
                "declare void @exit(i32)",
                "declare void @llvm.memset.p0.i64(ptr, i8, i64, i1)",
                "declare void @llvm.memcpy.p0.p0.i64(ptr, ptr, i64, i1)"]
        if self.windows:
            out += ["declare dllimport i32 @SetConsoleOutputCP(i32)",
                    "declare dllimport i32 @SetConsoleCP(i32)"]
        out.append("")
        out.append(runtime)
        for fn in self.funcoes:
            out.append(fn.texto())
            out.append("")
        out.append("; ---- programa principal ----")
        out.append(self.main.texto())
        return "\n".join(out) + "\n"

    # ======================================================== declaracoes
    def inicializa(self, sim, ini):
        """Gera a inicializacao de uma variavel ja alocada."""
        t = sim.tipo
        if ini is None:
            if sim.global_:
                return                    # globais ja nascem com o valor padrao
            if t.kind in ("vetor", "molde"):
                self.zera(sim.end, t)
            else:
                self.emite(f"store {self.ll(t)} {self.valor_padrao(t)}, ptr {sim.end}")
            return
        if isinstance(ini, P.IniVetorContext):
            if not sim.global_:
                self.zera(sim.end, t)
            for i, e in enumerate(ini.expr()):
                v, te = self.visit(e)
                v = self.converte(v, te, t.elem)
                p = self.tmp()
                self.emite(f"{p} = getelementptr inbounds {self.ll(t)}, ptr {sim.end}, i32 0, i32 {i}")
                self.emite(f"store {self.ll(t.elem)} {v}, ptr {p}")
            return
        expr = ini.expr() if isinstance(ini, P.IniExprContext) else ini
        v, te = self.visit(expr)
        self.guarda(Local(sim.end, t), v, te)

    def literal_constante(self, ini, t):
        """Se o inicializador e um literal simples, devolve a constante LLVM."""
        if ini is None or not isinstance(ini, (P.IniExprContext, P.ExprContext)):
            return None
        e = ini.expr() if isinstance(ini, P.IniExprContext) else ini
        neg = False
        if isinstance(e, P.ENegContext):
            neg, e = True, e.expr()
        if not isinstance(e, P.EPrimContext):
            return None
        p = e.primario()
        sinal = "-" if neg else ""
        if isinstance(p, P.PIntContext):
            n = int(sinal + p.getText())
            return real_ll(n) if t.kind == "real" else str(n)
        if isinstance(p, P.PRealContext) and t.kind == "real":
            return real_ll(sinal + p.getText())
        if isinstance(p, P.PTextoContext) and not neg:
            return self.string(decodifica(p.getText()))
        if isinstance(p, P.PLogicoContext) and not neg:
            return "true" if p.getText() == "verdadeiro" else "false"
        return None

    def declara(self, sim, ini):
        if sim.global_:
            sim.end = "@" + self.nome_unico("g." + limpa(sim.nome), self.nomes_usados)
            const = self.literal_constante(ini, sim.tipo)
            palavra = "constant" if sim.categoria == "const" and const else "global"
            valor = const or self.valor_padrao(sim.tipo)
            self.globais.append(f"{sim.end} = {palavra} {self.ll(sim.tipo)} {valor}")
            if const is None:
                self.inicializa(sim, ini)
        else:
            sim.end = self.alloca(sim.nome, sim.tipo)
            self.inicializa(sim, ini)

    def visitDeclCrie(self, ctx):
        for sim in ctx.fx_sims:
            self.declara(sim, ctx.inicial())

    def visitDeclFixo(self, ctx):
        self.declara(ctx.fx_sims[0], ctx.expr())

    def visitDeclTarefa(self, ctx):
        tarefa = ctx.fx_tarefa
        params, nomes, usados = [], [], set()
        for sim in tarefa.simbolos:
            pn = "%" + self.nome_unico("p." + limpa(sim.nome), usados)
            nomes.append(pn)
            if sim.tipo.kind == "vetor":
                params.append(f"ptr {pn}, i32 {pn}.tam")
            elif sim.tipo.kind == "molde":
                params.append(f"ptr {pn}")      # molde: passado por referencia
            else:
                params.append(f"{self.ll(sim.tipo)} {pn}")
        usa = f", usa {', '.join(sorted(tarefa.usa))}" if tarefa.usa else ""
        cab = (f"; tarefa {tarefa.nome} (linha {tarefa.linha}{usa})\n"
               f"define {self.ll(tarefa.retorno)} {tarefa.ll}({', '.join(params)}) {{")
        self.f = Funcao(cab, tarefa.retorno)
        for sim, pn in zip(tarefa.simbolos, nomes):
            if sim.tipo.kind == "vetor":
                sim.end, sim.vlen = pn, f"{pn}.tam"
            elif sim.tipo.kind == "molde":
                sim.end = pn
            else:
                sim.end = self.alloca(sim.nome, sim.tipo)
                self.emite(f"store {self.ll(sim.tipo)} {pn}, ptr {sim.end}")
        self.visit(ctx.bloco())
        if not self.f.terminado:
            r = tarefa.retorno
            self.termina("ret void" if r.kind == "vazio" else f"ret {self.ll(r)} {self.valor_padrao(r)}")
        self.funcoes.append(self.f)
        self.f = self.main

    # =================================================== comando de fluxo
    def le(self, loc, linha):
        """teclado => loc. O retorno do scanf (quantos valores leu) passa por
        @fluxo.leitura: valor do tipo errado ou fim da entrada = erro de execucao."""
        k, lidos = loc.tipo.kind, self.tmp()
        if k == "inteiro":
            self.emite(f"{lidos} = call i32 (ptr, ...) @scanf(ptr {self.string('%d')}, ptr {loc.end})")
        elif k == "real":
            self.emite(f"{lidos} = call i32 (ptr, ...) @scanf(ptr {self.string('%lf')}, ptr {loc.end})")
        else:
            buf = self.tmp()
            self.emite(f"{buf} = call ptr @malloc(i64 256)")
            self.emite(f"store i8 0, ptr {buf}")
            self.emite(f"{lidos} = call i32 (ptr, ...) @scanf(ptr {self.string(' %255[^' + chr(10) + ']')}, ptr {buf})")
            self.emite(f"store ptr {buf}, ptr {loc.end}")
        self.emite(f"call void @fluxo.leitura(i32 {lidos}, i32 {linha})")

    def concatena(self, vals):
        """REGRA: varias fontes fluindo para um texto viram um unico texto."""
        fmt, args = self.formata(vals)
        f = self.string(fmt)
        n, n1, n64, buf = self.tmp(), self.tmp(), self.tmp(), self.tmp()
        self.emite(f"{n} = call i32 (ptr, i64, ptr, ...) @snprintf(ptr null, i64 0, ptr {f}{args})")
        self.emite(f"{n1} = add i32 {n}, 1")
        self.emite(f"{n64} = sext i32 {n1} to i64")
        self.emite(f"{buf} = call ptr @malloc(i64 {n64})")
        self.emite(f"call i32 (ptr, i64, ptr, ...) @snprintf(ptr {buf}, i64 {n64}, ptr {f}{args})")
        return buf

    def visitCmdFluxo(self, ctx):
        modo = ctx.fx_modo
        fonte, etapas = ctx.fonte(), ctx.etapa()
        if modo == "teclado":
            for d in etapas[0].destino():
                self.le(self.local(d.alvo()), ctx.start.line)
            return
        vals = [self.visit(e) for e in fonte.expr()]
        for et in etapas[:-1]:                    # estagios: valores viram argumentos
            vals = [self.invoca(et, vals)]
        ultima = etapas[-1]
        if modo == "chamada":
            self.invoca(ultima, vals)
        elif modo == "tela":
            fmt, args = self.formata(vals)
            self.emite(f"call i32 (ptr, ...) @printf(ptr {self.string(fmt + chr(10))}{args})")
        elif modo == "resposta":
            v, t = vals[0]
            r = self.f.retorno
            self.termina(f"ret {self.ll(r)} {self.converte(v, t, r)}")
        elif modo == "texto":
            loc = self.local(ultima.destino(0).alvo())
            self.emite(f"store ptr {self.concatena(vals)}, ptr {loc.end}")
        elif modo == "espalha":                   # 1 valor -> varios destinos
            v, t = vals[0]
            for d in ultima.destino():
                self.guarda(self.local(d.alvo()), v, t)
        else:                                     # pares: n valores -> n destinos
            prontos = []
            for v, t in vals:                     # le tudo antes de guardar (troca a, b)
                if isinstance(v, Local):          # molde: copia para um temporario
                    temp = self.alloca("temp", t)
                    self.copia(temp, v.end, t)
                    v = Local(temp, t)
                prontos.append((v, t))
            for (v, t), d in zip(prontos, ultima.destino()):
                self.guarda(self.local(d.alvo()), v, t)

    # =========================================================== comandos
    def visitCmdChamada(self, ctx):
        args = ctx.argumentos().expr() if ctx.argumentos() else []
        self.invoca(ctx, [self.visit(a) for a in args])

    def visitCmdQuando(self, ctx):
        fim = self.rotulo("quando.fim")
        for g in ctx.guarda():
            if g.OUTRO() is not None:
                self.visit(g.bloco())
                break
            v, _ = self.visit(g.expr())
            entao, prox = self.rotulo("guarda.sim"), self.rotulo("guarda.nao")
            self.termina(f"br i1 {v}, label %{entao}, label %{prox}")
            self.abre_bloco(entao)
            self.visit(g.bloco())
            if not self.f.terminado:
                self.termina(f"br label %{fim}")
            self.abre_bloco(prox)
        self.abre_bloco(fim)

    def ciclo_contado(self, end_contador, inicio, limite, salto, corpo_fn):
        """Laco: contador vai de inicio rumo ao limite (inclusive) somando o salto."""
        self.emite(f"store i32 {inicio}, ptr {end_contador}")
        teste, corpo, inc, fim = (self.rotulo("ciclo.teste"), self.rotulo("ciclo.corpo"),
                                  self.rotulo("ciclo.salto"), self.rotulo("ciclo.fim"))
        self.abre_bloco(teste)
        i, c = self.tmp(), self.tmp()
        self.emite(f"{i} = load i32, ptr {end_contador}")
        if salto.lstrip("-").isdigit():           # salto constante
            op = "sge" if salto.startswith("-") else "sle"
            self.emite(f"{c} = icmp {op} i32 {i}, {limite}")
        else:                                     # salto calculado: decide pelo sinal
            pos, a, b = self.tmp(), self.tmp(), self.tmp()
            self.emite(f"{pos} = icmp sgt i32 {salto}, 0")
            self.emite(f"{a} = icmp sle i32 {i}, {limite}")
            self.emite(f"{b} = icmp sge i32 {i}, {limite}")
            self.emite(f"{c} = select i1 {pos}, i1 {a}, i1 {b}")
        self.termina(f"br i1 {c}, label %{corpo}, label %{fim}")
        self.abre_bloco(corpo)
        self.saidas_ciclo.append(fim)
        corpo_fn(i)
        self.saidas_ciclo.pop()
        self.abre_bloco(inc)
        i2, i3 = self.tmp(), self.tmp()
        self.emite(f"{i2} = load i32, ptr {end_contador}")
        self.emite(f"{i3} = add i32 {i2}, {salto}")
        self.emite(f"store i32 {i3}, ptr {end_contador}")
        self.termina(f"br label %{teste}")
        self.abre_bloco(fim)

    def visitCmdIntervalo(self, ctx):
        sim = ctx.fx_sim
        sim.end = self.alloca(sim.nome, INTEIRO)
        exprs = ctx.expr()
        ini, _ = self.visit(exprs[0])
        lim, _ = self.visit(exprs[1])
        salto = "1"
        if len(exprs) == 3:
            salto = self.literal_constante(exprs[2], INTEIRO)   # ex.: salto -5
            if salto is None:                                   # salto calculado
                salto, _ = self.visit(exprs[2])
                self.verifica_zero(salto, ctx.start.line, "o salto do ciclo e zero")
        self.ciclo_contado(sim.end, ini, lim, salto, lambda i: self.visit(ctx.bloco()))

    def visitCmdVezes(self, ctx):
        n, _ = self.visit(ctx.expr())
        cont = self.alloca("vez", INTEIRO)
        self.ciclo_contado(cont, "1", n, "1", lambda i: self.visit(ctx.bloco()))

    def visitCmdCada(self, ctx):
        """ciclo vetor => x : cada elemento flui para x."""
        loc, tv = self.visit(ctx.expr())
        sim = ctx.fx_sim
        sim.end = self.alloca(sim.nome, sim.tipo)
        idx = self.alloca("idx", INTEIRO)
        ultimo = self.tmp()
        self.emite(f"{ultimo} = sub i32 {loc.tam}, 1")

        def corpo(i):
            p = self.tmp()
            if loc.modo == "array":
                self.emite(f"{p} = getelementptr inbounds {self.ll(tv)}, ptr {loc.end}, i32 0, i32 {i}")
            else:
                self.emite(f"{p} = getelementptr inbounds {self.ll(tv.elem)}, ptr {loc.end}, i32 {i}")
            if sim.tipo.kind == "molde":
                self.guarda(Local(sim.end, sim.tipo), Local(p, sim.tipo), sim.tipo)
            else:
                self.guarda(Local(sim.end, sim.tipo), self.carrega(p, sim.tipo, True), sim.tipo)
            self.visit(ctx.bloco())
        self.ciclo_contado(idx, "0", ultimo, "1", corpo)

    def visitCmdDurante(self, ctx):
        teste, corpo, fim = (self.rotulo("durante.teste"), self.rotulo("durante.corpo"),
                             self.rotulo("durante.fim"))
        self.abre_bloco(teste)
        v, _ = self.visit(ctx.expr())
        self.termina(f"br i1 {v}, label %{corpo}, label %{fim}")
        self.abre_bloco(corpo)
        self.saidas_ciclo.append(fim)
        self.visit(ctx.bloco())
        self.saidas_ciclo.pop()
        if not self.f.terminado:
            self.termina(f"br label %{teste}")
        self.abre_bloco(fim)

    def visitCmdRompe(self, ctx):
        self.termina(f"br label %{self.saidas_ciclo[-1]}")

    def visitCmdEncerra(self, ctx):
        self.termina("ret i32 0" if self.f is self.main else "ret void")

    # ================================================== acesso a memoria
    def local(self, ctx):
        """Calcula o endereco de ID{i}@campo... (alvo ou pAcesso)."""
        sim = ctx.fx_sim
        t = sim.tipo
        if t.kind == "vetor":
            if sim.vlen is not None:
                loc = Local(sim.end, t, "ptr", sim.vlen)
            else:
                loc = Local(sim.end, t, "array", str(t.tam))
        else:
            loc = Local(sim.end, t)
        for s in ctx.sufixo():
            if isinstance(s, P.SufIndiceContext):
                bruto, _ = self.visit(s.expr())
                # REGRA do vetor circular: o indice da a volta no tamanho
                idx = self.chama("i32", "@fluxo.circular", f"i32 {bruto}, i32 {loc.tam}")
                p = self.tmp()
                elem = loc.tipo.elem
                if loc.modo == "array":
                    self.emite(f"{p} = getelementptr inbounds {self.ll(loc.tipo)}, ptr {loc.end}, i32 0, i32 {idx}")
                else:
                    self.emite(f"{p} = getelementptr inbounds {self.ll(elem)}, ptr {loc.end}, i32 {idx}")
                loc = Local(p, elem)
            else:
                m = loc.tipo.molde
                nome = s.ID().getText()
                p = self.tmp()
                self.emite(f"{p} = getelementptr inbounds {self.ll(loc.tipo)}, ptr {loc.end}, "
                           f"i32 0, i32 {m.indice(nome)}")
                loc = Local(p, m.campos[nome])
            if loc.tipo.kind == "vetor" and loc.modo is None:
                loc.modo, loc.tam = "array", str(loc.tipo.tam)
        return loc

    # ========================================================== chamadas
    def invoca(self, ctx, vals):
        """Chama a tarefa/nativa anotada em ctx com valores (valor, tipo)."""
        if getattr(ctx, "fx_nativa", None):
            return self.gera_nativa(ctx.fx_nativa, vals, ctx.start.line)
        tarefa = ctx.fx_tarefa
        partes = []
        for (pnome, ptipo, _), (v, t) in zip(tarefa.params, vals):
            if ptipo.kind == "vetor":
                partes.append(f"ptr {v.end}, i32 {v.tam}")
            elif ptipo.kind == "molde":
                partes.append(f"ptr {v.end}")
            else:
                partes.append(f"{self.ll(ptipo)} {self.converte(v, t, ptipo)}")
        r = self.chama(self.ll(tarefa.retorno), tarefa.ll, ", ".join(partes))
        return r, tarefa.retorno

    def gera_nativa(self, nome, vals, linha):
        if nome == "tamanho":
            return vals[0][0].tam, INTEIRO
        if nome == "raiz":
            v = self.converte(*vals[0], REAL)
            return self.chama("double", "@sqrt", f"double {v}"), REAL
        if nome == "abs":
            v, t = vals[0]
            if t.kind == "inteiro":
                return self.chama("i32", "@abs", f"i32 {v}"), INTEIRO
            return self.chama("double", "@fabs", f"double {v}"), REAL
        if nome in ("trunca", "arredonda"):
            v, t = vals[0]
            if t.kind == "inteiro":
                return v, INTEIRO
            if nome == "arredonda":
                v = self.chama("double", "@round", f"double {v}")
            r = self.tmp()
            self.emite(f"{r} = fptosi double {v} to i32")
            return r, INTEIRO
        (a, ta), (b, tb) = vals
        if nome in ("quociente", "resto"):
            if not (b.isdigit() and int(b) != 0):     # divisor constante dispensa o teste
                self.verifica_zero(b, linha, f"divisao por zero em {nome}<a, b>")
            r = self.tmp()
            self.emite(f"{r} = {'sdiv' if nome == 'quociente' else 'srem'} i32 {a}, {b}")
            return r, INTEIRO
        # maximo / minimo
        if ta.kind == tb.kind == "inteiro":
            t, cmp = INTEIRO, ("icmp sgt" if nome == "maximo" else "icmp slt")
        else:
            t = REAL
            a, b = self.converte(a, ta, REAL), self.converte(b, tb, REAL)
            cmp = "fcmp ogt" if nome == "maximo" else "fcmp olt"
        c, r = self.tmp(), self.tmp()
        self.emite(f"{c} = {cmp} {self.ll(t)} {a}, {b}")
        self.emite(f"{r} = select i1 {c}, {self.ll(t)} {a}, {self.ll(t)} {b}")
        return r, t

    # ======================================================== expressoes
    # cada visita devolve (valor, Tipo); para vetor/molde o valor e um Local
    def visitEPrim(self, ctx):
        return self.visit(ctx.primario())

    def visitPParen(self, ctx):
        return self.visit(ctx.expr())

    def visitPInt(self, ctx):
        return str(int(ctx.getText())), INTEIRO

    def visitPReal(self, ctx):
        return real_ll(ctx.getText()), REAL

    def visitPTexto(self, ctx):
        return self.string(decodifica(ctx.getText())), ctx.fx_tipo

    def visitPLogico(self, ctx):
        return ("true" if ctx.getText() == "verdadeiro" else "false"), LOGICO

    def visitPAcesso(self, ctx):
        loc = self.local(ctx)
        if loc.tipo.kind in ("vetor", "molde"):
            return loc, loc.tipo
        # elemento de vetor / campo de molde (sufixo) pode ser texto ainda nulo
        return self.carrega(loc.end, loc.tipo, bool(ctx.sufixo())), loc.tipo

    def visitPChamada(self, ctx):
        args = ctx.argumentos().expr() if ctx.argumentos() else []
        return self.invoca(ctx, [self.visit(a) for a in args])

    def visitENeg(self, ctx):
        v, t = self.visit(ctx.expr())
        r = self.tmp()
        if t.kind == "inteiro":
            self.emite(f"{r} = sub i32 0, {v}")
        else:
            self.emite(f"{r} = fneg double {v}")
        return r, t

    def binario(self, ctx, ops_int, ops_real):
        a, ta = self.visit(ctx.expr(0))
        b, tb = self.visit(ctx.expr(1))
        op = ctx.op.text
        r = self.tmp()
        if ta.kind == tb.kind == "inteiro" and op in ops_int:
            self.emite(f"{r} = {ops_int[op]} i32 {a}, {b}")
            return r, INTEIRO
        a, b = self.converte(a, ta, REAL), self.converte(b, tb, REAL)
        self.emite(f"{r} = {ops_real[op]} double {a}, {b}")
        return r, REAL

    def visitEMul(self, ctx):
        # REGRA: '/' e sempre divisao real (nao ha divisao inteira com '/')
        return self.binario(ctx, {"*": "mul"}, {"*": "fmul", "/": "fdiv"})

    def visitESoma(self, ctx):
        return self.binario(ctx, {"+": "add", "-": "sub"}, {"+": "fadd", "-": "fsub"})

    def visitEPot(self, ctx):
        a, ta = self.visit(ctx.expr(0))
        b, tb = self.visit(ctx.expr(1))
        if ta.kind == tb.kind == "inteiro":
            return self.chama("i32", "@fluxo.potencia", f"i32 {a}, i32 {b}"), INTEIRO
        a, b = self.converte(a, ta, REAL), self.converte(b, tb, REAL)
        return self.chama("double", "@pow", f"double {a}, double {b}"), REAL

    REL = {"=?": "eq", "<>?": "ne", "<?": "slt", "<=?": "sle", ">?": "sgt", ">=?": "sge"}

    def visitERel(self, ctx):
        a, ta = self.visit(ctx.expr(0))
        b, tb = self.visit(ctx.expr(1))
        op = self.REL[ctx.op.text]
        r = self.tmp()
        if ta.kind == "texto":
            c = self.chama("i32", "@strcmp", f"ptr {a}, ptr {b}")
            self.emite(f"{r} = icmp {op} i32 {c}, 0")
        elif ta.kind == "logico":
            self.emite(f"{r} = icmp {op} i1 {a}, {b}")
        elif ta.kind == tb.kind == "inteiro":
            self.emite(f"{r} = icmp {op} i32 {a}, {b}")
        else:
            # REGRA: reais sao comparados com tolerancia (fluxo.compara -> -1, 0, 1)
            a, b = self.converte(a, ta, REAL), self.converte(b, tb, REAL)
            c = self.chama("i32", "@fluxo.compara", f"double {a}, double {b}")
            self.emite(f"{r} = icmp {op} i32 {c}, 0")
        return r, LOGICO

    def visitENega(self, ctx):
        v, _ = self.visit(ctx.expr())
        r = self.tmp()
        self.emite(f"{r} = xor i1 {v}, true")
        return r, LOGICO

    def curto_circuito(self, ctx, eh_e):
        """'/\\' e '\\/' com avaliacao em curto-circuito (phi)."""
        a, _ = self.visit(ctx.expr(0))
        de_a = self.f.bloco
        nome = "e" if eh_e else "ou"
        dir_, fim = self.rotulo(nome + ".dir"), self.rotulo(nome + ".fim")
        if eh_e:
            self.termina(f"br i1 {a}, label %{dir_}, label %{fim}")
        else:
            self.termina(f"br i1 {a}, label %{fim}, label %{dir_}")
        self.abre_bloco(dir_)
        b, _ = self.visit(ctx.expr(1))
        de_b = self.f.bloco
        self.termina(f"br label %{fim}")
        self.abre_bloco(fim)
        r = self.tmp()
        curto = "false" if eh_e else "true"
        self.emite(f"{r} = phi i1 [ {curto}, %{de_a} ], [ {b}, %{de_b} ]")
        return r, LOGICO

    def visitEE(self, ctx):
        return self.curto_circuito(ctx, True)

    def visitEOu(self, ctx):
        return self.curto_circuito(ctx, False)


def decodifica(lit):
    """Remove aspas e trata escapes \\n \\t \\" \\\\ de um literal de texto."""
    corpo, out, i = lit[1:-1], [], 0
    while i < len(corpo):
        c = corpo[i]
        if c == "\\" and i + 1 < len(corpo):
            out.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}[corpo[i + 1]])
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


# funcoes auxiliares sempre incluidas no modulo
RUNTIME = r"""; ---- rotinas de apoio do Fluxo ----
; REGRA do vetor circular: indice i em vetor de tamanho n -> ((i mod n) + n) mod n
define i32 @fluxo.circular(i32 %i, i32 %n) {
entry:
  %r = srem i32 %i, %n
  %neg = icmp slt i32 %r, 0
  %r2 = add i32 %r, %n
  %res = select i1 %neg, i32 %r2, i32 %r
  ret i32 %res
}

; REGRA da comparacao de reais: iguais se |a-b| <= TOL * max(1, |a|, |b|)
; devolve -1 (a < b), 0 (a = b) ou 1 (a > b)
define i32 @fluxo.compara(double %a, double %b) {
entry:
  %d = fsub double %a, %b
  %ad = call double @fabs(double %d)
  %aa = call double @fabs(double %a)
  %ab = call double @fabs(double %b)
  %c1 = fcmp ogt double %aa, %ab
  %m1 = select i1 %c1, double %aa, double %ab
  %c2 = fcmp ogt double %m1, 1.0
  %m = select i1 %c2, double %m1, double 1.0
  %tol = fmul double %m, TOLHEX
  %igual = fcmp ole double %ad, %tol
  %menor = fcmp olt double %a, %b
  %s = select i1 %menor, i32 -1, i32 1
  %res = select i1 %igual, i32 0, i32 %s
  ret i32 %res
}

; potencia de inteiros; com expoente negativo da a parte inteira de
; 1 / base^|exp| (como quociente): 2 ^ -1 = 0, 1 ^ -3 = 1, (-1) ^ -3 = -1
define i32 @fluxo.potencia(i32 %base, i32 %exp) {
entry:
  %negativo = icmp slt i32 %exp, 0
  br i1 %negativo, label %neg, label %teste
neg:
  %b1 = icmp eq i32 %base, 1
  %bm1 = icmp eq i32 %base, -1
  %bit = and i32 %exp, 1
  %impar = icmp ne i32 %bit, 0
  %sinal = select i1 %impar, i32 -1, i32 1
  %rm1 = select i1 %bm1, i32 %sinal, i32 0
  %rneg = select i1 %b1, i32 1, i32 %rm1
  ret i32 %rneg
teste:
  %r = phi i32 [ 1, %entry ], [ %r2, %corpo ]
  %e = phi i32 [ %exp, %entry ], [ %e2, %corpo ]
  %continua = icmp sgt i32 %e, 0
  br i1 %continua, label %corpo, label %fim
corpo:
  %r2 = mul i32 %r, %base
  %e2 = sub i32 %e, 1
  br label %teste
fim:
  ret i32 %r
}

; texto de vetor/molde ainda nao preenchido (ponteiro nulo) vale ""
define ptr @fluxo.texto(ptr %t) {
entry:
  %nulo = icmp eq ptr %t, null
  %r = select i1 %nulo, ptr @@VAZIO@@, ptr %t
  ret ptr %r
}

; erro de execucao (ex.: divisao por zero): mostra a linha e termina com codigo 1
define void @fluxo.erro(i32 %linha, ptr %msg) {
entry:
  call i32 (ptr, ...) @printf(ptr @@FMTERRO@@, i32 %linha, ptr %msg)
  call void @exit(i32 1)
  unreachable
}

; confere uma leitura do teclado: o scanf devolve 1 se leu o valor, 0 se o
; valor digitado nao combina com o tipo e -1 se a entrada terminou
define void @fluxo.leitura(i32 %lidos, i32 %linha) {
entry:
  %ok = icmp eq i32 %lidos, 1
  br i1 %ok, label %fim, label %erro
erro:
  %acabou = icmp slt i32 %lidos, 0
  %msg = select i1 %acabou, ptr @@MSGFIM@@, ptr @@MSGTIPO@@
  call void @fluxo.erro(i32 %linha, ptr %msg)
  unreachable
fim:
  ret void
}
""".replace("TOLHEX", real_ll(TOLERANCIA))
