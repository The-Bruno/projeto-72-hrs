"""PDF vetorial em memória; usa exatamente as primitivas da prévia."""
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from app.modules.documentacao.layout import FONTE, preparar_fonte, LARGURA, ALTURA, texto


def desenhar(canvas,page):
    h=page['altura']
    for e in page['elementos']:
        canvas.setFillColor(HexColor(e['cor']))
        if e['tipo']=='texto':
            canvas.setFont(FONTE,e['tamanho']);canvas.drawString(e['x'],h-e['y'],e['texto'])
        elif e['tipo']=='retangulo':
            canvas.setStrokeColor(HexColor(e['borda']));canvas.setLineWidth(1)
            canvas.roundRect(e['x'],h-e['y']-e['altura'],e['largura'],e['altura'],8,stroke=1,fill=1)
        else:
            canvas.setStrokeColor(HexColor(e['cor']));canvas.setLineWidth(1.5)
            canvas.line(e['x1'],h-e['y1'],e['x2'],h-e['y2'])
            canvas.line(e['x2']-5,h-e['y2']+4,e['x2'],h-e['y2'])
            canvas.line(e['x2']-5,h-e['y2']-4,e['x2'],h-e['y2'])


def gerar_pdf(graphs):
    preparar_fonte();stream=BytesIO()
    canvas=Canvas(stream,pagesize=(LARGURA,ALTURA),pageCompression=1)
    canvas.setTitle('Fluxogramas por cenário / Banestes / dados fictícios')
    canvas.setAuthor('Simulador demonstrativo Banestes')
    if len(graphs)>1:
        elements=[]
        texto(elements,48,65,'Fluxogramas por cenário',1080,28,'#0052e0',32)
        texto(elements,48,104,'Cenários demonstrativos / resultados esperados, sem executar operações bancárias.',1080,13)
        texto(elements,48,138,'SUMÁRIO / todas as páginas em A3 paisagem',1080,13)
        y=178;offset=2
        for graph in graphs:
            y=texto(elements,48,y,f"{graph['id']} / {graph['titulo']} / páginas {offset}-{offset+len(graph['paginas'])-1}",1080,13, line=19)+16
            offset+=len(graph['paginas'])
        texto(elements,48,y+20,'Legenda: ATOR = pessoa/app; HTTP = API; PROCESSAMENTO = dados; DECISAO = regra; PERSISTENCIA = registro; RESULTADO = desfecho.',1080,11)
        texto(elements,48,y+65,'IDs Nxx e páginas nas setas referem-se às páginas locais de cada cenário. Auditoria é explicação, não evidência criada pela exportação.',1080,11)
        desenhar(canvas,dict(altura=ALTURA,elementos=elements));canvas.showPage()
    for graph in graphs:
        for page in graph['paginas']:
            desenhar(canvas,page);canvas.showPage()
    canvas.save();return stream.getvalue()
