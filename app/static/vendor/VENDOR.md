# Dependências de interface

Chart.js 4.4.7 é distribuído sob licença MIT pelo projeto https://github.com/chartjs/Chart.js.

`tools/fetch_vendor.py` obtém a versão fixa pelo CDN jsDelivr durante a preparação do ambiente/Colab. A página injeta o bundle local inline; o navegador do app não busca scripts, estilos ou imagens em CDN. O cabeçalho de licença do bundle é preservado. Sem o bundle, a interface mantém resumo textual e gráficos SVG de contingência; a configuração Colab baixa Chart.js antes de iniciar o servidor.

Os cinco ativos Banestes/Sicoob foram copiados das imagens limpas autorizadas pelo usuário. Capturas bancárias pessoais não integram estes ativos.

## Tipografia do CHG-03

Nunito variável é distribuída sob SIL Open Font License 1.1. Arquivo local `../fonts/nunito/nunito.ttf`, obtido do projeto oficial Google Fonts em `https://raw.githubusercontent.com/google/fonts/main/ofl/nunito/Nunito%5Bwght%5D.ttf` em 24/12/2026. Licença e créditos completos em `../fonts/nunito/NUNITO-OFL.txt`. A fonte é embutida em data URI no CSS por GET /, sem download de fontes pelo navegador ou dependência de CDN. Ela aproxima a tipografia arredondada da referência; não se afirma que a imagem usa essa mesma família.

SHA-256 do arquivo distribuído: `bb55a5ca5c2042335b3991af27c4d0705d0ef41cac6164ac737fd8f2a1e85207`. A execução usa este binário versionado, sem baixar `main` novamente.

Chart.js local: `chartjs/chart.umd.js`; imagens autorizadas: `../img/`. Organização CHG-06 mantém os binários e as licenças originais.
