// =====================================================================
//  Gramatica da linguagem FLUXO (ANTLR 4.13.2) - versao 2
//  Ideia central: todo dado se move por um FLUXO '=>' da esquerda
//  para a direita:
//      20 => idade                 (guardar)
//      teclado => idade            (ler)
//      idade => tela               (mostrar)
//      x * 2 => resposta           (devolver de uma tarefa)
//      a, b => soma => tela        (passar por estagios)
// =====================================================================
grammar Fluxo;

// usado pelo token MENOS_LINHA (ver regras lexicas)
@lexer::members {
def inicio_de_linha(self):
    """Verdadeiro se, antes do token atual, so ha espacos na linha."""
    i = self._tokenStartCharIndex - 1
    while i >= 0:
        c = self._input.getText(i, i)
        if c == "\n":
            return True
        if c not in " \t\r":
            return False
        i -= 1
    return True
}

// ------------------------------ PROGRAMA -----------------------------
programa   : item* EOF ;

item       : declMolde
           | declTarefa
           | declVar
           | comando
           ;

// ------------------------------ TIPOS --------------------------------
// tipo basico ou molde, opcionalmente vetor:  real{10}   (param: real{})
tipo       : tipoBase (ACH NUM_INT? FCH)? ;
tipoBase   : INTEIRO_T | REAL_T | TEXTO_T | LOGICO_T | ID ;

// registro:   molde Aluno [ nome : texto, nota : real ]
declMolde  : MOLDE ID ACOL campo (VIRG campo)* FCOL ;
campo      : ID DOISP tipo ;

// ------------------------------ VARIAVEIS ----------------------------
declVar    : CRIE ID (VIRG ID)* DOISP tipo (VALE inicial)?     # declCrie
           | FIXO ID DOISP tipo VALE expr                       # declFixo
           ;
inicial    : expr                                               # iniExpr
           | ACH expr (VIRG expr)* FCH                          # iniVetor
           ;

// ------------------------------ TAREFAS (funcoes) --------------------
// tarefa media<v : real{}> usa total gera real faca ... fim
declTarefa : TAREFA ID ANG (param (VIRG param)*)? FANG
             (USA ID (VIRG ID)*)? (GERA tipo)? FACA bloco FIM ;
param      : ID DOISP tipo ;

bloco      : (declVar | comando)* ;

// ------------------------------ COMANDOS -----------------------------
comando    : fonte (FLUXO etapa)+                               # cmdFluxo
           | ID ANG argumentos? FANG                            # cmdChamada
           | QUANDO guarda+ FIM                                 # cmdQuando
           | CICLO expr RUMO expr (SALTO expr)? FLUXO ID FACA bloco FIM # cmdIntervalo
           | CICLO expr FLUXO ID FACA bloco FIM                 # cmdCada
           | CICLO expr VEZES FACA bloco FIM                    # cmdVezes
           | CICLO DURANTE expr FACA bloco FIM                  # cmdDurante
           | ROMPE                                              # cmdRompe
           | ENCERRA                                            # cmdEncerra
           ;

// guarda da selecao:   | condicao faca ...      ou      | outro faca ...
guarda     : BARRA (expr | OUTRO) FACA bloco ;

fonte      : TECLADO                                            # fonteTeclado
           | expr (VIRG expr)*                                  # fonteExpr
           ;
// cada etapa e um estagio (tarefa) ou a lista final de destinos
etapa      : destino (VIRG destino)* ;
destino    : TELA                                               # destTela
           | RESPOSTA                                           # destResposta
           | alvo                                               # destAlvo
           ;
alvo       : ID sufixo* ;
sufixo     : ACH expr FCH                                       # sufIndice
           | ARROBA ID                                          # sufCampo
           ;

argumentos : expr (VIRG expr)* ;

