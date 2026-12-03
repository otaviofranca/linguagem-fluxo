"""Gera o .html e o .pdf (padrao academico) a partir de um .md.

Uso: python gerar_pdf.py [arquivo.md]       (padrao: especificacao_fluxo.md)
Requer: pip install markdown ; Microsoft Edge ou Google Chrome instalado.

O documento recebe o cabecalho oficial da UFPI (brasao.png, nesta pasta),
texto em Times New Roman 12, justificado, sem cores, e paginas numeradas.
"""
import base64
import html
import os
import re
import subprocess
import sys

import markdown

AQUI = os.path.dirname(os.path.abspath(__file__))
MD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "especificacao_fluxo.md")
BASE = os.path.splitext(MD)[0]

PALAVRAS = ("molde crie fixo vale tarefa usa gera faca faça fim quando outro ciclo durante "
            "rumo salto vezes rompe encerra teclado tela resposta nega").split()
TIPOS = "inteiro real texto logico lógico".split()

TOKEN = re.compile(r'(?P<com>~~[^\n]*|~\*.*?\*~)|(?P<str>"(?:\\.|[^"\\\n])*")'
                   r'|(?P<id>[^\W\d]\w*)', re.S)


def destaca(codigo):
    """Listagem sem cores: palavras-chave e tipos em negrito, comentarios em italico."""
    out, pos = [], 0
    for m in TOKEN.finditer(codigo):
        out.append(html.escape(codigo[pos:m.start()]))
        txt = m.group(0)
        if m.lastgroup == "com":
            out.append(f"<i>{html.escape(txt)}</i>")
        elif m.lastgroup == "id" and (txt in PALAVRAS or txt in TIPOS):
            out.append(f"<b>{txt}</b>")
        else:
            out.append(html.escape(txt))
        pos = m.end()
    out.append(html.escape(codigo[pos:]))
    return "".join(out)


def processa_blocos(texto):
    """Substitui ```flx / ```saida / ```ebnf / ```txt por <pre>."""
    def troca(m):
        lang, corpo = m.group(1) or "", m.group(2)
        longo = " longo" if corpo.count(chr(10)) > 30 else ""
        if lang == "flx":
            return f'<pre class="flx{longo}"><code>{destaca(corpo)}</code></pre>'
        return f'<pre class="{lang or "txt"}{longo}"><code>{html.escape(corpo)}</code></pre>'
    return re.sub(r"```(\w*)\n(.*?)```", troca, texto, flags=re.S)


def cabecalho():
    img = base64.b64encode(open(os.path.join(AQUI, "brasao.png"), "rb").read()).decode()
    return f"""
<div class="cabecalho">
  <img src="data:image/png;base64,{img}" alt="Brasão da República">
  <p class="inst">MINISTÉRIO DA EDUCAÇÃO<br>UNIVERSIDADE FEDERAL DO PIAUÍ<br>
     CENTRO DE CIÊNCIAS DA NATUREZA – CCN</p>
  <p class="end">Campus Universitário Ministro Petrônio Portella, Bloco 06 – Bairro Ininga,<br>
     CEP 64049-550 – Teresina-Piauí-Brasil – Fone: (86) 3215-5565 – Fax: (86) 3215-5560</p>
</div>
<p class="ident">Curso: Ciência da Computação<br>Disciplina: Compiladores<br>
Professor: Glauber Dias<br>Aluno: Otávio da Conceição França</p>
"""


CSS = """
@page { size: A4; margin: 2.5cm 2cm 2cm 3cm;
        @bottom-right { content: counter(page); font-family: "Times New Roman", serif;
                        font-size: 10pt; } }
body { font-family: "Times New Roman", Times, serif; font-size: 12pt; color: #000;
       line-height: 1.5; text-align: justify; }
.cabecalho { text-align: center; }
.cabecalho img { width: 1.9cm; height: 1.9cm; }
.cabecalho p { margin: 2px 0; }
.inst { font-weight: bold; font-size: 11pt; line-height: 1.25; }
.end { font-style: italic; font-size: 10pt; line-height: 1.25; }
.ident { font-weight: bold; font-size: 11pt; line-height: 1.3; text-align: left; margin: 14px 0 28px; }
h1 { font-size: 14pt; text-align: center; text-transform: uppercase; margin: 10px 0 4px; }
.subtitulo { text-align: center; margin-bottom: 26px; }
h2 { font-size: 12pt; text-transform: uppercase; margin: 22px 0 6px; page-break-after: avoid; }
h3 { font-size: 12pt; margin: 16px 0 6px; page-break-after: avoid; }
p { margin: 0 0 8px; }
hr { display: none; }
ul { margin: 4px 0 8px; padding-left: 24px; } li { margin: 2px 0; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 10.5pt;
        line-height: 1.3; text-align: left; }
tr { page-break-inside: avoid; }  thead { display: table-header-group; }
th, td { border: 1px solid #000; padding: 3px 6px; vertical-align: top; }
th { font-weight: bold; }
td strong { font-weight: normal; }
code { font-family: Consolas, "Courier New", monospace; font-size: 10.5pt; }
pre { border: 1px solid #000; padding: 5px 7px; margin: 6px 0 12px; page-break-inside: avoid;
      white-space: pre-wrap; text-align: left; line-height: 1.25; }
pre code { font-size: 8.3pt; }
pre.longo { page-break-inside: auto; }
pre.txt { line-height: 1.05; }
pre.txt code { font-family: Consolas, "Courier New", monospace; }
pre.saida::before { content: "Saída:"; display: block; font-family: "Times New Roman", serif;
                    font-style: italic; font-size: 10.5pt; margin-bottom: 2px; }
p:has(+ pre), p:has(+ table) { page-break-after: avoid; }
"""


def main():
    with open(MD, encoding="utf-8") as f:
        texto = f.read()
    corpo = markdown.markdown(processa_blocos(texto), extensions=["tables"])
    corpo = corpo.replace(r"\|", "|")      # "\|" escapa a barra nas tabelas
    titulo = re.search(r"^# (.*)$", texto, re.M).group(1).replace("*", "")
    pagina = (f'<!doctype html><html lang="pt-br"><head><meta charset="utf-8">'
              f"<title>{titulo}</title><style>{CSS}</style></head>"
              f"<body>{cabecalho()}{corpo}</body></html>")
    with open(BASE + ".html", "w", encoding="utf-8") as f:
        f.write(pagina)
    navegadores = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                   r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                   r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
    nav = next((n for n in navegadores if os.path.exists(n)), None)
    if nav is None:
        print("HTML gerado; abra-o no navegador e imprima como PDF.")
        return
    url = "file:///" + os.path.abspath(BASE + ".html").replace("\\", "/")
    subprocess.run([nav, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={os.path.abspath(BASE + '.pdf')}", url], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("Gerado:", BASE + ".pdf")


if __name__ == "__main__":
    main()
