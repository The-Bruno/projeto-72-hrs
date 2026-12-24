'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const assets=window.DEMO_ASSETS;
const labels={CONSIGNADO:'Consignado',EMPRESTIMO_CLT:'Empréstimo CLT',CREDITO_PESSOAL:'Crédito pessoal',ANTECIPACAO_CREDITO:'Antecipação de crédito',CREDITO_IMOBILIARIO:'Crédito imobiliário',FINANCIAMENTO_VEICULOS_BENS:'Financiamento de Veículos/Bens',SAQUE_FGTS:'Saque FGTS'};
const order=['ANTECIPACAO_CREDITO','CONSIGNADO','EMPRESTIMO_CLT','CREDITO_IMOBILIARIO','CREDITO_PESSOAL','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS'];
const state={session:null,account:'ACC-01',accounts:[],screen:'login',stack:[],lastBanestes:'login',preferences:null,consent:null,debts:null,product:'CREDITO_PESSOAL',simulation:null,query:null,pix:null,forms:null,notices:[],loanAmount:1000,loanMonths:12,pixContext:false,hiddenBalance:false,menuExpanded:false,history:[],historyKeys:new Set(),flow:true,flowMode:'LOCAL',localAction:'Abertura do simulador',flowResponse:null,events:[],activeCorrelation:null,busy:false,charts:[],auditCursor:0,auditRows:[],afterConsent:'debts',rules:null,revision:0};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(n??0);
const pct=n=>Number(n??0).toLocaleString('pt-BR',{maximumFractionDigits:2})+'%';
const uuid=()=>crypto.randomUUID();
const button=(action,text,css='primary',extra='')=>`<button class="${css}" data-action="${action}" ${extra}>${text}</button>`;
const account=()=>state.accounts.find(a=>a.conta_id===state.account)||{nome_ficticio:'Carlos Devedor',iniciais:'CD',perfil:'DEVEDOR',agencia_mascarada:'9**',conta_mascarada:'90****-0',saldo_brl:850};
const heading=title=>`<header class="phone-heading">${button('back','‹','', 'aria-label="Voltar"')}<h2>${esc(title)}</h2></header>`;
const page=(title,content)=>heading(title)+`<div class="phone-body">${content}</div>`;
const metric=(title,value,css='')=>`<div class="metric ${css}"><small>${esc(title)}</small><strong>${esc(value)}</strong></div>`;
const hint=text=>`<p class="hint">${esc(text)}</p>`;
const callout=(text,kind='')=>`<div class="callout ${kind}">${esc(text)}</div>`;

function toast(text,phone=false){const el=$(phone?'#phone-toast':'#global-toast');el.textContent=text;el.classList.add('visible');setTimeout(()=>el.classList.remove('visible'),5500);}
function highlight(value){const raw=esc(JSON.stringify(value,null,2));return raw.replace(/(&quot;(?:[^&]|&(?!quot;))*?&quot;)(\s*:)?|\b(-?\d+(?:\.\d+)?)\b|\b(true|false|null)\b/g,(match,string,key,number,bool)=>string?`<span class="${key?'json-key':'json-string'}">${string}</span>${key||''}`:number?`<span class="json-number">${number}</span>`:`<span class="json-bool">${bool}</span>`);}
let selectedHTTP=null,inspectionSnapshot=null,inspectorReturnFocus=null,documentationPromise=null;
function showHTTP(path,method,request,response,status,elapsed){
  selectedHTTP=JSON.parse(JSON.stringify({path,method,request,response,status,elapsed}));
  $('#endpoint-path').disabled=false;$$('[data-expand-json]').forEach(b=>b.disabled=false);
  $('#method').textContent=method;$('#endpoint-path').textContent=path;$('#http-status').textContent=`${status} ${status<400?'OK':'NEGADO'}`;$('#http-status').classList.toggle('error',status>=400);$('#duration').textContent=`${Math.round(elapsed)} ms`;
  $('#request-json').innerHTML=highlight(request||{});$('#response-json').innerHTML=highlight(response);
  const external=response.meta?.origem_api?.startsWith('EXTERNA');$('#origin').textContent=external?`API EXTERNA · ${response.meta.origem_api.replace('EXTERNA_','').replaceAll('_',' ')}`:'API INTERNA';$('#origin').classList.toggle('external',!!external);
  $('#stack-audit').textContent=response.auditoria?.registrada?`✓ ${response.auditoria.evidencia_id.slice(0,8)} · até ${response.auditoria.retencao_ate.slice(0,10)}`:'Sem evidência nesta chamada técnica';
  $('#stack-audit').classList.toggle('recorded',!!response.auditoria?.registrada);
  $('#http-status').classList.toggle('success',status>=200&&status<400);
  $('#stack-data').textContent=response.arquitetura_dados?.aplicavel?(response.arquitetura_dados.completude==='COMPLETA'?`✓ Gold · ${response.arquitetura_dados.silver.contratos_atuais_unicos} contratos únicos`:'⚠ Consolidação indisponível'):(response.motor_decisao?.aplicavel?`${response.motor_decisao.resultado} · ${response.motor_decisao.flag_vulnerabilidade||'Governança'}`:'Bronze → Silver → Gold');
  $('#stack-external').textContent=response.chamadas_externas?.length?`✓ ${response.chamadas_externas.length} chamadas correlacionadas`:(external?'✓ '+response.meta.origem_api.replace('EXTERNA_',''):'Open Finance · SCR · Sicoob');
  $('#correlation').textContent=`Correlation-ID: ${response.meta?.correlation_id||'—'}`;
  $('#retention').textContent=response.auditoria?.registrada?'◷ Retenção de 5 anos':'Chamada técnica';
}
function remember(item){const key=[item.response.meta?.correlation_id,item.path,item.method].join('|');if(state.historyKeys.has(key))return;state.historyKeys.add(key);state.history.unshift(item);state.history=state.history.slice(0,200);$('#history-count').textContent=`${state.history.length} chamadas`;$('#history-list').innerHTML=state.history.map((h,i)=>`<li><button data-history="${i}">${h.status} · ${esc(h.method)} ${esc(h.path)} ${h.response.meta?.origem_api?.startsWith('EXTERNA')?'↗ EXTERNA':''}</button></li>`).join('');}

