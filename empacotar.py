"""Gera entrega/linguagem_fluxo.zip com o projeto completo, pronto para rodar.

O ZIP leva o README, a especificacao, o compilador, a aplicacao (etapa 3) e
as dependencias, para que no Windows so seja preciso ter o Python:
  * a biblioteca do ANTLR 4.13.2, copiada do Python instalado para fluxo/antlr4/;
  * o clang (llvm-mingw) de ferramentas/llvm/, so com o necessario para gerar
    executaveis de Windows 64 bits.
Ficam de fora os arquivos gerados (.exe, .ll, build/, caches do Python).

Uso: python empacotar.py
"""
import os
import sys
import zipfile
from importlib import metadata

AQUI = os.path.dirname(os.path.abspath(__file__))
DESTINO = os.path.join(AQUI, "entrega", "linguagem_fluxo.zip")
RAIZ_ZIP = "linguagem_fluxo"
VERSAO_ANTLR = "4.13.2"

IGNORAR_PASTAS = {"build", "__pycache__"}
IGNORAR_EXT = {".exe", ".ll", ".o", ".pyc", ".html"}
# partes do llvm-mingw que o compilador Fluxo nao usa: outras arquiteturas,
# cabecalhos C, Python embutido e utilitarios de shell
LLVM_FORA = {"aarch64-w64-mingw32", "armv7-w64-mingw32", "i686-w64-mingw32",
             "include", "python", "busybox", "share"}


def adiciona_pasta(z, origem, destino, filtrar=True, fora=()):
    """Copia a pasta origem para destino dentro do ZIP."""
    n = 0
    for pasta, subpastas, arquivos in os.walk(origem):
        nivel_raiz = os.path.samefile(pasta, origem)
        subpastas[:] = sorted(p for p in subpastas if p not in IGNORAR_PASTAS
                              and not (nivel_raiz and p in fora))
        for a in sorted(arquivos):
            if filtrar and os.path.splitext(a)[1].lower() in IGNORAR_EXT:
                continue
            caminho = os.path.join(pasta, a)
            rel = os.path.relpath(caminho, origem)
            z.write(caminho, f"{RAIZ_ZIP}/{destino}/{rel}".replace("\\", "/"))
            n += 1
    return n


def main():
    import antlr4
    versao = metadata.version("antlr4-python3-runtime")
    if versao != VERSAO_ANTLR:
        sys.exit(f"ERRO: o Python tem o ANTLR {versao}; o parser foi gerado com o {VERSAO_ANTLR}.")
    llvm = os.path.join(AQUI, "ferramentas", "llvm")
    dists = [d for d in os.listdir(llvm) if os.path.isfile(os.path.join(llvm, d, "bin", "clang.exe"))]
    if len(dists) != 1:
        sys.exit("ERRO: era esperado um llvm-mingw em ferramentas/llvm/.")

    os.makedirs(os.path.dirname(DESTINO), exist_ok=True)
    with zipfile.ZipFile(DESTINO, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(AQUI, "README.md"), f"{RAIZ_ZIP}/README.md")
        print("README.md")
        for pasta in ("especificacao", "fluxo", "aplicacao"):
            n = adiciona_pasta(z, os.path.join(AQUI, pasta), pasta, fora={"antlr4"})
            print(f"{pasta}/: {n} arquivos")
        n = adiciona_pasta(z, os.path.dirname(antlr4.__file__), "fluxo/antlr4")
        dist_info = metadata.distribution("antlr4-python3-runtime")
        z.writestr(f"{RAIZ_ZIP}/fluxo/antlr4/METADATA.txt", dist_info.read_text("METADATA"))
        print(f"fluxo/antlr4/: {n + 1} arquivos (ANTLR {versao}, licenca BSD)")
        n = adiciona_pasta(z, os.path.join(llvm, dists[0]), f"ferramentas/llvm/{dists[0]}",
                           filtrar=False, fora=LLVM_FORA)
        print(f"ferramentas/llvm/{dists[0]}/: {n} arquivos")
    print(f"\nGerado: {DESTINO} ({os.path.getsize(DESTINO) / 2**20:.0f} MB)")


if __name__ == "__main__":
    main()
