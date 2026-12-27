/* Ferramenta didática independente: nunca usa o contexto do Fluxo do simulador. */
const ferramentaCenarios={geracao:0,catalogo:null,selecionados:new Set(),modalidades:{},cache:new Map(),
  ativo:'SC-02',pagina:0,zoom:1,retorno:null,ocupado:false,contagem:0};

async function consultarDocumentacao(path,body=null,binario=false){
  const headers={'X-Demo-Session-ID':state.session,'X-Conta-ID':state.account,
    'X-Correlation-ID':uuid(),'X-Interacao-ID':uuid()};
  if(body)headers['Content-Type']='application/json';
  const response=await fetch(path,{method:body?'POST':'GET',headers,body:body?JSON.stringify(body):null});
  if(!response.ok){const error=await response.json();throw new Error(error.erro?.mensagem||'Documento indisponível. Tente novamente.');}
  return binario?response.blob():(await response.json()).dados;
}

async function abrirCenarios(){
  const f=ferramentaCenarios,generation=++f.geracao;
  const dialog=$('#scenarios-dialog');if(!dialog.open)f.retorno=document.activeElement;
  $('.tools').removeAttribute('open');dialog.showModal();$('#close-scenarios').focus();
  f.catalogo=null;f.grafico=null;$('#scenario-canvas').replaceChildren();$('#scenarios-list').replaceChildren();
  $('#scenarios-download').disabled=true;
  $('#scenarios-all').disabled=true;$('#scenario-product').disabled=true;
  $('#scenario-prev').disabled=true;$('#scenario-next').disabled=true;
  $('#scenarios-status').textContent='Carregando catálogo demonstrativo…';
  $('#scenarios-retry').hidden=true;
  try{
    f.catalogo=await consultarDocumentacao('api/v1/documentacao/cenarios');
    if(generation!==f.geracao||!dialog.open)return;
    f.selecionados=new Set(['SC-02']);f.ativo='SC-02';f.modalidades={};f.cache.clear();f.pagina=0;
    $('#scenarios-all').disabled=false;$('#scenario-product').disabled=false;
    $('#scenarios-list').innerHTML=f.catalogo.cenarios.map(item=>`<article class="scenario-option">
      <label><input type="checkbox" data-scenario-select="${esc(item.id)}" ${item.id==='SC-02'?'checked':''}>Incluir ${esc(item.id)} no PDF</label>
      <button data-scenario-preview="${esc(item.id)}">${esc(item.titulo)}</button>
      <small>${esc(item.grupo)} · ${esc(item.perfil)}</small></article>`).join('');
    $('#scenarios-all').checked=false;await mostrarCenario('SC-02');
  }catch(error){erroCenarios(error);}
}

function erroCenarios(error){
  if(!$('#scenarios-dialog').open)return;
  $('#scenarios-status').textContent=error.message;$('#scenarios-retry').hidden=false;
  $('#scenarios-download').disabled=true;
}

function obterCenario(id){
  const f=ferramentaCenarios,item=f.catalogo.cenarios.find(c=>c.id===id);
  const product=f.modalidades[id]||item.modalidade_padrao,key=id+':'+product;
  if(!f.cache.has(key)){
    const promise=consultarDocumentacao(`api/v1/documentacao/cenarios/${encodeURIComponent(id)}/fluxograma?modalidade=${encodeURIComponent(product)}&versao_catalogo=${encodeURIComponent(f.catalogo.versao)}`);
    f.cache.set(key,promise);promise.catch(()=>{if(f.cache.get(key)===promise)f.cache.delete(key);});
  }
  return f.cache.get(key);
}

