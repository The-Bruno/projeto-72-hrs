# Dependências de interface

Chart.js 4.4.7 é distribuído sob licença MIT pelo projeto https://github.com/chartjs/Chart.js.

`tools/fetch_vendor.py` obtém a versão fixa pelo CDN jsDelivr durante a preparação do ambiente/Colab. A página injeta o bundle local inline; o navegador do app não busca scripts, estilos ou imagens em CDN. O cabeçalho de licença do bundle é preservado. Sem o bundle, a interface mantém resumo textual e gráficos SVG de contingência; a configuração Colab baixa Chart.js antes de iniciar o servidor.

Os cinco ativos Banestes/Sicoob foram copiados das imagens limpas autorizadas pelo usuário. Capturas bancárias pessoais não integram estes ativos.
