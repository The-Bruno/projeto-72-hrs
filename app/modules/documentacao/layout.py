"""Primitivas vetoriais compartilhadas por SVG e PDF, medidas em pontos A3."""
from pathlib import Path
from threading import Lock
from xml.sax.saxutils import escape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

LARGURA,ALTURA=1190.551181,841.889764
FONTE='NunitoCenarios'
_font_lock=Lock()
CORES={'ATOR':'#475569','HTTP':'#0052e0','PROCESSAMENTO':'#087f8c',
       'DECISAO':'#966500','PERSISTENCIA':'#7351b5','RESULTADO':'#226d4c'}


def preparar_fonte():
    # Registro lazy: importar o app não lê arquivos, não abre conexões nem inicia threads.
    with _font_lock:
        if FONTE not in pdfmetrics.getRegisteredFontNames():
            path=Path(__file__).resolve().parents[2]/'static/fonts/nunito/nunito-pdf.ttf'
            pdfmetrics.registerFont(TTFont(FONTE,str(path)))


def quebrar(texto,largura,tamanho=11):
    """Quebra palavras e também endpoints sem espaços, sem reduzir a fonte."""
    preparar_fonte();lines=[];line=''
    for word in str(texto).replace('—','-').replace('→','->').replace('…','...').split():
        candidate=(line+' '+word).strip()
        if pdfmetrics.stringWidth(candidate,FONTE,tamanho)<=largura:
            line=candidate;continue
        if line:lines.append(line);line=''
        while pdfmetrics.stringWidth(word,FONTE,tamanho)>largura:
            end=1
            while end<len(word) and pdfmetrics.stringWidth(word[:end+1],FONTE,tamanho)<=largura:end+=1
            lines.append(word[:end]);word=word[end:]
        line=word
    if line:lines.append(line)
    return lines or ['']


def texto(elements,x,y,text,width,size=11,color='#263750',line=15):
    for row in quebrar(text,width,size):
        elements.append(dict(tipo='texto',x=x,y=y,texto=row,tamanho=size,cor=color))
        y+=line
    return y


def base(graph,page,total):
    elements=[dict(tipo='retangulo',x=0,y=0,largura=LARGURA,altura=ALTURA,cor='#ffffff',borda='#ffffff'),
              dict(tipo='retangulo',x=0,y=0,largura=12,altura=ALTURA,cor='#0052e0',borda='#0052e0')]
    texto(elements,36,35,'BANESTES / ARQUITETURA EXPLICADA',1000,12,'#0052e0')
    texto(elements,36,66,graph['id']+' / '+graph['titulo'],1080,24,'#162b4d',29)
    texto(elements,36,94,graph['aviso'],1100,11,'#966500')
    p=graph['premissas']
    reference=(f" | Cotação R$ {p['valor_brl']:.2f} / {p['prazo_meses']} meses" if p['tipo_valor']=='COTACAO'
               else f" | Pix R$ {p['valor_brl']:.2f}" if p['tipo_valor']=='PIX' else '')
    product=' | '+graph['modalidade'] if graph['id'] not in ('SC-01','SC-09','SC-12') else ''
    texto(elements,36,116,f"{graph['perfil']} | Renda R$ {p['renda_brl']:.2f} | Parcelas R$ {p['parcelas_atuais_brl']:.2f}"+product+reference,1110,11)
    texto(elements,36,139,graph['objetivo'],1110,11)
    texto(elements,36,767,'LEGENDA  '+ '  |  '.join(f'{key}: {label}' for key,label in [('ATOR','pessoa/app'),('HTTP','API'),('PROCESSAMENTO','dados'),('DECISAO','regra'),('PERSISTENCIA','registro'),('RESULTADO','desfecho')]),1110,11)
    texto(elements,36,790,f"{graph['versoes']['catalogo']} | Política {graph['versoes']['politica']} | Produto {graph['versoes']['produto']} | Fit {graph['versoes']['fit']} | Semântica {graph['versoes']['semantica']} | Página {page}/{total}",1110,11)
    texto(elements,36,812,'Dados fictícios / integrações simuladas / resultado esperado. Geração UTC: '+graph['gerado_em_utc'],1110,11)
    return elements


