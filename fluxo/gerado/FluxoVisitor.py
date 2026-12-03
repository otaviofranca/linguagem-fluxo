# Generated from Fluxo.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .FluxoParser import FluxoParser
else:
    from FluxoParser import FluxoParser

# This class defines a complete generic visitor for a parse tree produced by FluxoParser.

class FluxoVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by FluxoParser#programa.
    def visitPrograma(self, ctx:FluxoParser.ProgramaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#item.
    def visitItem(self, ctx:FluxoParser.ItemContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#tipo.
    def visitTipo(self, ctx:FluxoParser.TipoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#tipoBase.
    def visitTipoBase(self, ctx:FluxoParser.TipoBaseContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#declMolde.
    def visitDeclMolde(self, ctx:FluxoParser.DeclMoldeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#campo.
    def visitCampo(self, ctx:FluxoParser.CampoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#declCrie.
    def visitDeclCrie(self, ctx:FluxoParser.DeclCrieContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#declFixo.
    def visitDeclFixo(self, ctx:FluxoParser.DeclFixoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#iniExpr.
    def visitIniExpr(self, ctx:FluxoParser.IniExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#iniVetor.
    def visitIniVetor(self, ctx:FluxoParser.IniVetorContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#declTarefa.
    def visitDeclTarefa(self, ctx:FluxoParser.DeclTarefaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#param.
    def visitParam(self, ctx:FluxoParser.ParamContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#bloco.
    def visitBloco(self, ctx:FluxoParser.BlocoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdFluxo.
    def visitCmdFluxo(self, ctx:FluxoParser.CmdFluxoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdChamada.
    def visitCmdChamada(self, ctx:FluxoParser.CmdChamadaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdQuando.
    def visitCmdQuando(self, ctx:FluxoParser.CmdQuandoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdIntervalo.
    def visitCmdIntervalo(self, ctx:FluxoParser.CmdIntervaloContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdCada.
    def visitCmdCada(self, ctx:FluxoParser.CmdCadaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdVezes.
    def visitCmdVezes(self, ctx:FluxoParser.CmdVezesContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdDurante.
    def visitCmdDurante(self, ctx:FluxoParser.CmdDuranteContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdRompe.
    def visitCmdRompe(self, ctx:FluxoParser.CmdRompeContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#cmdEncerra.
    def visitCmdEncerra(self, ctx:FluxoParser.CmdEncerraContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#guarda.
    def visitGuarda(self, ctx:FluxoParser.GuardaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#fonteTeclado.
    def visitFonteTeclado(self, ctx:FluxoParser.FonteTecladoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#fonteExpr.
    def visitFonteExpr(self, ctx:FluxoParser.FonteExprContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#etapa.
    def visitEtapa(self, ctx:FluxoParser.EtapaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#destTela.
    def visitDestTela(self, ctx:FluxoParser.DestTelaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#destResposta.
    def visitDestResposta(self, ctx:FluxoParser.DestRespostaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#destAlvo.
    def visitDestAlvo(self, ctx:FluxoParser.DestAlvoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#alvo.
    def visitAlvo(self, ctx:FluxoParser.AlvoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#sufIndice.
    def visitSufIndice(self, ctx:FluxoParser.SufIndiceContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#sufCampo.
    def visitSufCampo(self, ctx:FluxoParser.SufCampoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#argumentos.
    def visitArgumentos(self, ctx:FluxoParser.ArgumentosContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#eMul.
    def visitEMul(self, ctx:FluxoParser.EMulContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#eE.
    def visitEE(self, ctx:FluxoParser.EEContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#eNega.
    def visitENega(self, ctx:FluxoParser.ENegaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#eSoma.
    def visitESoma(self, ctx:FluxoParser.ESomaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#eNeg.
    def visitENeg(self, ctx:FluxoParser.ENegContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#eOu.
    def visitEOu(self, ctx:FluxoParser.EOuContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#eRel.
    def visitERel(self, ctx:FluxoParser.ERelContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#ePrim.
    def visitEPrim(self, ctx:FluxoParser.EPrimContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#ePot.
    def visitEPot(self, ctx:FluxoParser.EPotContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#pInt.
    def visitPInt(self, ctx:FluxoParser.PIntContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#pReal.
    def visitPReal(self, ctx:FluxoParser.PRealContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#pTexto.
    def visitPTexto(self, ctx:FluxoParser.PTextoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#pLogico.
    def visitPLogico(self, ctx:FluxoParser.PLogicoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#pChamada.
    def visitPChamada(self, ctx:FluxoParser.PChamadaContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#pAcesso.
    def visitPAcesso(self, ctx:FluxoParser.PAcessoContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by FluxoParser#pParen.
    def visitPParen(self, ctx:FluxoParser.PParenContext):
        return self.visitChildren(ctx)



del FluxoParser