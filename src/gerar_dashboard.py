"""Gera dashboard/index.html: o painel publicado no Claude, em versão que abre em qualquer navegador.

    python src/dados_dashboard.py      # atualiza os dados do painel (dados/dashboard/)
    python src/gerar_dashboard.py      # monta dashboard/index.html
    python -m http.server              # na raiz do repositório; abra http://localhost:8000/dashboard/
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "dashboard"

TOKENS = """
#dash-root { max-width: 1200px; margin: 0 auto; padding: 24px 16px 48px;
  --color-fg: #191919; --color-fg-muted: #666; --color-bg: #fafaf8; --color-panel: #fff; --color-border-line: #e5e5e2;
  --color-ok: #008a17; --color-warn: #d28e05; --color-bad: #c62828;
  --font-anthropic-sans: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; --font-anthropic-serif: Georgia, serif;
  --cds-font-size-caption: 12.5px; --cds-font-size-body: 15px; --cds-font-size-heading: 18px; --cds-font-size-title: 30px;
  --cds-font-weight-medium: 600; --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 12px; --cds-gap-lg: 16px; --cds-gap-xl: 28px;
  --cds-pad-lg: 18px; --cds-radius: 10px; --cds-text-secondary: #666; --cds-chart-grid: #ececec; --cds-chart-axis: #bbb;
  --cds-chart-reference: #555; --cds-surface-popover: #fff; --cds-border: #ddd; --cds-shadow-popover: 0 4px 16px rgba(0,0,0,.12);
  color: var(--color-fg); font-family: var(--font-anthropic-sans); font-size: var(--cds-font-size-body); }
body { margin: 0; background: #fafaf8; }
.dash-skeleton { color: transparent; background: #eee; border-radius: 4px; }
"""


def main():
    pagina = (PASTA / "pagina.html").read_text(encoding="utf-8")
    pagina = "\n".join(l for l in pagina.splitlines() if not l.startswith("<meta name=\"dash-"))
    params = json.loads((PASTA / "parametros.json").read_text(encoding="utf-8"))
    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Segurança pública — Telêmaco Borba e Paraná</title>
<!-- arquivo gerado por src/gerar_dashboard.py a partir de dashboard/pagina.html; edite a página, não este arquivo -->
<style>{TOKENS}</style>
<script src="https://cdn.jsdelivr.net/npm/d3@7"></script>
<script src="dash-local.js"></script>
<script>window.DASH_PARAMS = {json.dumps(params, ensure_ascii=False)};</script>
</head>
<body>
<div id="dash-root">
{pagina}
</div>
</body>
</html>
"""
    (PASTA / "index.html").write_text(html, encoding="utf-8")
    print("dashboard/index.html gerado")


if __name__ == "__main__":
    main()