def paginar(graph):
    preparar_fonte();width=(LARGURA-72-72)/3
    rows=[]
    for start in range(0,len(graph['nos']),3):
        group=[]
        for node in graph['nos'][start:start+3]:
            blocks=[(node['id']+' / '+node['tipo']+(' / CONDICIONAL' if node['condicional'] else ''),11),
                    (node['titulo'],15),(node['responsavel'],11)]
            if node['endpoint']:blocks.append((node['metodo']+' '+node['endpoint'],11))
            if node['http_esperado']:blocks.append((f"HTTP esperado {node['http_esperado']}",11))
            blocks.append((node['texto'],11))
            outgoing=[edge for edge in graph['arestas'] if edge['origem']==node['id']]
            height=26+sum(len(quebrar(s,width-28,size))*(19 if size==15 else 15)+7 for s,size in blocks)
            # Referências de arestas ficam dentro do card; nenhuma seta cruza texto de outro bloco.
            height+=sum(len(quebrar('-> '+e['destino']+' (página 999) / '+e['condicao'],width-28,11))*15+5 for e in outgoing)
            group.append((node,blocks,outgoing,height))
        rows.append((group,max(n[3] for n in group)))
    pages=[];page_rows=[];y=176
    for group,height in rows:
        if height>564:raise ValueError('Bloco excede a página; dividir o conteúdo no catálogo.')
        if y+height>740 and page_rows:
            pages.append(page_rows);page_rows=[];y=176
        page_rows.append((group,y,height));y+=height+36
    if page_rows:pages.append(page_rows)
    positions={node['id']:(number,col,y,height) for number,rows_page in enumerate(pages,1)
               for group,y,height in rows_page for col,(node,*_) in enumerate(group)}
    result=[]
    for number,rows_page in enumerate(pages,1):
        elements=base(graph,number,len(pages))
        for group,y,height in rows_page:
            for col,(node,blocks,outgoing,_) in enumerate(group):
                x=36+col*(width+36);color=CORES[node['tipo']]
                elements.append(dict(tipo='retangulo',x=x,y=y,largura=width,altura=height,cor='#f7f9fd',borda=color))
                yy=y+20
                for index,(s,size) in enumerate(blocks):
                    yy=texto(elements,x+14,yy,s,width-28,size,color if index==0 else '#162b4d',19 if size==15 else 15)+7
                for edge in outgoing:
                    destination=positions[edge['destino']][0]
                    yy=texto(elements,x+14,yy,'-> '+edge['destino']+f' (página {destination}) / '+edge['condicao'],width-28,11,color)+5
                if col<len(group)-1:
                    a=x+width;b=x+width+31;cy=y+height/2
                    linked=any(e['origem']==node['id'] and e['destino']==group[col+1][0]['id'] for e in graph['arestas'])
                    if linked:elements.append(dict(tipo='seta',x1=a+3,y1=cy,x2=b,y2=cy,cor='#59718d'))
        result.append(dict(numero=number,largura=LARGURA,altura=ALTURA,elementos=elements))
    graph['paginas']=result;return graph


def svg(page):
    content=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {page["largura"]} {page["altura"]}" role="img" aria-label="Página gráfica do cenário">']
    for e in page['elementos']:
        if e['tipo']=='texto':
            content.append(f'<text x="{e["x"]}" y="{e["y"]}" font-family="Nunito, sans-serif" font-weight="450" font-size="{e["tamanho"]}" fill="{e["cor"]}">{escape(e["texto"])}</text>')
        elif e['tipo']=='retangulo':
            content.append(f'<rect x="{e["x"]}" y="{e["y"]}" width="{e["largura"]}" height="{e["altura"]}" rx="8" fill="{e["cor"]}" stroke="{e["borda"]}"/>')
        else:
            content.append(f'<path d="M{e["x1"]} {e["y1"]} L{e["x2"]} {e["y2"]} m-5 -4 l5 4 -5 4" fill="none" stroke="{e["cor"]}" stroke-width="1.5"/>')
    return ''.join(content)+'</svg>'
