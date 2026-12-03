"""Testes automaticos da linguagem Fluxo.

Compila todos os arquivos exemplos/**/*.flx (exemplos da entrega) e
testes/**/*.flx (testes de regressao de casos de borda):
  * nome com "_erro": a compilacao deve FALHAR e as mensagens do compilador
    devem ser iguais ao arquivo .esperado;
  * nome com "_falha_execucao": compila, e o programa deve terminar com
    erro de execucao (codigo 1) e a saida igual ao .esperado;
  * demais: a compilacao deve funcionar, o executavel e rodado com a entrada
    do arquivo .entrada (se existir) e a saida deve ser igual ao .esperado.

Uso:
    python testar.py            executa e compara
    python testar.py --gravar   (re)grava os arquivos .esperado
"""
import glob
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(AQUI, "build")


def roda(cmd, entrada=None):
    """Executa cmd; devolve (codigo, stdout). stderr so e anexado se o
    processo terminar de forma inesperada (codigo diferente de 0 e 1)."""
    dados = open(entrada, "rb").read() if entrada and os.path.exists(entrada) else b""
    r = subprocess.run(cmd, input=dados, capture_output=True)
    saida = r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    if r.returncode not in (0, 1):
        saida += r.stderr.decode("utf-8", "replace").replace("\r\n", "\n")
    return r.returncode, saida


def arquivos_de_teste():
    todos = []
    for pasta in ("exemplos", "testes"):
        todos += sorted(glob.glob(os.path.join(AQUI, pasta, "**", "*.flx"), recursive=True))
    return todos


def main():
    gravar = "--gravar" in sys.argv
    sys.stdout.reconfigure(errors="replace")   # console sem UTF-8 nao trava com 'π'
    try:
        import antlr4  # noqa: F401
    except ImportError:
        print("ERRO: este Python nao tem a biblioteca do ANTLR:\n  " + sys.executable +
              "\nInstale com:\n  \"" + sys.executable + "\" -m pip install antlr4-python3-runtime==4.13.2")
        sys.exit(2)
    os.makedirs(BUILD, exist_ok=True)
    arquivos = arquivos_de_teste()
    ok = falhas = 0
    for flx in arquivos:
        base = os.path.splitext(flx)[0]
        nome = os.path.relpath(flx, AQUI)
        simples = os.path.basename(base)
        exe = os.path.join(BUILD, simples)
        codigo, saida_comp = roda([sys.executable, os.path.join(AQUI, "fluxo.py"), "-o", exe], flx)
        if "_erro" in simples:
            obtido = saida_comp
            sucesso = codigo == 1
        else:
            if codigo != 0:
                print(f"FALHOU   {nome}: nao compilou\n{saida_comp}")
                falhas += 1
                continue
            if sys.platform == "win32":
                exe += ".exe"
            codigo, obtido = roda([exe], base + ".entrada")
            sucesso = codigo == (1 if "_falha_execucao" in simples else 0)
        esperado_arq = base + ".esperado"
        if gravar:
            with open(esperado_arq, "w", encoding="utf-8", newline="\n") as f:
                f.write(obtido)
            print(f"gravado  {nome}")
            continue
        esperado = open(esperado_arq, encoding="utf-8").read() if os.path.exists(esperado_arq) else None
        if sucesso and esperado is not None and obtido == esperado:
            print(f"PASSOU   {nome}")
            ok += 1
        else:
            print(f"FALHOU   {nome}  (codigo de saida {codigo})")
            print("  --- esperado ---\n" + (esperado or "(sem arquivo .esperado)"))
            print("  --- obtido ---\n" + obtido)
            falhas += 1
    if not gravar:
        print(f"\n{ok} passaram, {falhas} falharam, de {len(arquivos)} programas "
              "(exemplos + testes de regressao).")
        sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
