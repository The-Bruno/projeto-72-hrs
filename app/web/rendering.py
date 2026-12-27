"""Apresentação HTML inline · rendering."""
import base64
from fastapi.responses import HTMLResponse
from pathlib import Path
APP_ROOT = Path(__file__).resolve().parents[1]
STATIC = APP_ROOT / 'static'
TEMPLATES = APP_ROOT / 'templates'

def render_page():
    # Recursos embutidos evitam requisições de arquivos estáticos através do proxy do Colab.
    html = (TEMPLATES / 'index.html').read_text(encoding='utf-8')
    for name, mime in [('fundo-desktop.jpg', 'image/jpeg'), ('fundo-app-menina.png', 'image/png'), ('logo-app.png', 'image/png'), ('logo-app-banestes.png', 'image/png'), ('logo-sicoob.png', 'image/png')]:
        source = 'data:' + mime + ';base64,' + base64.b64encode((STATIC / 'img' / name).read_bytes()).decode()
        if name == 'logo-app.png':
            # A composição vetorial preserva as letras e funciona sem buscar outro asset no proxy.
            logo = (STATIC / 'img/logo-app-dobra-verde.svg').read_text(encoding='utf-8').replace('{{BANESTES_ORIGINAL}}', source)
            source = 'data:image/svg+xml;base64,' + base64.b64encode(logo.encode()).decode()
        html = html.replace('{{' + name + '}}', source)
    css = (STATIC / 'css/style.css').read_text(encoding='utf-8')
    css += '\n' + (STATIC / 'css/cenarios.css').read_text(encoding='utf-8')
    css = css.replace('{{NUNITO_FONT}}', 'data:font/ttf;base64,' + base64.b64encode((STATIC / 'fonts/nunito/nunito.ttf').read_bytes()).decode())
    html = html.replace('{{CSS}}', css)
    chart = (STATIC / 'vendor/chartjs/chart.umd.js').read_text(encoding='utf-8') if (STATIC / 'vendor/chartjs/chart.umd.js').exists() else ''
    javascript='\n'.join((STATIC/'js'/name).read_text(encoding='utf-8') for name in ('app.js','cenarios.js'))
    from app.modules.pix.catalog import DEFAULT_CNPJ
    javascript=javascript.replace('{{PIX_DEFAULT_CNPJ}}', DEFAULT_CNPJ)
    html = html.replace('{{CHART}}', chart.replace('</script', '<\\/script')).replace('{{JS}}', javascript)
    return HTMLResponse(html, headers={'Cache-Control': 'no-store'})