async function mostrarCenario(id){
  const f=ferramentaCenarios,generation=++f.geracao;f.ativo=id;f.pagina=0;
  $('#scenarios-status').textContent='Montando projeção com a política do Motor…';
  $('#scenarios-retry').hidden=true;
  $('#scenarios-download').disabled=true;
  const item=f.catalogo.cenarios.find(c=>c.id===id);
  $('#scenario-product').innerHTML=item.modalidades.map(product=>`<option value="${esc(product)}">${esc(labels[product])}</option>`).join('');
  $('#scenario-product').value=f.modalidades[id]||item.modalidade_padrao;
  $('#scenario-premises').textContent=item.objetivo+' '+item.pre_condicoes;
  $$('.scenario-option').forEach(row=>row.classList.toggle('active',row.querySelector('button').dataset.scenarioPreview===id));
  try{
    const graph=await obterCenario(id);
    if(generation!==f.geracao||!$('#scenarios-dialog').open)return;
    f.grafico=graph;desenharCenario(true);await contarPaginas();
  }catch(error){if(generation===f.geracao)erroCenarios(error);}
}

async function contarPaginas(){
  const f=ferramentaCenarios,generation=f.geracao,contagem=++f.contagem;
  $('#scenarios-download').disabled=true;
  try{
    const ids=[...f.selecionados],graphs=await Promise.all(ids.map(obterCenario));
    if(generation!==f.geracao||contagem!==f.contagem||!$('#scenarios-dialog').open)return;
    const pages=graphs.reduce((sum,graph)=>sum+graph.paginas.length,ids.length>1?1:0);
    $('#scenarios-status').textContent=`${ids.length} cenário(s) selecionado(s) · ${pages} página(s) · A3 paisagem · texto mínimo 11 pt`;
    $('#scenarios-download').disabled=!ids.length||f.ocupado;$('#scenarios-retry').hidden=true;
  }catch(error){if(generation===f.geracao)erroCenarios(error);}
}

function desenharCenario(ajustar=false){
  const f=ferramentaCenarios,page=f.grafico?.paginas[f.pagina];if(!page)return;
  const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
  svg.setAttribute('viewBox',`0 0 ${page.largura} ${page.altura}`);
  svg.setAttribute('role','img');svg.setAttribute('aria-label',`${f.grafico.id}: ${f.grafico.titulo}, página ${f.pagina+1}`);
  // Valores vêm do DTO validado; texto é textContent, nunca HTML/SVG arbitrário.
  for(const e of page.elementos){
    const tag=e.tipo==='texto'?'text':e.tipo==='retangulo'?'rect':'path';
    const node=document.createElementNS(ns,tag);node.setAttribute('fill',e.cor);
    if(tag==='text'){
      node.setAttribute('x',e.x);node.setAttribute('y',e.y);node.setAttribute('font-family','Nunito, sans-serif');node.setAttribute('font-weight',450);node.setAttribute('font-size',e.tamanho);node.textContent=e.texto;
    }else if(tag==='rect'){
      for(const [attribute,key] of [['x','x'],['y','y'],['width','largura'],['height','altura']])node.setAttribute(attribute,e[key]);
      node.setAttribute('rx',8);node.setAttribute('stroke',e.borda);
    }else{
      node.setAttribute('d',`M${e.x1} ${e.y1} L${e.x2} ${e.y2} m-5 -4 l5 4 -5 4`);
      node.setAttribute('fill','none');node.setAttribute('stroke',e.cor);node.setAttribute('stroke-width',1.5);
    }
    svg.appendChild(node);
  }
  $('#scenario-canvas').replaceChildren(svg);
  $('#scenario-page').textContent=`${f.grafico.id} · Página ${f.pagina+1} de ${f.grafico.paginas.length}`;
  $('#scenario-prev').disabled=f.pagina===0;$('#scenario-next').disabled=f.pagina===f.grafico.paginas.length-1;
  if(ajustar)f.zoom=Math.max(.1,Math.min(1,($('#scenario-canvas').clientWidth-28)/page.largura,
    ($('#scenario-canvas').clientHeight-28)/page.altura));
  aplicarZoomCenario();
}

function aplicarZoomCenario(){
  const f=ferramentaCenarios,svg=$('#scenario-canvas svg');if(!svg)return;
  svg.style.width=(f.grafico.paginas[0].largura*f.zoom)+'px';svg.style.height=(f.grafico.paginas[0].altura*f.zoom)+'px';
  $('#scenario-zoom').textContent=Math.round(f.zoom*100)+'%';
}

