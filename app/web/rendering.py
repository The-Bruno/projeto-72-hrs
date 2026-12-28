"""Apresentação HTML inline · rendering."""
import base64
from functools import lru_cache
from fastapi.responses import HTMLResponse
from pathlib import Path
APP_ROOT = Path(__file__).resolve().parents[1]
STATIC = APP_ROOT / 'static'
TEMPLATES = APP_ROOT / 'templates'

@lru_cache(maxsize=1)
def _build_html():
    # Recursos embutidos evitam requisições de arquivos estáticos através do proxy do Colab.
    html = (TEMPLATES / 'index.html').read_text(encoding='utf-8')
    login_jpg = STATIC / 'img/fundo-app-menina.jpg'
    assets = [
        ('fundo-desktop.jpg', 'fundo-desktop.jpg', 'image/jpeg'),
        ('fundo-app-menina.png', 'fundo-app-menina.jpg' if login_jpg.exists() else 'fundo-app-menina.png', 'image/jpeg' if login_jpg.exists() else 'image/png'),
        ('logo-app.png', 'logo-app.png', 'image/png'),
        ('logo-app-banestes.png', 'logo-app-banestes.png', 'image/png'),
        ('logo-sicoob.png', 'logo-sicoob.png', 'image/png'),
    ]
    for placeholder, filename, mime in assets:
        source = 'data:' + mime + ';base64,' + base64.b64encode((STATIC / 'img' / filename).read_bytes()).decode()
        if placeholder == 'logo-app.png':
            # A composição vetorial preserva as letras e funciona sem buscar outro asset no proxy.
            logo = (STATIC / 'img/logo-app-dobra-verde.svg').read_text(encoding='utf-8').replace('{{BANESTES_ORIGINAL}}', source)
            source = 'data:image/svg+xml;base64,' + base64.b64encode(logo.encode()).decode()
        html = html.replace('{{' + placeholder + '}}', source)
    css = (STATIC / 'css/style.css').read_text(encoding='utf-8')
    css = css.replace('{{NUNITO_FONT}}', 'data:font/ttf;base64,' + base64.b64encode((STATIC / 'fonts/nunito/nunito.ttf').read_bytes()).decode())
    html = html.replace('{{CSS}}', css)
    chart = (STATIC / 'vendor/chartjs/chart.umd.js').read_text(encoding='utf-8') if (STATIC / 'vendor/chartjs/chart.umd.js').exists() else ''
    javascript = (STATIC / 'js/app.js').read_text(encoding='utf-8')
    return html.replace('{{CHART}}', chart.replace('</script', '<\\/script')).replace('{{JS}}', javascript)

def render_page():
    return HTMLResponse(_build_html(), headers={'Cache-Control': 'no-store'})