// A visualização captura a chamada selecionada e nunca reexecuta sua operação.
function closeInspector(){if($('#inspector-dialog').open)$('#inspector-dialog').close();}
function beginInspection(kind,opener){
  if(!selectedHTTP)return null;
  if($('#tool-dialog').open)$('#tool-dialog').close();
  closeInspector();
  inspectorReturnFocus=opener||document.activeElement;
  const snapshot=JSON.parse(JSON.stringify(selectedHTTP));inspectionSnapshot=snapshot;
  const dialog=$('#inspector-dialog');dialog.dataset.kind=kind;
  $('#inspector-title').textContent=kind==='documentation'?'Documentação da API':`${kind==='request'?'Request':'Response'} completo`;
  const meta=snapshot.response?.meta||{};
  $('#inspector-context').textContent=`${snapshot.method} ${snapshot.path} · HTTP ${snapshot.status} · ${meta.origem_api||'Origem não informada'} · Correlação ${meta.correlation_id||'não informada'}`;
  $('#inspector-content').textContent='Carregando documentação…';
  dialog.showModal();$('#close-inspector').focus();
  return snapshot;
}
function openJSON(kind,opener){
  const snapshot=beginInspection(kind,opener);if(!snapshot)return;
  const noBody=kind==='request'&&(snapshot.request===null||snapshot.request===undefined);
  $('#inspector-content').innerHTML=(noBody?'<p class="inspector-note">Esta chamada não enviou corpo JSON. Parâmetros de consulta permanecem no endpoint acima.</p>':'')+`<pre class="inspector-json" tabindex="0">${highlight(noBody?null:snapshot[kind])}</pre>`;
}
async function loadDocumentation(){
  if(!documentationPromise)documentationPromise=(async()=>{
    const controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),10000);
    try{const response=await fetch(new URL('openapi.json',new URL('.',location.href)),{signal:controller.signal,cache:'no-store'});
      if(!response.ok)throw new Error('Schema indisponível');
      const schema=await response.json();if(!schema.paths)throw new Error('Schema inválido');return schema;
    }finally{clearTimeout(timeout);}
  })().catch(error=>{documentationPromise=null;throw error;});
  return documentationPromise;
}
function findDocumentedOperation(schema,path,method){
  const pathname=new URL(path,location.origin).pathname;
  const candidates=Object.keys(schema.paths||{}).sort((a,b)=>{
    const dynamic=p=>p.split('/').filter(s=>/^\{[^}]+\}$/.test(s)).length;
    return dynamic(a)-dynamic(b)||b.length-a.length;
  });
  for(const template of candidates){
    const actual=pathname.split('/'),parts=template.split('/');
    if(parts.length!==actual.length)continue;
    if(!parts.every((part,i)=>/^\{[^}]+\}$/.test(part)?actual[i].length>0:part===actual[i]))continue;
    const item=schema.paths[template],operation=item[method.toLowerCase()];
    if(operation)return {template,operation,parameters:[...(item.parameters||[]),...(operation.parameters||[])]};
  }
  return null;
}
function schemaHTML(input,document,seen=[],depth=0){
  if(!input||typeof input!=='object')return '<p>Schema não informado.</p>';
  if(depth>24)return '<p>Estrutura aninhada: consulte a definição completa no OpenAPI.</p>';
  let schema=input;
  if(schema.$ref){
    const prefix='#/components/schemas/';
    if(!schema.$ref.startsWith(prefix))return '<p>Referência externa não carregada.</p>';
    const name=schema.$ref.slice(prefix.length).replace(/~1/g,'/').replace(/~0/g,'~');
    if(seen.includes(name))return `<p>Referência recursiva: <code>${esc(name)}</code></p>`;
    const definitions=document.components?.schemas||{};
    if(!Object.hasOwn(definitions,name))return `<p>Definição indisponível: ${esc(name)}</p>`;
    return schemaHTML({...definitions[name],...Object.fromEntries(Object.entries(schema).filter(([key])=>key!=='$ref'))},document,[...seen,name],depth+1);
  }
  const restrictions=['enum','format','pattern','minimum','maximum','exclusiveMinimum','exclusiveMaximum','multipleOf','minLength','maxLength','minItems','maxItems','default','nullable','additionalProperties'];
  let result=`<p class="schema-type"><strong>${esc(schema.type||'objeto / composição')}</strong>${schema.title?' · '+esc(schema.title):''}</p>`;
  if(schema.description)result+=`<p>${esc(schema.description)}</p>`;
  result+=restrictions.filter(key=>schema[key]!==undefined&&typeof schema[key]!=='object').map(key=>`<span class="schema-constraint">${esc(key)}: ${esc(JSON.stringify(schema[key]))}</span>`).join('');
  if(schema.enum)result+=`<p>Valores aceitos: <code>${esc(JSON.stringify(schema.enum))}</code></p>`;
  for(const composition of ['allOf','anyOf','oneOf'])if(schema[composition])result+=`<div class="schema-nesting"><strong>${composition}</strong>${schema[composition].map(value=>schemaHTML(value,document,seen,depth+1)).join('')}</div>`;
  for(const [name,value] of Object.entries(schema.properties||{}))result+=`<details class="schema-field" ${depth<2?'open':''}><summary><code>${esc(name)}</code> <small>${schema.required?.includes(name)?'obrigatório':'opcional'}</small></summary>${schemaHTML(value,document,seen,depth+1)}</details>`;
  if(schema.items)result+=`<details class="schema-field"><summary>Itens da lista</summary>${schemaHTML(schema.items,document,seen,depth+1)}</details>`;
  if(schema.additionalProperties&&typeof schema.additionalProperties==='object')result+=`<details class="schema-field"><summary>Valores do mapa</summary>${schemaHTML(schema.additionalProperties,document,seen,depth+1)}</details>`;
  return result;
}
function mediaHTML(content,schema){return Object.entries(content||{}).map(([type,media])=>`<h4>${esc(type)}</h4>${schemaHTML(media.schema,schema)}`).join('')||'<p>Sem corpo documentado.</p>';}
async function openEndpointDocumentation(opener,retrySnapshot=null){
  const snapshot=retrySnapshot||beginInspection('documentation',opener);if(!snapshot)return;
  $('#inspector-content').textContent='Carregando documentação…';
  try{
    const schema=await loadDocumentation();
    if(inspectionSnapshot!==snapshot||!$('#inspector-dialog').open)return;
    const found=findDocumentedOperation(schema,snapshot.path,snapshot.method);
    if(!found)throw new Error('Operação não encontrada');
    const {template,operation,parameters}=found,metadata=operation['x-demo']||{};
    const swagger=new URL('docs',new URL('.',location.href));
    swagger.hash=`/${encodeURIComponent(operation.tags?.[0]||'default')}/${encodeURIComponent(operation.operationId)}`;
    const decisions={motor_decisao:snapshot.response?.motor_decisao||{aplicavel:false},arquitetura_dados:snapshot.response?.arquitetura_dados||{aplicavel:false},auditoria:snapshot.response?.auditoria||{aplicavel:false}};
    $('#inspector-title').textContent=operation.summary||'Documentação da API';
    $('#inspector-content').innerHTML=`<section class="api-doc-intro"><p><strong>${esc(snapshot.method)} ${esc(template)}</strong></p><p>${esc(metadata.origem_api||snapshot.response?.meta?.origem_api||'Simulação')}</p><p class="doc-description">${esc(operation.description||'Finalidade não informada.')}</p><a href="${esc(swagger.href)}" target="_blank" rel="noopener">Abrir no OpenAPI ↗</a></section><section class="api-doc-section"><h3>Parâmetros</h3>${parameters.length?parameters.map(p=>`<details class="schema-field"><summary><code>${esc(p.name)}</code> · ${esc(p.in)} · ${p.required?'obrigatório':'opcional'}</summary><p>${esc(p.description||'')}</p>${schemaHTML(p.schema,schema)}</details>`).join(''):'<p>Sem parâmetros documentados.</p>'}</section><section class="api-doc-section"><h3>Request esperado</h3>${operation.requestBody?`<p>Corpo ${operation.requestBody.required?'obrigatório':'opcional'}</p>${mediaHTML(operation.requestBody.content,schema)}`:'<p>Esta operação não espera corpo JSON.</p>'}</section><section class="api-doc-section"><h3>Respostas e status HTTP</h3>${Object.entries(operation.responses||{}).map(([status,r])=>`<details class="schema-field"><summary>HTTP ${esc(status)} · ${esc(r.description||'')}</summary>${mediaHTML(r.content,schema)}</details>`).join('')}</section><section class="api-doc-section"><h3>Regras aplicáveis</h3><p>Regras do protótipo com dados fictícios. Consulte a versão capturada no resultado desta chamada.</p>${(metadata.regras_aplicaveis||[]).map(rule=>`<article class="documented-rule"><strong>${esc(rule.chave)}</strong><p>${esc(rule.descricao)}</p><small>${esc(rule.referencia)}</small></article>`).join('')||'<p>Nenhum nó de decisão de crédito é aplicável a esta consulta técnica.</p>'}<p>${esc(metadata.auditoria||'Consulte a auditoria retornada pela chamada.')}</p>${metadata.etapas_dados?.length?`<h4>Etapas dos dados</h4><ul>${metadata.etapas_dados.map(s=>`<li>${esc(s)}</li>`).join('')}</ul>`:''}</section><section class="api-doc-section"><h3>Resultado desta chamada</h3><p>Snapshot da resposta selecionada, inclusive versões e motivos retornados. Não houve nova avaliação.</p><pre class="inspector-json" tabindex="0">${highlight(decisions)}</pre></section>`;
  }catch(error){
    if(inspectionSnapshot!==snapshot||!$('#inspector-dialog').open)return;
    $('#inspector-title').textContent='Documentação indisponível';
    $('#inspector-content').innerHTML='<p role="status">Não foi possível carregar ou localizar o contrato desta operação.</p><button class="secondary" data-retry-doc>Tentar novamente</button><p><a href="docs" target="_blank" rel="noopener">Abrir documentação geral OpenAPI ↗</a></p>';
  }
}
const screenTitles={login:'Login Banestes',desktop:'Área de Trabalho',accounts:'Seleção de conta',preferences:'Preferências de Ofertas',preferenceConfirmation:'Confirmação de preferências',home:'Home Banestes',menu:'Menu Banestes',loans:'Empréstimos',openFinance:'Consentimento Open Finance',debts:'Painel de Dívidas',credit:'Operação de crédito',simulation:'Simulação de crédito',denied:'Operação negada',success:'Operação concluída',contracts:'Contratos',installments:'Parcelas',pix:'Pix',recipient:'Destinatário Pix',payment:'Forma de pagamento',pixConfirm:'Confirmação Pix',notifications:'Notificações',sicoob:'Banco Sicoob'};
// CHG-04: logical observations and visual timing are independent of business HTTP.
const FLOW_STEP_DELAY_MS=120;
const flowMotion=matchMedia('(prefers-reduced-motion: reduce)');
let flowGeneration=0,flowContext=null,presenterRevision=0;
const flowPresentation={items:new Map(),order:[],timer:null,lastReveal:null};
const flowStatusLabels={PASSOU:'Concluído',ALERTA:'Alerta',BLOQUEADO:'Bloqueado',EM_ANDAMENTO:'Em andamento'};
const flowTitles={INTERNA:'API Interna Banestes',EXTERNA_BANCO_SICOOB:'Banco Sicoob · API Externa',EXTERNA_OPEN_FINANCE:'Open Finance · API Externa',EXTERNA_SCR:'SCR · API Externa',BRONZE:'Data Lake · Bronze',SILVER:'ETL · Silver',GOLD:'Camada Semântica · Gold',N1_GOVERNANCA:'Nó 1 · Governança / Opt-in',N2_VULNERABILIDADE:'Nó 2 · Vulnerabilidade',N3_FIT:'Nó 3 · Adequação PF',PRO_FORMA:'Avaliação prospectiva',AUDITORIA:'Auditoria · 5 anos'};
function cancelFlowTimer(){clearTimeout(flowPresentation.timer);flowPresentation.timer=null;}
function setFlow(value){
  state.flow=value;$('#flow').hidden=!value;$('.workspace').classList.toggle('with-flow',value);
  if(value&&flowContext)paintFlow();else cancelFlowTimer();
}
function beginFlow(mode,{action='',path='',correlation=null,response=null,historical=false}={}){
  cancelFlowTimer();
  flowContext={id:++flowGeneration,mode,action,path,correlation,historical,session:state.session,account:state.account,traceUnavailable:false,failure:null};
  state.flowMode=mode;state.localAction=action;state.activeCorrelation=correlation;state.events=[];state.flowResponse=response;
  flowPresentation.items.clear();flowPresentation.order=[];flowPresentation.lastReveal=null;
  $('#flow-blocks').replaceChildren();setFlow(true);
  return flowContext.id;
}
function localFlow(action){beginFlow('LOCAL',{action});}
function flowCurrent(id,correlation){return flowContext?.id===id&&flowContext.mode==='HTTP'&&state.activeCorrelation===correlation;}
function flowClass(status){return {PASSOU:'active',ALERTA:'alert',BLOQUEADO:'blocked',EM_ANDAMENTO:'pending'}[status]||'';}
function flowSymbol(status){
  const path={PASSOU:'<path d="m3 8 3 3 7-7"/>',BLOQUEADO:'<path d="m4 4 8 8m0-8-8 8"/>',ALERTA:'<path d="M8 3v6m0 3v.1"/>',EM_ANDAMENTO:'<circle cx="8" cy="8" r="5"/><path d="M8 5v3l2 1"/>'}[status]||'';
  return `<svg viewBox="0 0 16 16">${path}</svg>`;
}
function flowBlock(title,description,status){return `<div class="flow-block ${flowClass(status)}" data-status="${esc(status)}"><span class="flow-dot" aria-hidden="true">${flowSymbol(status)}</span><strong class="flow-label">${esc(title)}</strong><span class="sr-only flow-status">${esc(flowStatusLabels[status]||status)}. </span><small class="flow-description">${esc(description)}</small></div>`;}
function updateFlowElement(item){
  const el=item.element,data=item.data;if(!el)return;
  if(el.dataset.status!==data.status){
    el.classList.remove('active','alert','blocked','pending');el.classList.add(flowClass(data.status));
    el.dataset.status=data.status;el.querySelector('.flow-dot').innerHTML=flowSymbol(data.status);
  }
  el.querySelector('.flow-label').textContent=data.title;
  el.querySelector('.flow-status').textContent=(flowStatusLabels[data.status]||data.status)+'. ';
  el.querySelector('.flow-description').textContent=data.description;
}
function revealFlowItem(item,animate){
  const holder=document.createElement('div');holder.innerHTML=flowBlock(item.data.title,item.data.description,item.data.status);
  item.element=holder.firstElementChild;item.element.dataset.step=item.data.key;
  if(animate)item.element.classList.add('entering');
  const index=flowPresentation.order.indexOf(item.data.key);
  const next=flowPresentation.order.slice(index+1).map(key=>flowPresentation.items.get(key)?.element).find(Boolean);
  $('#flow-blocks').insertBefore(item.element,next||null);
  flowPresentation.lastReveal=performance.now();
}
function scheduleFlow(){
  if(!state.flow||!flowContext)return;
  const pending=()=>flowPresentation.order.map(key=>flowPresentation.items.get(key)).filter(item=>item&&!item.element);
  if(flowMotion.matches){cancelFlowTimer();pending().forEach(item=>revealFlowItem(item,false));return;}
  if(flowPresentation.timer!==null||!pending().length)return;
  if(flowPresentation.lastReveal===null){revealFlowItem(pending()[0],true);}
  if(!pending().length)return;
  const generation=flowContext.id;
  const delay=Math.max(0,flowPresentation.lastReveal+FLOW_STEP_DELAY_MS-performance.now());
  flowPresentation.timer=setTimeout(()=>{
    flowPresentation.timer=null;
    if(flowContext?.id!==generation||!state.flow)return;
    const item=pending()[0];if(item)revealFlowItem(item,true);
    scheduleFlow();
  },delay);
}
function reconcileFlow(model){
  const wanted=new Set(model.map(item=>item.key));
  for(const [key,item] of flowPresentation.items)if(!wanted.has(key)){item.element?.remove();flowPresentation.items.delete(key);}
  flowPresentation.order=model.map(item=>item.key);
  for(const data of model){
    const item=flowPresentation.items.get(data.key)||{element:null};
    item.data=data;flowPresentation.items.set(data.key,item);updateFlowElement(item);
  }
  scheduleFlow();
}
function originForPath(path){
  if(!path.replace(/^\//,'').startsWith('external/'))return 'INTERNA';
  if(path.includes('/open-finance/'))return 'EXTERNA_OPEN_FINANCE';
  if(path.includes('/scr/'))return 'EXTERNA_SCR';
  return 'EXTERNA_BANCO_SICOOB';
}
function projectHTTPFlow(){
  const context=flowContext,rootOrigin=state.flowResponse?.meta?.origem_api||originForPath(context.path);
  const events=state.events.filter(e=>e.correlation_id===context.correlation&&(rootOrigin==='INTERNA'||e.origem_api===rootOrigin)).sort((a,b)=>a.sequencia-b.sequencia);
  const rootEvent=events.filter(e=>e.etapa==='HTTP'&&e.detalhes?.endpoint===context.path.split('?')[0]&&e.origem_api===rootOrigin).at(-1);
  const response=state.flowResponse||rootEvent?.detalhes?.response;
  const cards=new Map(),end=(events.at(-1)?.sequencia||0)+1;
  const add=(key,title,description,status,sequence)=>{
    if(!flowStatusLabels[status])return;
    const previous=cards.get(key);
    cards.set(key,{key,title,description,status,sequence:previous?Math.min(previous.sequence,sequence):sequence});
  };
  add('APP','App bancário',context.historical?'Chamada selecionada no histórico.':'Ação enviada pelo simulador.','PASSOU',-2);
  add('API:'+rootOrigin,flowTitles[rootOrigin]||'API Externa',context.failure||`${context.path} · ${response?'Resposta recebida':'Em andamento'}`,context.failure?'BLOQUEADO':response?(response.erro?'BLOQUEADO':'PASSOU'):'EM_ANDAMENTO',-1);
  for(const event of events){
    const d=event.detalhes||{},sequence=Number(event.sequencia);
    if(event.etapa==='API_INTERNA'||event.etapa==='API_EXTERNA'){
      const origin=event.origem_api;
      if(!cards.has('API:'+origin))add('API:'+origin,flowTitles[origin]||'API Externa',`${d.endpoint||''} · Em andamento`,'EM_ANDAMENTO',sequence);
    }else if(event.etapa==='HTTP'){
      const origin=event.origem_api,status=Number(d.status_http);
      add('API:'+origin,flowTitles[origin]||'API Externa',`${d.metodo||'GET'} ${d.endpoint||''} · HTTP ${status}`,status>=400?'BLOQUEADO':'PASSOU',sequence);
    }else if(['BRONZE','SILVER','GOLD'].includes(event.etapa)){
      add(event.etapa,flowTitles[event.etapa],event.estado==='FALHOU'?'Falha registrada nesta etapa.':({BRONZE:'Ingestão das fontes executada.',SILVER:'Normalização e deduplicação executadas.',GOLD:'Métricas consolidadas publicadas.'}[event.etapa]),event.estado==='FALHOU'?'BLOQUEADO':event.estado==='INICIADO'?'EM_ANDAMENTO':'PASSOU',sequence);
    }else if(event.etapa==='AUDITORIA'&&d.evidencia_id){
      add('AUDITORIA',flowTitles.AUDITORIA,'Evidência registrada · '+d.evidencia_id.slice(0,8),'PASSOU',sequence);
    }else if(flowTitles[event.etapa]&&flowStatusLabels[d.status]){
      add(event.etapa,flowTitles[event.etapa],d.motivo||flowStatusLabels[d.status],d.status,sequence);
    }
  }
  // Explicit response results are a fallback, never proof of a new pipeline run.
  for(const [index,call] of (response?.chamadas_externas||[]).entries()){
    const origin=call.origem_api,status=Number(call.status_http);
    if(origin&&Number.isFinite(status))add('API:'+origin,flowTitles[origin]||'API Externa',`${call.metodo} ${call.endpoint} · HTTP ${status}`,status>=400?'BLOQUEADO':'PASSOU',cards.get('API:'+origin)?.sequence??end+(index+1)/100);
  }
  for(const node of [...(response?.motor_decisao?.trilha_arvore||[])].sort((a,b)=>a.ordem-b.ordem)){
    if(flowStatusLabels[node.status])add(node.no,flowTitles[node.no]||node.nome,node.motivo||flowStatusLabels[node.status],node.status,cards.get(node.no)?.sequence??end+1+(node.ordem||0)/100);
  }
  if(response?.auditoria?.registrada)add('AUDITORIA',flowTitles.AUDITORIA,`Evidência ${response.auditoria.evidencia_id.slice(0,8)} · guarda de 5 anos`,'PASSOU',cards.get('AUDITORIA')?.sequence??end+2);
  return [...cards.values()].sort((a,b)=>a.sequence-b.sequence);
}
function paintLocalFlow(){
  reconcileFlow([
    {key:'APP',title:'App bancário',description:'Interação na interface do simulador.',status:'PASSOU'},
    {key:'LOCAL',title:'Ação local',description:state.localAction||'Abertura do simulador',status:'PASSOU'},
    {key:'INTERFACE',title:'Interface atualizada',description:screenTitles[state.screen]||'Simulador',status:'PASSOU'}
  ]);
  $('#flow-context-title').textContent='Interação local';$('#flow-correlation').textContent='sem requisição HTTP';
}
function paintFlow(response=null){
  if(!flowContext){localFlow('Abertura do simulador');return;}
  if(state.flowMode==='LOCAL'){paintLocalFlow();return;}
  if(response&&response.meta?.correlation_id!==state.activeCorrelation)return;
  if(response)state.flowResponse=response;
  reconcileFlow(projectHTTPFlow());
  $('#flow-context-title').textContent=flowContext.historical?'Chamada do histórico':'Interação via API';
  $('#flow-correlation').textContent=`Correlation-ID: ${state.activeCorrelation}${flowContext.traceUnavailable?' · Rastro indisponível; somente etapas comprovadas.':''}`;
}
flowMotion.addEventListener('change',()=>{if(flowContext)paintFlow();});
async function readEvents(correlation,generation=flowContext?.id){
  if(!state.session||!flowCurrent(generation,correlation))return;
  const context=flowContext;
  try{
    const response=await fetch(new URL(`api/v1/observabilidade/eventos?correlation_id=${correlation}&limite=500`,new URL('.',location.href)),{headers:{'X-Demo-Session-ID':context.session||state.session,'X-Conta-ID':context.account}});
    if(!response.ok)throw new Error('Trace indisponível');
    const body=await response.json();if(!Array.isArray(body.dados?.itens))throw new Error('Trace inválido');
    if(!flowCurrent(generation,correlation))return;
    const merged=new Map(state.events.map(e=>[e.evento_id,e]));
    for(const event of body.dados.itens)if(event.correlation_id===correlation)merged.set(event.evento_id,event);
    state.events=[...merged.values()].sort((a,b)=>a.sequencia-b.sequencia);context.traceUnavailable=false;
    for(const event of state.events){const d=event.detalhes;if(event.etapa==='HTTP'&&d?.response)remember({path:d.endpoint,method:d.metodo,request:d.request,response:d.response,status:d.status_http,elapsed:d.response.meta.duracao_ms});}
    paintFlow();
  }catch(error){if(flowCurrent(generation,correlation)){context.traceUnavailable=true;paintFlow();}console.debug('Trace indisponível',error);}
}
async function api(path,method='GET',body=null,key=null,technical=false){
  const correlation=uuid(),headers={'X-Correlation-ID':correlation,'X-Conta-ID':state.account};if(state.session)headers['X-Demo-Session-ID']=state.session;if(body!==null)headers['Content-Type']='application/json';if(key)headers['Idempotency-Key']=key;
  const generation=technical?null:beginFlow('HTTP',{path:'/'+path.replace(/^\//,''),correlation});
  const timer=technical?null:setInterval(()=>readEvents(correlation,generation),250);
  const started=performance.now();
  try{
    const response=await fetch(new URL(path.replace(/^\//,''),new URL('.',location.href)),{method,headers,body:body===null?undefined:JSON.stringify(body)});
    const document=await response.json(),elapsed=performance.now()-started;
    if(!technical){
      remember({path:'/'+path.replace(/^\//,''),method,request:body,response:document,status:response.status,elapsed});
      if(flowCurrent(generation,correlation)){
        showHTTP('/'+path.replace(/^\//,''),method,body,document,response.status,elapsed);paintFlow(document);
        await readEvents(correlation,generation);
      }
    }
    return {ok:response.ok,body:document,data:document.dados,status:response.status};
  }catch(error){
    if(!technical&&flowCurrent(generation,correlation)){flowContext.failure='Falha de rede; sem resposta HTTP.';paintFlow();}
    toast('Não foi possível acessar o simulador. Verifique se o servidor está ativo.');throw error;
  }finally{clearInterval(timer);}
}

function go(scene,push=true){if(push&&state.screen!==scene)state.stack.push(state.screen);state.screen=scene;render();}
function back(){if(state.screen==='login'){state.stack=[];go('desktop',false);}else go(state.stack.pop()||'login',false);}
function render(){for(const chart of state.charts)chart.destroy();state.charts=[];if(!['desktop','sicoob'].includes(state.screen))state.lastBanestes=state.screen;$('#phone').classList.toggle('dark',['login','desktop','sicoob'].includes(state.screen));$('#screen').innerHTML=screens[state.screen]();$('#screen').scrollTop=0;requestAnimationFrame(()=>{if(state.screen==='debts')drawCharts();});if(state.flowMode==='LOCAL')paintFlow();}
const screens={
  login(){const a=account();return `<section class="login-screen" style="background-image:url('${assets.login}')"><div class="login-top"><img src="${assets.logo}" alt="Banestes"><button data-action="illustrative" aria-label="Menu de acesso">☰</button></div><div class="login-card"><div class="avatar">${esc(a.iniciais)}</div><div class="login-details"><strong>Olá, ${esc(a.nome_ficticio)}</strong><small>Ag: ${esc(a.agencia_mascarada)}<br>Conta: ${esc(a.conta_mascarada)}</small></div><div class="login-actions">${button('enter','Entrar','')}${button('accounts','Trocar','')}</div></div><div class="login-footer"><button data-action="accounts"><b>⇄</b>Alterar conta</button><button data-action="login-pix"><b>◇</b>Pix</button><button data-action="illustrative"><b>♙</b>BToken</button></div></section>`;},
  desktop(){const now=new Date();return `<section class="desktop-screen" style="background-image:url('${assets.desktop}')"><div class="desktop-clock">${now.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'})}</div><div class="desktop-date">${esc(now.toLocaleDateString('pt-BR',{weekday:'long',day:'numeric',month:'long'}))}</div><div class="desktop-apps"><button data-action="banestes"><img src="${assets.banestes}" alt="">Banestes</button><button data-action="sicoob"><img src="${assets.sicoob}" alt="">Banco Sicoob</button></div></section>`;},
  accounts(){return page('Alterar conta',`<h3>Escolha sua conta</h3>${state.accounts.map(a=>`<button class="account-option" data-account="${a.conta_id}"><span class="avatar">${esc(a.iniciais)}</span><span><strong>${esc(a.nome_ficticio)}</strong><small>${esc(a.perfil.replaceAll('_',' '))} · ${a.conta_id}</small></span></button>`).join('')}${hint('Todas as contas, valores e operações desta apresentação são fictícios.')}`);},
  preferences(){const p=state.preferences;return page('Preferências de Ofertas',`<h3>Você escolhe o que quer receber.</h3><p>Em atendimento às Resoluções BCB 602 e 603, escolha as modalidades sobre as quais deseja receber ofertas. Você pode recusar todas e alterar depois.</p><form data-form="preferences">${Object.entries(labels).map(([key,label])=>`<label class="check"><input type="checkbox" name="${key}" ${p?.modalidades[key]?'checked':''}>${esc(label)}</label>`).join('')}<hr class="divider"><label class="check"><input type="checkbox" name="pix" ${p?.ofertas_credito_pix?'checked':''}>Quero receber ofertas de crédito no Pix.</label>${hint('Crédito no Pix também depende da modalidade Crédito pessoal autorizada e da avaliação de capacidade. Demonstração: carência de referência de 24h abreviada para 0h.')}${button('','Salvar minhas escolhas','primary','type="submit"')}</form>`);},
  preferenceConfirmation(){return page('Preferências salvas',`<div class="result-icon">✓</div><h3 class="center">Suas escolhas estão salvas.</h3><p>Para alterar a qualquer momento, acesse:</p>${callout('Menu → Novidades → Preferências de Ofertas')}${button('home','Ir para o início')}`);},
  home(){const a=account();return `<section class="home-screen"><header class="home-top"><div class="avatar">${esc(a.iniciais)}</div><div class="identity"><strong>${esc(a.nome_ficticio)}</strong><small>Ag 900 · Conta ${esc(a.conta_mascarada)}</small></div><button data-action="notifications" aria-label="Notificações">♧${state.notices.filter(n=>!n.lida_em).length?'•':''}</button><button data-action="logout" aria-label="Sair">⇥</button></header><div class="balance"><small>Conta corrente</small><div><strong>${state.hiddenBalance?'R$ •••••':money(a.saldo_brl)}</strong><button data-action="eye" aria-label="Ocultar ou exibir saldo">◉</button></div></div><nav class="quick-actions"><button data-action="pix"><i aria-hidden="true">◇</i>Pix</button><button data-action="illustrative"><i>⇄</i>Transferir</button><button data-action="illustrative"><i>▤</i>Pagar</button><button data-action="illustrative"><i>▯</i>Recarga de celular</button></nav><button class="debt-banner" data-action="debts"><small>SEU BEM-ESTAR FINANCEIRO</small><strong>Painel de Dívidas</strong><span>Conheça suas dívidas e planeje seus próximos passos.</span><b>↗</b></button><section class="favorites"><h3>Transações favoritas</h3>${[['Loja Horizonte Demo','R$ 35,00'],['Alex Exemplo','R$ 20,00'],['Reserva Demo','R$ 150,00']].map(([name,value])=>`<div class="favorite"><span>◇</span><div><strong>${name}</strong><small>${value} · Dados fictícios</small></div></div>`).join('')}</section><button class="fab" data-action="menu" aria-label="Menu">☰</button></section>`;},
  menu(){const novelty=[['illustrative','◎','Conta Global Banestes'],['debts','▥','Painel de Dívidas (Res. 601)'],['preferences','☷','Preferências de Ofertas (602/603)']];return heading('Menu')+`<div class="menu-body"><div class="menu-search"><div class="avatar">${esc(account().iniciais)}</div><input class="search" id="menu-search" aria-label="Buscar no menu" placeholder="O que está buscando?"></div><section class="menu-section"><h3>Novidades</h3>${novelty.map(([act,icon,label])=>`<button class="menu-row" data-action="${act}"><i>${icon}</i><span>${label}</span><small class="badge-new">Novo</small><b>›</b></button>`).join('')}</section>${['Pagamentos','Extratos','Cartões','Empréstimos','Investimentos','Seguros','Praticidade e vantagens'].map(title=>`<button class="menu-row menu-category" data-action="${title==='Empréstimos'?'expand-loans':'illustrative'}" ${title==='Empréstimos'?`aria-label="Empréstimos" aria-expanded="${state.menuExpanded}"`:''}><span>${title}</span><b>${title==='Empréstimos'&&state.menuExpanded?'⌃':'⌄'}</b></button>${title==='Empréstimos'&&state.menuExpanded?loanRows():''}`).join('')}</div>`;},
  loans(){return page('Empréstimos',`<h3>Como podemos ajudar?</h3>${loanRows()}${button('contracts','Minhas operações e parcelas','secondary')}${hint('Taxas e elegibilidade fictícias. Cada simulação avalia sua situação atual e futura.')}`);},
  openFinance(){return page('Painel de Dívidas',`<h3>Suas dívidas, em um só lugar.</h3><p>Com sua autorização, vamos conectar as fontes simuladas Open Finance e SCR e reunir suas operações com as do Banestes.</p>${callout('Usaremos os dados para mostrar dívidas, parcelas e capacidade de pagamento. Você pode revogar a autorização no próprio Painel.')}${hint('Somente fontes locais e dados fictícios. A consulta SCR nesta demonstração não representa uma autorização jurídica de acesso real.')}${button('authorize-of','Autorizar e continuar')}${button('refuse-of','Agora não','secondary')}`);},
  debts(){const d=state.debts;if(!d)return page('Painel de Dívidas','<p>Consultando suas dívidas…</p>');return page('Painel de Dívidas',`<span class="flag ${d.flag_vulnerabilidade_semantica}">Vulnerabilidade ${d.flag_vulnerabilidade_semantica}</span><div class="metric-grid">${metric('Dívida total consolidada',money(d.divida_total_consolidada_brl),'wide')}${metric('Parcelas por mês',money(d.parcela_mensal_consolidada_brl))}${metric('Renda comprometida',pct(d.indice_comprometimento_renda_pct))}${metric('Exposição externa',pct(d.exposicao_externa_pct))}${metric('Parcela segura disponível',money(d.margem_segura_disponivel_brl))}</div>${d.flag_vulnerabilidade_semantica==='ALTA'?callout('Sua situação precisa de atenção. Novos créditos estão indisponíveis na política desta demonstração. Consulte opções de orientação e reorganização.','warning'):''}<div class="chart-card"><h4>Evolução mensal das dívidas</h4><canvas id="evolution-chart" aria-label="Evolução das dívidas" role="img"></canvas><div id="evolution-fallback"></div>${hint('Histórico fictício · linha tracejada indica projeção.')}<details><summary class="hint">Ver valores mensais</summary>${d.evolucao_mensal.map(r=>`<p>${esc(r.competencia)} · ${esc(r.tipo)}: ${money(r.divida_total_brl)}</p>`).join('')}</details></div><div class="chart-card"><h4>Por instituição</h4><canvas id="institution-chart" aria-label="Dívida por instituição" role="img"></canvas><div id="institution-fallback"></div>${d.por_instituicao.map(r=>`<p>${esc(r.nome)} · ${money(r.divida_total_brl)} (${pct(r.participacao_pct)})</p>`).join('')}</div><h3>Contratos consolidados</h3>${d.contratos.map(c=>`<article class="contract-item"><strong>${esc(c.instituicao_nome)}</strong><small>${esc(labels[c.modalidade])} · ${money(c.saldo_devedor_brl)}</small><small>Parcela ${money(c.parcela_mensal_brl)} · ${esc(c.fontes.join(' + '))}</small><button data-installments="${c.contrato_id}">Visualizar parcelas ›</button></article>`).join('')}${hint('Atualizado em '+new Date(d.atualizado_em).toLocaleString('pt-BR'))}${button('loans','Simular uma operação','secondary')}${button('revoke-of','Revogar conexão de fontes','danger-button')}`);},
  credit(){const p=state.rules?.produtos.find(p=>p.produto_id===state.product);return page('Operações de Crédito',`<h3>${esc(labels[state.product])}</h3><p>Veja como uma nova parcela pode impactar sua renda.</p><form data-form="simulate"><label>Valor desejado (R$)<input name="amount" type="number" step="0.01" min="100" max="1000000" value="${state.loanAmount}" ${state.pixContext?'readonly':''} required></label><label>Prazo em meses<input name="months" type="number" min="${p?.prazo_min||1}" max="${p?.prazo_max||120}" value="${state.loanMonths}" required></label>${hint(`Taxa demonstrativa: ${pct(Number(p?.taxa_mensal_decimal||.03)*100)} ao mês. Sem IOF, seguros ou tarifas. Cronograma mensal simplificado.`)}${button('','Simular','primary','type="submit"')}</form>`);},
  simulation(){const s=state.simulation;return page('Sua simulação',`<h3>${esc(labels[state.product])}</h3><div class="data-list"><div><span>Valor</span><strong>${money(s.valor_brl)}</strong></div><div><span>Parcelas</span><strong>${s.prazo_meses} × ${money(s.parcela_brl)}</strong></div><div><span>Taxa mensal</span><strong>${pct(s.taxa_mensal_pct)}</strong></div><div><span>Custo total simulado</span><strong>${money(s.custo_total_simulado_brl)}</strong></div></div>${beforeAfter(s)}${s.exige_ciencia_alerta?callout('Você tem uma reserva financeira. Compare o custo deste crédito com alternativas antes de contratar.','warning'):''}<form data-form="contract"><label class="check"><input name="terms" type="checkbox" required>Li e aceito as condições desta operação fictícia.</label>${s.exige_ciencia_alerta?'<label class="check"><input name="alert" type="checkbox" required>Estou ciente do alerta de adequação.</label>':''}${hint('IOF, seguros e tarifas não estão incluídos. Esta simulação não corresponde ao CET regulatório completo.')}${button('',state.pixContext?'Confirmar Pix com crédito':'Contratar','primary','type="submit"')}</form>${button('credit','Alterar simulação','secondary')}`);},
  denied(){return page('Avaliação da operação',`<div class="result-icon error">!</div><h3>Vamos cuidar da sua capacidade.</h3>${callout(state.denial?.body.erro?.mensagem||'A operação não foi aprovada.','error')}${beforeAfter(state.denial?.body.motor_decisao?.prospectiva||{})}${button('credit','Reduzir valor e simular','secondary')}${button('debts','Ver Painel de Dívidas','secondary')}`);},
  success(){return page(state.successTitle||'Operação concluída',`<div class="result-icon">✓</div><h3 class="center">${esc(state.successTitle||'Operação concluída')}</h3>${callout(state.successMessage||'Operação fictícia registrada com sucesso.','success')}${state.lastContract?button('last-installments','Visualizar parcelas','secondary'):''}${button('home','Voltar ao início')}`);},
  contracts(){return page('Minhas operações',`${(state.contracts||[]).map(c=>`<article class="contract-item"><strong>${esc(labels[c.modalidade])}</strong><small>${esc(c.instituicao_id)} · ${money(c.principal_brl)}</small><small>${c.prazo_meses} parcelas · ${money(c.parcela_mensal_brl)} por mês</small><button data-installments="${c.contrato_id}">Visualizar parcelas ›</button></article>`).join('')}`);},
  installments(){return page('Parcelas do contrato',`${hint('Cronograma fictício. Custo total simulado: '+money(state.installments?.custo_total_simulado_brl))}${(state.installments?.parcelas||[]).map(p=>`<div class="contract-item"><strong>Parcela ${p.numero} · ${money(p.valor_brl)}</strong><small>Vencimento ${esc(p.vencimento)} · ${esc(p.status)}</small><small>Amortização ${money(p.amortizacao_brl)} · Juros ${money(p.juros_brl)}</small></div>`).join('')}`);},
  pix(){return page('Pix',`<h3>Para quem você quer enviar?</h3><form data-form="pix-query"><label>Chave Pix fictícia<input name="key" type="text" value="destino.demo@example.invalid" maxlength="100" required></label><label>Valor (R$)<input name="amount" type="number" min="0.01" max="1000000" step="0.01" value="50" required></label>${hint('Exemplos fictícios: destino.demo@example.invalid e amigo.demo@example.invalid.')} ${button('','Continuar','primary','type="submit"')}</form>`);},
  recipient(){const q=state.query;return page('Confirmar destinatário',`<h3>É para esta pessoa?</h3><div class="recipient-card"><strong>${esc(q.destinatario.nome_ficticio)}</strong><small>${esc(q.destinatario.documento_mascarado_ficticio)}</small><small>${esc(q.destinatario.instituicao_ficticia)}</small><strong>${money(q.valor_brl)}</strong></div>${button('confirm-recipient','Sim, confirmar destinatário')}${button('pix','Conferir a chave','secondary')}`);},
  payment(){return page('Forma de pagamento',`<h3>Como deseja pagar?</h3><p>${esc(state.query.destinatario.nome_ficticio)} · ${money(state.query.valor_brl)}</p>${(state.forms?.formas||[]).map(f=>`<button class="payment-choice" data-payment="${f.tipo}"><strong>${f.tipo==='SALDO'?'Saldo da conta':'Cartão de crédito / limite no Pix'}</strong><small>${f.tipo==='SALDO'?'Saldo disponível: '+money(f.saldo_brl):'Confira custos e parcelas antes de contratar.'}</small></button>`).join('')}${state.forms?.modo==='DEMONSTRACAO'?hint('Demonstração: carência de referência de 24h abreviada para 0h.'):''}`);},
  pixConfirm(){return page('Confirmar Pix',`<h3>Confira antes de confirmar.</h3><div class="recipient-card"><strong>${esc(state.query.destinatario.nome_ficticio)}</strong><small>Forma de pagamento: saldo da conta</small><strong>${money(state.query.valor_brl)}</strong></div>${button('pay-balance','Confirmar Pix')}${button('back','Voltar','secondary')}`);},
  notifications(){return page('Notificações',state.notices.length?state.notices.map(n=>`<article class="contract-item"><strong>${esc(n.titulo)}</strong><p>${esc(n.mensagem)}</p><small>${new Date(n.criada_em).toLocaleString('pt-BR')}</small></article>`).join(''):'<p>Você ainda não tem novas ofertas autorizadas.</p>');},
  sicoob(){return `<section class="sicoob-screen"><img src="${assets.sicoob}" alt="Banco Sicoob"><span class="badge">INSTITUIÇÃO EXTERNA · SIMULAÇÃO</span><h2>Um novo crédito.<br>Uma nova perspectiva.</h2><p>${esc(account().nome_ficticio)} · ${state.account}</p><div class="phone-body"><form data-form="sicoob"><label>Valor do empréstimo (R$)<input name="amount" type="number" min="100" max="1000000" step="0.01" value="24000" required></label><label>Prazo em meses<input name="months" type="number" min="1" max="24" value="12" required></label><div class="callout">Taxa fictícia de 0% ao mês. Esta dívida será compartilhada pelas fontes simuladas Open Finance e SCR.</div>${button('','Contratar empréstimo externo','primary','type="submit"')}</form>${state.externalMessage?callout(state.externalMessage):''}</div></section>`;}
};
function loanRows(){return `<div class="loan-list"><button class="menu-row" data-action="loans"><span>Todas as opções</span><b>›</b></button>${order.map((p,i)=>`<button class="menu-row" data-product="${p}"><i>${['◷','⇄','▤','⌂','♧','▱','◇'][i]}</i><span>${esc(labels[p])}</span><b>›</b></button>`).join('')}</div>`;}
function beforeAfter(s){const p=s.antes?s:s.prospectiva||{};if(!p.antes)return '';return `<h4 style="font-size:12px">Sua renda: Antes → Depois</h4><div class="metric-grid">${metric('Comprometimento atual',pct(p.antes.indice_comprometimento_renda_pct))}${metric('Com a nova operação',pct(p.depois.indice_comprometimento_renda_pct))}${metric('Renda livre depois',money(p.depois.renda_livre_brl))}${metric('Parcela máxima segura',money(p.parcela_maxima_segura))}</div>`;}
function drawCharts(){const d=state.debts;if(!d)return;if(window.Chart){
  const months=d.evolucao_mensal.map(r=>r.competencia),historical=d.evolucao_mensal.map(r=>r.tipo==='PROJECAO'?null:r.divida_total_brl),future=d.evolucao_mensal.map(r=>r.tipo==='HISTORICO_FICTICIO'?null:r.divida_total_brl);
  state.charts.push(new Chart($('#evolution-chart'),{type:'line',data:{labels:months,datasets:[{label:'Histórico fictício',data:historical,borderColor:'#0052e0',borderWidth:2,pointRadius:2},{label:'Projeção',data:future,borderColor:'#00a68b',borderDash:[4,3],borderWidth:2,pointRadius:2}]},options:{responsive:true,animation:false,plugins:{legend:{display:false}},scales:{x:{ticks:{font:{size:8},maxTicksLimit:4},grid:{display:false}},y:{ticks:{font:{size:8},maxTicksLimit:4},beginAtZero:true}}}}));
  state.charts.push(new Chart($('#institution-chart'),{type:'doughnut',data:{labels:d.por_instituicao.map(r=>r.nome),datasets:[{data:d.por_instituicao.map(r=>r.divida_total_brl),backgroundColor:['#0052e0','#00ae9d'],borderWidth:3}]},options:{responsive:true,animation:false,plugins:{legend:{display:false}},cutout:'70%'}}));
 }else{
  $('#evolution-chart').hidden=true;$('#institution-chart').hidden=true;
  const series=d.evolucao_mensal,maximum=Math.max(...series.map(r=>r.divida_total_brl),1);
  const points=excluded=>series.map((r,i)=>r.tipo===excluded?null:`${10+i*250/(series.length-1)},${105-r.divida_total_brl/maximum*90}`).filter(Boolean).join(' ');
  $('#evolution-fallback').innerHTML=`<svg viewBox="0 0 270 120" aria-label="Série de dívidas: histórico e projeção"><path d="M10 105H260" stroke="#dce5ef"/><polyline points="${points('PROJECAO')}" stroke="#0052e0" fill="none" stroke-width="2"/><polyline points="${points('HISTORICO_FICTICIO')}" stroke="#00ae9d" fill="none" stroke-width="2" stroke-dasharray="4 3"/></svg>`;
  $('#institution-fallback').innerHTML=d.por_instituicao.map((r,i)=>`<div style="height:9px;background:${i?'#00ae9d':'#0052e0'};width:${Math.max(1,r.participacao_pct)}%;margin:7px 0;border-radius:4px"></div>`).join('');
 }}
async function refreshAccounts(technical=false){const r=await api('api/v1/contas','GET',null,null,technical);if(r.ok)state.accounts=r.data.itens;}
async function openPreferences(){const r=await api(`api/v1/consentimentos/ofertas/${state.account}`);if(r.ok){state.preferences=r.data;go('preferences');}}
async function needConsent(destination){const r=await api(`api/v1/consentimentos/open-finance/${state.account}`);if(!r.ok)return false;state.consent=r.data;if(r.data.status!=='AUTORIZADO'){state.afterConsent=destination;go('openFinance');return false;}return true;}
async function openDebts(){
  if(!await needConsent('debts'))return;
  const r=await api(`api/v1/capacidades/painel-dividas/${state.account}?consumidor=APP_PF_BANESTES`);
  if(r.ok){state.debtFailure=null;state.debts=r.data;state.revision=r.body.arquitetura_dados.revisao_dados;go('debts',state.screen!=='openFinance');}
  else{state.debtFailure=r.body.erro.mensagem;if(state.screen==='debts'){render();$('#screen .phone-body').insertAdjacentHTML('afterbegin',callout('Exibição anterior: '+state.debtFailure,'warning'));}toast(r.body.erro.mensagem,true);}
}
async function startLoan(product,pix=false){state.product=product;state.pixContext=pix;state.loanAmount=pix?state.query.valor_brl:1000;state.loanMonths=Math.max(12,state.rules?.produtos.find(p=>p.produto_id===product)?.prazo_min||1);if(await needConsent('credit'))go('credit');}
async function loadInstallments(id){const r=await api(`api/v1/emprestimos/contratos/${id}/parcelas`);if(r.ok){state.installments=r.data;go('installments');}else toast(r.body.erro.mensagem,true);}
function success(title,message,contract=null){state.successTitle=title;state.successMessage=message;state.lastContract=contract;go('success');}
function deny(r){state.denial=r;go('denied');}
const actions={back,accounts:()=>go('accounts'),home:async()=>{await refreshAccounts();state.stack=[];go('home',false);},enter:async()=>{const r=await api('api/v1/sessao/entrar','POST',{conta_id:state.account});if(r.ok){if(r.data.preferencias_pendentes)await openPreferences();else go('home');}},'login-pix':async()=>{await actions.enter();toast('Acesse Pix após confirmar suas preferências.',true);},banestes:async()=>{if(state.lastBanestes==='debts')await openDebts();else go(state.lastBanestes||'login');},sicoob:()=>go('sicoob'),logout:()=>{state.stack=[];state.pixContext=false;go('login',false);},eye:()=>{state.hiddenBalance=!state.hiddenBalance;render();},menu:()=>go('menu'),'expand-loans':()=>{state.menuExpanded=!state.menuExpanded;render();},loans:()=>{state.pixContext=false;go('loans');},credit:()=>go('credit'),preferences:openPreferences,debts:openDebts,pix:()=>{state.pixContext=false;go('pix');},illustrative:()=>toast('Função ilustrativa nesta demonstração.',true),'authorize-of':async()=>{const r=await api(`api/v1/consentimentos/open-finance/${state.account}`,'POST',{autorizar:true,texto_versao:'OF-1',versao_esperada:state.consent?.versao||0});if(r.ok){state.consent=r.data;if(state.afterConsent==='credit')go('credit',false);else await openDebts();}},'refuse-of':async()=>{await api(`api/v1/consentimentos/open-finance/${state.account}`,'POST',{autorizar:false,texto_versao:'OF-1',versao_esperada:state.consent?.versao||0});go('home');},'revoke-of':async()=>{const r=await api(`api/v1/consentimentos/open-finance/${state.account}?versao_esperada=${state.consent.versao}`,'DELETE');if(r.ok){state.debts=null;state.consent=r.data;go('openFinance');}},contracts:async()=>{const r=await api(`api/v1/emprestimos/${state.account}`);if(r.ok){state.contracts=r.data.itens;go('contracts');}},'last-installments':()=>loadInstallments(state.lastContract),notifications:async()=>{const r=await api(`api/v1/notificacoes/${state.account}`);if(r.ok){state.notices=r.data.itens;go('notifications');for(const n of state.notices.filter(n=>!n.lida_em))await api(`api/v1/notificacoes/${state.account}/${n.oferta_id}/lida`,'PATCH');}},'confirm-recipient':async()=>{const r=await api('api/v1/pix/destinatarios/confirmar','POST',{conta_id:state.account,consulta_id:state.query.consulta_id,confirmo_destinatario:true});if(!r.ok)return toast(r.body.erro.mensagem,true);const forms=await api(`api/v1/pix/${state.query.consulta_id}/formas-pagamento`);if(forms.ok){state.forms=forms.data;go('payment');}},'pay-balance':async()=>{const r=await api('api/v1/pix/confirmar','POST',{conta_id:state.account,consulta_id:state.query.consulta_id,forma_pagamento:'SALDO',tipo_pix:'IMEDIATO'},state.paymentKey||=(uuid()));if(r.ok){await refreshAccounts();success('Pix confirmado',`${money(r.data.valor_recebido_brl)} registrados integralmente para ${state.query.destinatario.nome_ficticio}, no ambiente fictício.`);}else toast(r.body.erro.mensagem,true);}};
const forms={
 async preferences(form){const body={versao_esperada:state.preferences.versao,texto_versao:'OFERTAS-1',modalidades:Object.fromEntries(Object.keys(labels).map(k=>[k,form.elements[k].checked])),ofertas_credito_pix:form.elements.pix.checked};const r=await api(`api/v1/consentimentos/ofertas/${state.account}`,'PUT',body);if(r.ok){state.preferences=r.data;go('preferenceConfirmation');}else toast(r.body.erro.mensagem,true);},
 async simulate(form){state.loanAmount=Number(form.elements.amount.value);state.loanMonths=Number(form.elements.months.value);const body={conta_id:state.account,modalidade:state.product,valor_brl:state.loanAmount,prazo_meses:state.loanMonths,canal:state.pixContext?'PIX':'SOLICITACAO_CLIENTE'};if(state.pixContext)body.consulta_pix_id=state.query.consulta_id;const r=await api('api/v1/emprestimos/simular','POST',body);if(r.ok){state.simulation=r.data;state.contractKey=uuid();go('simulation');}else deny(r);},
 async contract(form){const body={conta_id:state.account,simulacao_id:state.simulation.simulacao_id,aceito_condicoes:form.elements.terms.checked,ciencia_alerta:!!form.elements.alert?.checked};let path='api/v1/emprestimos/contratar';if(state.pixContext){path='api/v1/pix/confirmar';Object.assign(body,{consulta_id:state.query.consulta_id,forma_pagamento:'CREDITO',tipo_pix:'IMEDIATO'});}const r=await api(path,'POST',body,state.contractKey);if(r.ok){await refreshAccounts();success(state.pixContext?'Pix com crédito confirmado':'Crédito contratado','Operação e parcelas registradas com evidência de auditoria.',r.data.contrato_id);state.debts=null;}else deny(r);},
 async 'pix-query'(form){const r=await api('api/v1/pix/destinatarios/consultar','POST',{conta_id:state.account,chave_pix:form.elements.key.value,valor_brl:Number(form.elements.amount.value)});if(r.ok){state.query=r.data;state.paymentKey=uuid();go('recipient');}else toast(r.body.erro.mensagem,true);},
 async sicoob(form){const body={conta_id:state.account,valor_brl:Number(form.elements.amount.value),prazo_meses:Number(form.elements.months.value)};const r=await api('external/banco-externo/v1/emprestimos/contratar','POST',body,uuid());if(r.ok){state.externalMessage=`Crédito externo contratado: ${body.prazo_meses} × ${money(r.data.parcela_mensal_brl)}. A nova dívida já está disponível nas fontes simuladas. Use Multitarefa para voltar ao Banestes.`;state.debts=null;render();toast('Dívida externa registrada nas fontes OF e SCR.',true);}else toast(r.body.erro.mensagem,true);}
};
async function tool(name){$('.tools').removeAttribute('open');if(name==='flow'){setFlow(!state.flow);return;}const dialog=$('#tool-dialog');$('#dialog-content').textContent='Carregando…';$('#dialog-title').textContent={semantic:'Camada Semântica',rules:'Regras do Motor',audit:'Auditoria • 5 anos',reset:'Resetar demonstração'}[name];dialog.showModal();if(name==='reset'){$('#dialog-content').innerHTML='<p>Reiniciar as três contas e suas preferências? As evidências e sessões anteriores serão preservadas.</p><button class="primary" data-reset>Confirmar reinício</button>';return;}
  const path={semantic:'api/v1/capacidades/painel-dividas/catalogo/semantico',rules:'api/v1/motor/regras',audit:'api/v1/auditoria/evidencias?limite=20'}[name];const r=await api(path);if(!r.ok){$('#dialog-content').textContent=r.body.erro.mensagem;return;}if(name==='semantic')$('#dialog-content').innerHTML=`<p>Fonte única · ${esc(r.data.versao)} · ${esc(r.data.proprietario)}</p>${r.data.metricas.map(m=>`<article class="dialog-row"><strong>${esc(m.nome)}</strong>${esc(m.formula)}<p>${esc(m.unidade)} · ${esc(m.granularidade)}</p></article>`).join('')}`;else if(name==='audit'){state.auditRows=r.data.itens;state.auditCursor=r.data.proximo_cursor;renderAudit();}else $('#dialog-content').innerHTML='<pre>'+esc(JSON.stringify(r.data,null,2))+'</pre>';
}
function renderAudit(){$('#dialog-content').innerHTML='<p>Histórico append-only de todas as sessões. Evidências com hash reproduzível e retenção de cinco anos.</p>'+state.auditRows.map(e=>`<details class="dialog-row"><summary>${esc(e.acao)} · ${e.http_status} · ${esc(e.conta_id||'—')}</summary><pre>${esc(JSON.stringify(e,null,2))}</pre></details>`).join('')+'<button class="secondary" data-more-audit>Carregar próximas evidências</button>';}
document.addEventListener('click',event=>{
 const target=event.target.closest('button,a,summary');
 if(!target)return;
 presenterRevision++;
 if(target.id==='close-flow'||target.dataset.tool==='flow')return;
 const action=target.getAttribute('aria-label')||target.textContent.trim();
 localFlow(action.slice(0,120)||'Interagir com o simulador');
},{capture:true});
document.addEventListener('click',async event=>{const target=event.target.closest('button,a');if(!target)return;try{
 if(target.id==='endpoint-path'){await openEndpointDocumentation(target);}
 else if(target.dataset.expandJson){openJSON(target.dataset.expandJson,target);}
 else if(target.hasAttribute('data-retry-doc')){documentationPromise=null;await openEndpointDocumentation(null,inspectionSnapshot);}
 else if(target.dataset.action&&actions[target.dataset.action]){await actions[target.dataset.action]();}
 else if(target.dataset.account){state.account=target.dataset.account;state.preferences=null;state.consent=null;state.debts=null;state.query=null;state.simulation=null;state.notices=[];state.externalMessage=null;state.pixContext=false;state.stack=[];go('login',false);}
 else if(target.dataset.product){await startLoan(target.dataset.product);}
 else if(target.dataset.installments){await loadInstallments(target.dataset.installments);}
 else if(target.dataset.payment){if(target.dataset.payment==='SALDO')go('pixConfirm');else await startLoan('CREDITO_PESSOAL',true);}
 else if(target.dataset.offer){const r=await api('api/v1/ofertas/disparar','POST',{conta_id:state.account,modalidade:target.dataset.offer});if(r.ok){state.notices.unshift(r.data.notificacao);toast(`${r.data.notificacao.titulo}: oferta autorizada.`,true);}else toast(r.body.erro.mensagem,true);}
 else if(target.dataset.tool){await tool(target.dataset.tool);}
 else if(target.dataset.history!==undefined){const h=state.history[Number(target.dataset.history)];const generation=beginFlow('HTTP',{path:h.path,correlation:h.response.meta.correlation_id,response:h.response,historical:true});showHTTP(h.path,h.method,h.request,h.response,h.status,h.elapsed);await readEvents(h.response.meta.correlation_id,generation);}
 else if(target.hasAttribute('data-reset')){const r=await api('api/v1/demo/reset','POST',{confirmar:true},uuid());if(r.ok){state.session=r.data.nova_sessao_id;state.account='ACC-01';state.stack=[];state.preferences=null;state.consent=null;state.debts=null;state.notices=[];state.externalMessage=null;state.pixContext=false;$('#tool-dialog').close();await refreshAccounts();go('login',false);toast('Nova sessão criada. Evidências anteriores preservadas.');}}
 else if(target.hasAttribute('data-more-audit')){const r=await api(`api/v1/auditoria/evidencias?limite=20&apos_sequencia=${state.auditCursor}`);if(r.ok){state.auditRows.push(...r.data.itens);state.auditCursor=r.data.proximo_cursor;renderAudit();}}
 }catch(error){console.error(error);}});
document.addEventListener('submit',async event=>{const form=event.target;if(!form.dataset.form)return;event.preventDefault();if(state.busy)return;presenterRevision++;state.busy=true;const submit=form.querySelector('[type=submit]');if(submit)submit.disabled=true;try{await forms[form.dataset.form](form);}catch(error){console.error(error);}finally{state.busy=false;if(submit)submit.disabled=false;}});
document.addEventListener('input',event=>{if(event.target.id==='menu-search'){const text=event.target.value.toLocaleLowerCase('pt-BR');$$('.menu-row').forEach(r=>r.hidden=!r.textContent.toLocaleLowerCase('pt-BR').includes(text));}});
document.addEventListener('input',event=>{const field=event.target;if(field.matches('input,select,textarea')&&field.closest('#phone, #tool-dialog')){presenterRevision++;const label=field.labels?.[0]?.textContent.trim()||field.getAttribute('aria-label')||'campo do formulário';localFlow('Alterar '+label.slice(0,100));}});
$('#android-back').onclick=back;$('#android-home').onclick=()=>{state.stack=[];go('desktop',false);};$('#android-multi').onclick=async()=>{if(state.screen==='sicoob'){if(state.lastBanestes==='debts')await openDebts();else go(state.lastBanestes||'login',false);}else go('sicoob',false);};$('#close-dialog').onclick=()=>$('#tool-dialog').close();$('#close-flow').onclick=()=>setFlow(false);
$('#close-inspector').onclick=closeInspector;
$('#inspector-dialog').addEventListener('close',()=>{inspectionSnapshot=null;const focus=inspectorReturnFocus;inspectorReturnFocus=null;if(focus?.isConnected)focus.focus();});
$('#inspector-dialog').addEventListener('cancel',()=>localFlow('Fechar visualização'));
$('#inspector-dialog').addEventListener('keydown',event=>{
  if(event.key!=='Tab')return;
  const dialog=event.currentTarget;
  const focusable=[...dialog.querySelectorAll('button:not(:disabled),a[href],input:not(:disabled),select:not(:disabled),textarea:not(:disabled),summary,[tabindex]:not([tabindex="-1"])')].filter(el=>el.getClientRects().length);
  const first=focusable[0],last=focusable[focusable.length-1];
  if((event.shiftKey&&document.activeElement===first)||(!event.shiftKey&&document.activeElement===last)||!dialog.contains(document.activeElement)){
    event.preventDefault();(event.shiftKey?last:first)?.focus();
  }
});
async function boot(){const initialRevision=presenterRevision;render();try{const s=await api('api/v1/demo/estado','GET',null,null,true);if(!s.ok)return;state.session=s.data.sessao_id;state.revision=s.data.revisao_dados;await refreshAccounts(presenterRevision!==initialRevision);const rules=await api('api/v1/motor/regras','GET',null,null,presenterRevision!==initialRevision);if(rules.ok)state.rules=rules.data;if(presenterRevision===initialRevision){render();localFlow('Abertura do Login Banestes');}}catch(error){console.error(error);}}
let refreshing=false;setInterval(async()=>{const date=new Date();$('#phone-time').textContent=date.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});if(state.screen!=='debts'||refreshing||state.busy)return;refreshing=true;try{const s=await api('api/v1/demo/estado','GET',null,null,true);if(s.ok&&s.data.revisao_dados!==state.revision)await openDebts();}finally{refreshing=false;}},1000);
boot();