async function baixarCenarios(){
  const f=ferramentaCenarios,generation=f.geracao;if(f.ocupado||!f.selecionados.size)return;
  f.ocupado=true;$('#scenarios-download').disabled=true;$('#scenarios-status').textContent='Gerando PDF vetorial em paisagem…';
  try{
    const ids=[...f.selecionados],modalidades=Object.fromEntries(ids.filter(id=>f.modalidades[id]).map(id=>[id,f.modalidades[id]]));
    const blob=await consultarDocumentacao('api/v1/documentacao/cenarios/pdf',
      {cenario_ids:ids,modalidades,formato_pagina:'A3_PAISAGEM',versao_catalogo:f.catalogo.versao},true);
    if(generation!==f.geracao||!$('#scenarios-dialog').open)return;
    const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='fluxogramas-cenarios.pdf';
    document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
    $('#scenarios-status').textContent='PDF gerado. Dados fictícios; nenhuma operação bancária foi executada.';
  }catch(error){if(generation===f.geracao)erroCenarios(error);}
  finally{
    f.ocupado=false;
    if(generation===f.geracao)$('#scenarios-download').disabled=!f.selecionados.size;
    else if($('#scenarios-dialog').open&&f.catalogo)contarPaginas();
  }
}

$('#close-scenarios').onclick=()=>$('#scenarios-dialog').close();
$('#scenarios-dialog').addEventListener('close',()=>{
  ferramentaCenarios.geracao++;const focus=ferramentaCenarios.retorno;
  // Fechamento atrasado não reabre o menu nem rouba foco de outro popup.
  if(!$('dialog[open]')){$('.tools').setAttribute('open','');if(focus?.isConnected)focus.focus();}
});
$('#scenarios-retry').onclick=()=>ferramentaCenarios.catalogo?mostrarCenario(ferramentaCenarios.ativo):abrirCenarios();
$('#scenarios-download').onclick=baixarCenarios;
$('#scenario-product').onchange=event=>{ferramentaCenarios.modalidades[ferramentaCenarios.ativo]=event.target.value;mostrarCenario(ferramentaCenarios.ativo);};
$('#scenarios-list').addEventListener('click',event=>{const button=event.target.closest('[data-scenario-preview]');if(button)mostrarCenario(button.dataset.scenarioPreview);});
$('#scenarios-list').addEventListener('change',event=>{
  const input=event.target;if(!input.dataset.scenarioSelect)return;
  const f=ferramentaCenarios;input.checked?f.selecionados.add(input.dataset.scenarioSelect):f.selecionados.delete(input.dataset.scenarioSelect);
  $('#scenarios-all').checked=f.selecionados.size===f.catalogo.cenarios.length;contarPaginas();
});
$('#scenarios-all').onchange=event=>{
  const f=ferramentaCenarios;f.selecionados=new Set(event.target.checked?f.catalogo.cenarios.map(c=>c.id):[]);
  $$('[data-scenario-select]').forEach(input=>input.checked=event.target.checked);contarPaginas();
};
$('#scenario-prev').onclick=()=>{ferramentaCenarios.pagina--;desenharCenario();};
$('#scenario-next').onclick=()=>{ferramentaCenarios.pagina++;desenharCenario();};
$('#scenario-in').onclick=()=>{ferramentaCenarios.zoom=Math.min(3,ferramentaCenarios.zoom*1.25);aplicarZoomCenario();};
$('#scenario-out').onclick=()=>{ferramentaCenarios.zoom=Math.max(.1,ferramentaCenarios.zoom/1.25);aplicarZoomCenario();};
$('#scenario-fit').onclick=()=>desenharCenario(true);
// Área de prévia com scroll nativo e setas do teclado para deslocamento após ampliar.
$('#scenario-canvas').addEventListener('keydown',event=>{
  const movement={ArrowLeft:[-100,0],ArrowRight:[100,0],ArrowUp:[0,-100],ArrowDown:[0,100]}[event.key];
  if(movement){event.preventDefault();event.currentTarget.scrollBy(...movement);}
});
