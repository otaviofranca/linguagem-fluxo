"""Gera entrega/fluxo_desenvolvimento.zip para submeter no SIGAA (limite 10 MB).

Inclui o compilador (pasta fluxo/), os exemplos, a documentacao e o PDF da
especificacao. Exclui executaveis, arquivos .ll, build/ e caches do Python.
Uso: python empacotar.py
"""
import os
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
DESTINO = os.path.join(AQUI, "entrega", "fluxo_desenvolvimento.zip")
IGNORAR_PASTAS = {"build", "__pycache__"}
IGNORAR_EXT = {".exe", ".ll", ".o", ".pyc", ".html"}


def main():
    os.makedirs(os.path.dirname(DESTINO), exist_ok=True)
    with zipfile.ZipFile(DESTINO, "w", zipfile.ZIP_DEFLATED) as z:
        raiz = os.path.join(AQUI, "fluxo")
        for pasta, subpastas, arquivos in os.walk(raiz):
            subpastas[:] = [p for p in subpastas if p not in IGNORAR_PASTAS]
            for a in sorted(arquivos):
                if os.path.splitext(a)[1].lower() in IGNORAR_EXT:
                    continue
                caminho = os.path.join(pasta, a)
                z.write(caminho, os.path.relpath(caminho, AQUI))
        z.write(os.path.join(AQUI, "especificacao", "especificacao_fluxo.pdf"),
                os.path.join("fluxo", "especificacao_fluxo.pdf"))
    tam = os.path.getsize(DESTINO) / 1024
    print(f"Gerado: {DESTINO} ({tam:.0f} KB)")
    with zipfile.ZipFile(DESTINO) as z:
        for n in z.namelist():
            print("  ", n)


if __name__ == "__main__":
    main()