// ------------------------------ EXPRESSOES ---------------------------
// precedencia: da MAIOR (topo) para a MENOR (base)
expr       : primario                                           # ePrim
           | <assoc=right> expr POT expr                        # ePot
           | (MENOS | MENOS_LINHA) expr                         # eNeg
           | expr op=(MULT | DIV) expr                          # eMul
           | expr op=(MAIS | MENOS) expr                        # eSoma
           | expr op=(IGUAL | DIFER | MENOR | MENORIG | MAIOR | MAIORIG) expr  # eRel
           | NEGA expr                                          # eNega
           | expr E expr                                        # eE
           | expr OU expr                                       # eOu
           ;

primario   : NUM_INT                                            # pInt
           | NUM_REAL                                           # pReal
           | CADEIA                                             # pTexto
           | (VERDADEIRO | FALSO)                               # pLogico
           | ID ANG argumentos? FANG                            # pChamada
           | ID sufixo*                                         # pAcesso
           | APAR expr FPAR                                     # pParen
           ;

// =============================== LEXICO ==============================
// palavras-chave (aceitam a grafia com e sem acento)
MOLDE      : 'molde' ;
CRIE       : 'crie' ;
FIXO       : 'fixo' ;
VALE       : 'vale' ;
TAREFA     : 'tarefa' ;
USA        : 'usa' ;
GERA       : 'gera' ;
FACA       : 'faca' | 'faça' ;
FIM        : 'fim' ;
QUANDO     : 'quando' ;
OUTRO      : 'outro' ;
CICLO      : 'ciclo' ;
DURANTE    : 'durante' ;
RUMO       : 'rumo' ;          // ciclo 1 rumo 10 => i     (intervalo)
SALTO      : 'salto' ;         // ciclo 0 rumo 10 salto 2  (incremento)
VEZES      : 'vezes' ;
ROMPE      : 'rompe' ;
ENCERRA    : 'encerra' ;
RESPOSTA   : 'resposta' ;
TECLADO    : 'teclado' ;
TELA       : 'tela' ;
INTEIRO_T  : 'inteiro' ;
REAL_T     : 'real' ;
TEXTO_T    : 'texto' ;
LOGICO_T   : 'logico' | 'lógico' ;
VERDADEIRO : 'verdadeiro' ;
FALSO      : 'falso' ;
NEGA       : 'nega' ;

// simbolos (comparacoes sempre terminam com '?')
FLUXO      : '=>' ;
IGUAL      : '=?' ;
DIFER      : '<>?' ;
MENORIG    : '<=?' ;
MAIORIG    : '>=?' ;
MENOR      : '<?' ;
MAIOR      : '>?' ;
E          : '/\\' ;
OU         : '\\/' ;
POT        : '^' ;
MULT       : '*' ;
DIV        : '/' ;
MAIS       : '+' ;
// '-' no inicio da linha sempre comeca um NOVO comando (-5 => x): nunca e a
// subtracao continuando a linha anterior. Sem isso, "f<x>" seguido de uma
// linha "-5 => y" seria lido como "f<x> - 5 => y".
MENOS_LINHA : '-' {self.inicio_de_linha()}? ;
MENOS      : '-' ;
ANG        : '<' ;
FANG       : '>' ;
BARRA      : '|' ;
ARROBA     : '@' ;
DOISP      : ':' ;
VIRG       : ',' ;
APAR       : '(' ;
FPAR       : ')' ;
ACOL       : '[' ;
FCOL       : ']' ;
ACH        : '{' ;
FCH        : '}' ;

NUM_REAL   : [0-9]+ '.' [0-9]+ ;
NUM_INT    : [0-9]+ ;
CADEIA     : '"' ( '\\' [nt"\\] | ~["\\\r\n] )* '"' ;
ID         : [\p{L}_] [\p{L}\p{N}_]* ;

COMENT_BLOCO : '~*' .*? '*~' -> skip ;
COMENT_LINHA : '~~' ~[\r\n]* -> skip ;
ESPACO       : [ \t\r\n]+ -> skip ;
