"""Verificações de referências e sequência, usadas nas jornadas isoladas de aceite."""
import re


def trecho_http(graph,endpoint,ocorrencia=0):
    nodes=[n for n in graph['nos'] if n['tipo']=='HTTP']
    starts=[i for i,n in enumerate(nodes) if n['endpoint']==endpoint]
    start=starts[ocorrencia]
    # Uma nova chamada App inicia outra ação; a coordenação interna pertence à mesma raiz.
    end=next((i for i in range(start+1,len(nodes)) if nodes[i]['responsavel'].startswith('App ->')),len(nodes))
    return [(n['metodo'],n['endpoint'],n['http_esperado']) for n in nodes[start:end]]


def conferir_sequencia(esperada,observada,contratos):
    """Normaliza IDs reais pelos templates dos contratos; não aceita sublista fora de ordem."""
    actual=[]
    for call in observada:
        candidates=[item for item in contratos.values() if item['metodo']==call['metodo'] and
            re.fullmatch(re.sub(r'\{[^}]+\}',r'[^/]+',item['endpoint']),call['endpoint'])]
        if len(candidates)!=1:raise ValueError('Referência HTTP ausente ou ambígua.')
        actual.append((call['metodo'],candidates[0]['endpoint'],call['status_http']))
    if esperada!=actual:raise ValueError('Ordem, rota ou status do cenário diverge da jornada real.')
