'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const assets=window.DEMO_ASSETS;
const defaultPixCNPJ='{{PIX_DEFAULT_CNPJ}}';
const labels={CONSIGNADO:'Consignado',EMPRESTIMO_CLT:'Empréstimo CLT',CREDITO_PESSOAL:'Crédito pessoal',ANTECIPACAO_CREDITO:'Antecipação de crédito',CREDITO_IMOBILIARIO:'Crédito imobiliário',FINANCIAMENTO_VEICULOS_BENS:'Financiamento de Veículos/Bens',SAQUE_FGTS:'Saque FGTS'};
const order=['ANTECIPACAO_CREDITO','CONSIGNADO','EMPRESTIMO_CLT','CREDITO_IMOBILIARIO','CREDITO_PESSOAL','FINANCIAMENTO_VEICULOS_BENS','SAQUE_FGTS'];
const state={session:null,account:'ACC-01',accounts:[],screen:'login',stack:[],lastBanestes:'login',preferences:null,preferencesPending:null,consent:null,debts:null,product:'CREDITO_PESSOAL',simulation:null,query:null,pix:null,forms:null,loanAmount:1000,loanMonths:12,pixContext:false,hiddenBalance:false,menuExpanded:false,history:[],historyKeys:new Set(),flowMode:'LOCAL',localAction:'Abertura do app',flowResponse:null,events:[],activeCorrelation:null,busy:false,charts:[],auditCursor:0,auditRows:[],afterConsent:'debts',rules:null,revision:0};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(n??0);
const pct=n=>Number(n??0).toLocaleString('pt-BR',{maximumFractionDigits:2})+'%';
const httpDescriptions={202:'Accepted',200:'OK',201:'Created',204:'No Content',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',409:'Conflict',422:'Unprocessable Content',500:'Internal Server Error',503:'Service Unavailable'};
const uuid=()=>crypto.randomUUID();
const button=(action,text,css='primary',extra='')=>`<button class="${css}" data-action="${action}" ${extra}>${text}</button>`;
const account=()=>state.accounts.find(a=>a.conta_id===state.account)||{nome_ficticio:'Carlos Devedor',iniciais:'CD',perfil:'DEVEDOR',agencia_mascarada:'9**',conta_mascarada:'90****-0',saldo_brl:850};
const heading=title=>`<header class="phone-heading">${button('back','‹','', 'aria-label="Voltar"')}<h2>${esc(title)}</h2></header>`;
const page=(title,content)=>heading(title)+`<div class="phone-body">${content}</div>`;
const metric=(title,value,css='')=>`<div class="metric ${css}"><small>${esc(title)}</small><strong>${esc(value)}</strong></div>`;
const hint=text=>`<p class="hint">${esc(text)}</p>`;
const callout=(text,kind='')=>`<div class="callout ${kind}">${esc(text)}</div>`;

function toast(text,phone=false){const el=$(phone?'#phone-toast':'#global-toast');el.textContent=text;el.classList.add('visible');setTimeout(()=>el.classList.remove('visible'),5500);}
function highlight(value){const raw=esc(value===undefined?'Sem conteúdo':JSON.stringify(value,null,2));return raw.replace(/(&quot;(?:[^&]|&(?!quot;))*?&quot;)(\s*:)?|\b(-?\d+(?:\.\d+)?)\b|\b(true|false|null)\b/g,(match,string,key,number,bool)=>string?`<span class="${key?'json-key':'json-string'}">${string}</span>${key||''}`:number?`<span class="json-number">${number}</span>`:`<span class="json-bool">${bool}</span>`);}
// A compactação é visual: o corpo original continua disponível na inspeção.
function renderJSONBody(selector,value){
  const empty=value==null||(typeof value==='string'&&!value.trim())||(typeof value==='object'&&Object.keys(value).length===0);
  const element=$(selector);element.closest('.json-card').classList.toggle('is-empty',empty);
  element.innerHTML=highlight(value);element.scrollTop=0;element.scrollLeft=0;
}
let selectedHTTP=null,inspectionSnapshot=null,inspectorReturnFocus=null,documentationPromise=null,xrayRevision=0,toolGeneration=0;
const httpStatusLabel=status=>Number.isInteger(status)&&status>=100?`${status}${httpDescriptions[status]?' '+httpDescriptions[status]:''}`:'Sem resposta HTTP';
const httpDurationLabel=elapsed=>Number.isFinite(elapsed)&&elapsed>=0?`${Math.round(elapsed)} ms`:'—';
function setJSONCard(kind,value,present){
  const card=$(`#${kind}-card`),wasFocused=card.contains(document.activeElement);
  card.hidden=!present;card.querySelector('[data-expand-json]').disabled=!present;
  renderJSONBody(`#${kind}-json`,value);
  queueJSONLayout();
  if(!present&&wasFocused&&!$('dialog[open]'))$('#endpoint-path').focus();
}
function clearXray(){
  const wasFocused=$('.xray').contains(document.activeElement);
  closeHistory();closeInspector();xrayRevision++;selectedHTTP=null;
  setJSONCard('request',undefined,false);setJSONCard('response',undefined,false);
  $('#endpoint-path').disabled=true;$('#endpoint-path').textContent='Aguardando uma ação no app';
  $('#method').textContent='GET';$('#http-status').textContent='—';$('#http-status').classList.remove('error','success');$('#duration').textContent='— ms';
  $('#origin').textContent='API INTERNA';$('#origin').classList.remove('external');$('#retention').textContent='Aguardando chamada';
  $('#correlation').textContent='Integrações locais simuladas · nenhuma operação financeira real';
  if(wasFocused&&!$('dialog[open]'))$('.tools summary').focus();
}
function showHTTP(path,method,request,response,status,elapsed,presence={}){
  // Presença capturada é diferente do valor JSON: null explícito também pode ter corpo.
  const hasRequestBody=presence.hasRequestBody??(request!==null&&request!==undefined);
  const hasResponseBody=presence.hasResponseBody??(response!==null&&response!==undefined);
  selectedHTTP=structuredClone({path,method,request,response,status,elapsed,hasRequestBody,hasResponseBody});
  $('#endpoint-path').disabled=false;
  $('#method').textContent=method;$('#endpoint-path').textContent=path;$('#http-status').textContent=httpStatusLabel(status);$('#http-status').classList.toggle('error',status>=400);$('#duration').textContent=httpDurationLabel(elapsed);
  setJSONCard('request',request,hasRequestBody);setJSONCard('response',response,hasResponseBody);
  const external=response?.meta?.origem_api?.startsWith('EXTERNA');$('#origin').textContent=external?`API EXTERNA · ${response.meta.origem_api.replace('EXTERNA_','').replaceAll('_',' ')}`:'API INTERNA';$('#origin').classList.toggle('external',!!external);
  $('#http-status').classList.toggle('success',status>=200&&status<400);
  $('#correlation').textContent=`Correlation-ID: ${response?.meta?.correlation_id||'—'}`;
  const audit=response?.auditoria;
  $('#retention').hidden=!audit?.aplicavel||!audit?.evidencia_id;
  $('#retention').textContent=audit?.registrada?'◷ Retenção de 5 anos':'◷ Evidência vinculada';
  $('#retention').title=audit?.aplicavel?`${(audit.fundamentos||[]).map(f=>`${f.norma}, art. ${f.artigo}`).join('; ')} · Guarda mínima até ${audit.retencao_efetiva_ate||audit.retencao_ate||'data não informada'}`:'';
}
function remember(item){
  // Uma resposta antiga não repovoa o histórico da sessão criada pelo reset.
  const session=item.response?.meta?.sessao_id;if(session&&state.session&&session!==state.session)return;
  const key=item.callId||[item.response?.meta?.correlation_id,item.path,item.method].join('|');if(state.historyKeys.has(key))return;state.historyKeys.add(key);state.history.unshift(item);state.history=state.history.slice(0,200);$('#history-count').textContent=`${state.history.length} ${state.history.length===1?'chamada':'chamadas'}`;
}
// Medir a altura natural permite ceder ao outro card o espaço que um JSON curto não usa.
let jsonLayoutFrame=null;
function queueJSONLayout(){
  if(jsonLayoutFrame!==null)return;
  jsonLayoutFrame=requestAnimationFrame(()=>{jsonLayoutFrame=null;layoutJSONCards();});
}
function layoutJSONCards(){
  const area=$('#json-panels'),cards=$$('#json-panels>.json-card:not([hidden])');
  if(!cards.length)return;
  const positions=cards.map(card=>{const pre=card.querySelector('pre');return [pre.scrollTop,pre.scrollLeft];});
  for(const card of cards){card.style.height='auto';}
  const natural=cards.map(card=>card.getBoundingClientRect().height);
  const gap=parseFloat(getComputedStyle(area).rowGap)||0;
  const available=Math.max(0,area.clientHeight-gap*(cards.length-1));
  const sizes=natural.map(height=>Math.min(height,available/cards.length));
  let remaining=available-sizes.reduce((sum,height)=>sum+height,0);
  for(let pass=0;pass<cards.length&&remaining>.5;pass++){
    const growing=sizes.map((height,i)=>natural[i]-height>.5?i:-1).filter(i=>i>=0);
    if(!growing.length)break;
    const share=remaining/growing.length;
    for(const i of growing){const extra=Math.min(share,natural[i]-sizes[i]);sizes[i]+=extra;remaining-=extra;}
  }
  cards.forEach((card,i)=>{card.style.height=`${sizes[i]}px`;const pre=card.querySelector('pre');[pre.scrollTop,pre.scrollLeft]=positions[i];});
}

function clearSessionHistory(){
  closeHistory();state.history=[];state.historyKeys.clear();$('#history-count').textContent='0 chamadas';
}

let historySnapshot=[];
function closeHistory(){if($('#history-dialog').open)$('#history-dialog').close();historySnapshot=[];}
function openHistory(){
  if($('#history-dialog').open)return;
  for(const dialog of $$('dialog[open]'))dialog.close();
  $('.tools').removeAttribute('open');
  // Uma resposta tardia pode atualizar o contador, mas não troca os itens exibidos.
  historySnapshot=structuredClone(state.history);
  $('#history-context').textContent=`${historySnapshot.length} ${historySnapshot.length===1?'chamada':'chamadas'} · Lista capturada ao abrir. Reabra para ver novas chamadas.`;
  $('#history-empty').hidden=historySnapshot.length>0;
  $('#history-list').innerHTML=historySnapshot.map((h,i)=>`<li><button data-history="${i}">${esc(h.status)} · ${esc(h.method)} ${esc(h.path)} ${h.response?.meta?.origem_api?.startsWith('EXTERNA')?'↗ EXTERNA':''}</button></li>`).join('');
  $('#history-dialog').showModal();$('#close-history').focus();
}
function selectHistory(index){
  const item=historySnapshot[index];if(!item||!$('#history-dialog').open)return;
  closeHistory();xrayRevision++;
  showHTTP(item.path,item.method,item.request,item.response,item.status,item.elapsed,item);
}

// A visualização captura a chamada selecionada e nunca reexecuta sua operação.
function finishInspection(){
  inspectionSnapshot=null;
  const focus=inspectorReturnFocus;inspectorReturnFocus=null;
  if(focus?.isConnected&&!$('dialog[open]'))focus.focus();
}
function closeInspector(){
  if(!$('#inspector-dialog').open)return;
  $('#inspector-dialog').close();finishInspection();
}
function beginInspection(kind,opener){
  if(!selectedHTTP)return null;
  closeHistory();
  if($('#tool-dialog').open)$('#tool-dialog').close();
  closeInspector();
  inspectorReturnFocus=opener||document.activeElement;
  const snapshot=structuredClone(selectedHTTP);inspectionSnapshot=snapshot;
  const dialog=$('#inspector-dialog');dialog.dataset.kind=kind;
  $('#inspector-title').textContent=kind==='documentation'?'Documentação da API':`${kind==='request'?'Request':'Response'} completo`;
  const meta=snapshot.response?.meta||{};
  $('#inspector-context').textContent=`${snapshot.method} ${snapshot.path} · HTTP ${snapshot.status} · ${meta.origem_api||'Origem não informada'} · Correlação ${meta.correlation_id||'não informada'}`;
  $('#inspector-content').textContent='Carregando documentação…';
  dialog.showModal();$('#close-inspector').focus();
  return snapshot;
}
function openJSON(kind,opener){
  if(!selectedHTTP?.[kind==='request'?'hasRequestBody':'hasResponseBody'])return;
  const snapshot=beginInspection(kind,opener);if(!snapshot)return;
  $('#inspector-content').innerHTML=`<pre class="inspector-json" tabindex="0">${highlight(snapshot[kind])}</pre>`;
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
const screenTitles={login:'Login Banestes',desktop:'Área de Trabalho',accounts:'Seleção de conta',preferences:'Preferências de Ofertas',preferenceConfirmation:'Confirmação de preferências',home:'Home Banestes',menu:'Menu Banestes',loans:'Empréstimos',openFinance:'Consentimento Open Finance',debts:'Painel de Dívidas',credit:'Operação de crédito',simulation:'Simulação de crédito',denied:'Operação negada',success:'Operação concluída',contracts:'Contratos',installments:'Parcelas',pix:'Pix',recipient:'Destinatário Pix',payment:'Forma de pagamento',pixConfirm:'Confirmação Pix',sicoob:'Banco Sicoob'};
// CHG-04: logical observations and visual timing are independent of business HTTP.
const FLOW_STEP_DELAY_MS=120;
const flowMotion=matchMedia('(prefers-reduced-motion: reduce)');
let flowGeneration=0,flowContext=null,presenterRevision=0;
const flowPresentation={items:new Map(),order:[],timer:null,lastReveal:null};
const flowConnections={svg:null,frame:null,edges:new Map()};
const flowResize=new ResizeObserver(()=>queueFlowConnections());
flowResize.observe($('#flow-blocks'));
const flowPollTimers=new Set();
const flowStatusLabels={PASSOU:'Concluído',ALERTA:'Alerta',BLOQUEADO:'Bloqueado',EM_ANDAMENTO:'Em andamento'};
function cancelFlowTimer(){clearTimeout(flowPresentation.timer);flowPresentation.timer=null;}
function cancelFlowPolling(){
  for(const timer of flowPollTimers)clearInterval(timer);
  flowPollTimers.clear();
}
function clearFlow(){
  cancelFlowTimer();cancelFlowPolling();flowGeneration++;flowContext=null;
  state.flowMode='AGUARDANDO';state.localAction='';state.activeCorrelation=null;state.events=[];state.flowResponse=null;
  clearFlowConnections();flowPresentation.items.clear();flowPresentation.order=[];flowPresentation.lastReveal=null;
  $('#flow-blocks').replaceChildren();
}
// Cada nova interação invalida timers e respostas tardias da interação anterior.
function beginFlow(mode,{action='',path='',correlation=null,response=null}={}){
  cancelFlowTimer();cancelFlowPolling();
  flowContext={id:++flowGeneration,interaction:uuid(),mode,action,path,correlation,session:state.session,account:state.account,traceUnavailable:false,failure:null};
  state.flowMode=mode;state.localAction=action;state.activeCorrelation=correlation;state.events=[];state.flowResponse=response;
  clearFlowConnections();flowPresentation.items.clear();flowPresentation.order=[];flowPresentation.lastReveal=null;
  $('#flow-blocks').replaceChildren();paintFlow();
  return flowContext.id;
}
function localFlow(action){beginFlow('LOCAL',{action});}
function flowCurrent(id,correlation){return flowContext?.id===id&&flowContext.mode==='HTTP';}
function flowClass(status){return {PASSOU:'active',ALERTA:'alert',BLOQUEADO:'blocked',EM_ANDAMENTO:'pending'}[status]||'';}
function flowSymbol(status){
  const path={PASSOU:'<path d="m3 8 3 3 7-7"/>',BLOQUEADO:'<path d="m4 4 8 8m0-8-8 8"/>',ALERTA:'<path d="M8 3v6m0 3v.1"/>',EM_ANDAMENTO:'<circle cx="8" cy="8" r="5"/><path d="M8 5v3l2 1"/>'}[status]||'';
  return `<svg viewBox="0 0 16 16">${path}</svg>`;
}
function flowBlock(title,description,status){return `<div class="flow-block ${flowClass(status)}" data-status="${esc(status)}"><span class="flow-dot" aria-hidden="true">${flowSymbol(status)}</span><strong class="flow-label">${esc(title)}</strong><span class="sr-only flow-status">${esc(flowStatusLabels[status]||status)}. </span><small class="flow-description"><span class="flow-request"><b class="flow-method"></b><span class="flow-endpoint"></span></span><span class="flow-result"><span class="flow-http-status"><span class="flow-http-symbol" aria-hidden="true"></span><span class="flow-http-label"></span></span><span class="flow-duration"><svg class="ui-icon" aria-hidden="true"><use href="#icon-clock"/></svg><span></span></span></span><span class="flow-decision" hidden></span></small></div>`;}
function updateFlowElement(item){
  const el=item.element,data=item.data;if(!el)return;
  if(el.dataset.status!==data.status){
    el.classList.remove('active','alert','blocked','pending');el.classList.add(flowClass(data.status));
    el.dataset.status=data.status;el.querySelector('.flow-dot').innerHTML=flowSymbol(data.status);
  }
  el.dataset.callId=data.key;el.dataset.parentCallId=data.parent||'';
  el.style.removeProperty('margin-left');
  el.setAttribute('role','button');el.tabIndex=0;
  const call=data.call||{},status=call.estado==='INICIADO'?'Em andamento':httpStatusLabel(call.status_http);
  const duration=httpDurationLabel(call.duracao_ms),denied=call.response?.motor_decisao?.resultado==='NEGADO';
  const parent=data.linkedParent&&flowPresentation.items.get(data.linkedParent)?.data.call;
  const relationship=parent?`Chamada por ${parent.metodo} ${parent.endpoint}`:call.servico_origem==='app'?'Chamada iniciada pelo App':'Chamador não disponível nesta captura';
  el.setAttribute('aria-label',`Inspecionar ${data.title} · ${call.metodo||''} ${call.endpoint||''} · ${status} · ${duration}${denied?' · Decisão NEGADO':''} · ${relationship}`);
  el.querySelector('.flow-label').textContent=data.title;
  el.querySelector('.flow-status').textContent=(flowStatusLabels[data.status]||data.status)+'. ';
  // Os badges mostram os mesmos campos da chamada real, sem tempos ou status ilustrativos.
  el.querySelector('.flow-method').textContent=call.metodo||'';
  el.querySelector('.flow-endpoint').textContent=call.endpoint||'';
  el.querySelector('.flow-http-label').textContent=status;
  el.querySelector('.flow-http-symbol').innerHTML=flowSymbol(data.status);
  el.querySelector('.flow-duration span').textContent=duration;
  el.querySelector('.flow-decision').hidden=!denied;
  el.querySelector('.flow-decision').textContent=denied?'Decisão NEGADO':'';
}
function revealFlowItem(item,animate){
  const holder=document.createElement('div');holder.innerHTML=flowBlock(item.data.title,item.data.description,item.data.status);
  item.element=holder.firstElementChild;item.element.dataset.step=item.data.key;
  if(animate)item.element.classList.add('entering');
  const index=flowPresentation.order.indexOf(item.data.key);
  const next=flowPresentation.order.slice(index+1).map(key=>flowPresentation.items.get(key)?.element).find(Boolean);
  $('#flow-blocks').insertBefore(item.element,next||null);
  updateFlowElement(item);
  flowResize.observe(item.element);drawFlowConnections();
  flowPresentation.lastReveal=performance.now();
}
function scheduleFlow(){
  if(!flowContext)return;
  const pending=()=>flowPresentation.order.map(key=>flowPresentation.items.get(key)).filter(item=>item&&!item.element);
  if(flowMotion.matches){cancelFlowTimer();pending().forEach(item=>revealFlowItem(item,false));return;}
  if(flowPresentation.timer!==null||!pending().length)return;
  if(flowPresentation.lastReveal===null){revealFlowItem(pending()[0],true);}
  if(!pending().length)return;
  const generation=flowContext.id;
  const delay=Math.max(0,flowPresentation.lastReveal+FLOW_STEP_DELAY_MS-performance.now());
  flowPresentation.timer=setTimeout(()=>{
    flowPresentation.timer=null;
    if(flowContext?.id!==generation)return;
    const item=pending()[0];if(item)revealFlowItem(item,true);
    scheduleFlow();
  },delay);
}
function reconcileFlow(model){
  const wanted=new Set(model.map(item=>item.key));
  for(const [key,item] of flowPresentation.items)if(!wanted.has(key)){if(item.element)flowResize.unobserve(item.element);item.element?.remove();flowPresentation.items.delete(key);}
  flowPresentation.order=model.map(item=>item.key);
  for(const data of model){
    const item=flowPresentation.items.get(data.key)||{element:null};
    item.data=data;flowPresentation.items.set(data.key,item);
  }
  // Primeiro atualizar todos os dados; filhos também recebem a descrição do pai que chegou depois.
  for(const item of flowPresentation.items.values())updateFlowElement(item);
  scheduleFlow();
  let next=null;
  for(const key of [...flowPresentation.order].reverse()){
    const el=flowPresentation.items.get(key)?.element;if(!el)continue;
    if(el.nextElementSibling!==next)$('#flow-blocks').insertBefore(el,next);
    next=el;
  }
  drawFlowConnections();
}

function clearFlowConnections(){
  cancelAnimationFrame(flowConnections.frame);flowConnections.frame=null;
  for(const item of flowPresentation.items.values())if(item.element)flowResize.unobserve(item.element);
  flowConnections.svg?.remove();flowConnections.svg=null;flowConnections.edges.clear();
}
function queueFlowConnections(){
  if(!flowContext||flowConnections.frame!==null)return;
  const generation=flowContext.id;
  flowConnections.frame=requestAnimationFrame(()=>{
    flowConnections.frame=null;if(flowContext?.id===generation)drawFlowConnections();
  });
}
function drawFlowConnections(){
  const items=flowPresentation.order.map(key=>flowPresentation.items.get(key)).filter(item=>item?.element?.isConnected);
  const visible=new Map(items.map(item=>[item.data.key,item]));
  const edges=items.filter(item=>visible.has(item.data.linkedParent));
  if(!edges.length){flowConnections.svg?.remove();flowConnections.svg=null;flowConnections.edges.clear();return;}
  const root=$('#flow-blocks'),ns='http://www.w3.org/2000/svg';
  const node=(name,attributes)=>{const el=document.createElementNS(ns,name);for(const [key,value] of Object.entries(attributes))el.setAttribute(key,value);return el;};
  const set=(el,name,value)=>{if(el.getAttribute(name)!==String(value))el.setAttribute(name,value);};
  if(!flowConnections.svg){
    flowConnections.svg=node('svg',{'class':'flow-connections','aria-hidden':'true',focusable:'false'});
    root.prepend(flowConnections.svg);
  }
  // Coordenadas de layout acompanham o conteúdo rolável; não dependem da posição da janela.
  const width=root.clientWidth,height=Math.max(...items.map(item=>item.element.offsetTop+item.element.offsetHeight))+6;
  set(flowConnections.svg,'width',width);set(flowConnections.svg,'height',height);
  set(flowConnections.svg,'viewBox',`0 0 ${width} ${height}`);
  const depth=Math.max(...edges.map(item=>visible.get(item.data.linkedParent).data.depth),0);
  const wanted=new Set();
  for(const child of edges){
    const parent=visible.get(child.data.linkedParent),key=parent.data.key+':'+child.data.key;wanted.add(key);
    let group=flowConnections.edges.get(key);
    if(!group){
      group=node('g',{'data-parent-call-id':parent.data.key,'data-child-call-id':child.data.key});
      group.append(node('title',{}),node('path',{'class':'flow-edge'}),node('circle',{'class':'flow-edge-origin',r:'2.5'}),node('path',{'class':'flow-edge-arrow'}));
      flowConnections.svg.append(group);flowConnections.edges.set(key,group);
    }
    const x=child.element.offsetLeft-2,px=parent.element.offsetLeft-2;
    const y=child.element.offsetTop+27,py=parent.element.offsetTop+27;
    // Trilhos de ancestrais ficam mais externos: um ramo passa ao lado dos irmãos, não por seus marcadores.
    const rail=5+(x-13)*(parent.data.depth/(depth+1));
    const title=`${parent.data.call.metodo} ${parent.data.call.endpoint} → ${child.data.call.metodo} ${child.data.call.endpoint}`;
    if(group.children[0].textContent!==title)group.children[0].textContent=title;
    set(group.children[1],'d',`M ${px} ${py} H ${rail} V ${y} H ${x-4}`);
    set(group.children[2],'cx',px);set(group.children[2],'cy',py);
    set(group.children[3],'d',`M ${x-6} ${y-3.5} L ${x} ${y} L ${x-6} ${y+3.5} Z`);
  }
  for(const [key,group] of flowConnections.edges)if(!wanted.has(key)){group.remove();flowConnections.edges.delete(key);}
}
const serviceLabels={app:'App',entrada:'Entrada',emprestimos:'Empréstimos',operacoes_bancarias:'Operações Bancárias',consentimentos:'Consentimentos',motor_credito:'Motor de Crédito',painel_dividas:'Painel de Dívidas',ofertas:'Ofertas',pix:'Pix',cartoes:'Cartões',fontes_externas:'Fontes Externas · Simuladas',infraestrutura:'Infraestrutura'};
function flowCallTitle(call){
  const destination=serviceLabels[call.servico_destino]||call.servico_destino;
  if(call.servico_origem!=='app')return `${serviceLabels[call.servico_origem]||call.servico_origem} → ${destination}`;
  // O evento identifica o Sicoob mesmo após trocar de tela ou receber uma resposta tardia.
  const fromSicoob=call.endpoint.split('?')[0]==='/external/banco-externo/v1/emprestimos/contratar';
  return fromSicoob?`App Sicoob → ${destination}`:destination;
}
function projectHTTPFlow(){
  const validId=value=>typeof value==='string'&&/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(value);
  const events=[...new Map(state.events.filter(call=>{
    const meta=call.response?.meta||call;
    return call.formato==='HTTP_CALL_V1'&&call.interacao_id===flowContext.interaction&&validId(call.call_id)&&
      (!meta.sessao_id||meta.sessao_id===flowContext.session)&&(!meta.conta_id||meta.conta_id===flowContext.account);
  }).map(call=>[call.call_id,call])).values()].sort((a,b)=>a.ordem_inicio-b.ordem_inicio);
  const byId=new Map(events.map(call=>[call.call_id,call])),parents=new Map(),ordered=[];
  for(const call of events){
    const parent=byId.get(call.parent_call_id);
    if(parent&&parent!==call&&call.servico_origem!=='app'&&parent.servico_destino===call.servico_origem)parents.set(call.call_id,parent.call_id);
  }
  // Um trace parcial ou malformado nunca deve causar recursão infinita nem inventar uma raiz chamadora.
  const checked=new Map();
  for(const call of events){
    const path=[],seen=new Set();let id=call.call_id;
    while(parents.has(id)&&!checked.has(id)&&!seen.has(id)){seen.add(id);path.push(id);id=parents.get(id);}
    const valid=!seen.has(id)&&checked.get(id)!==false;
    for(const key of path)checked.set(key,valid);
  }
  for(const [key,valid] of checked)if(!valid)parents.delete(key);
  const children=new Map();for(const call of events){const parent=parents.get(call.call_id)||null;if(!children.has(parent))children.set(parent,[]);children.get(parent).push(call);}
  const stack=(children.get(null)||[]).map(call=>({call,depth:0})).reverse();
  while(stack.length){
    const {call,depth}=stack.pop();
    const status=call.estado==='INICIADO'?'EM_ANDAMENTO':call.status_http>=400||call.erro_transporte?'BLOQUEADO':'PASSOU';
    const transport=call.status_http===null?(call.erro_transporte?'Sem resposta HTTP · '+call.erro_transporte:'Em andamento'):'HTTP '+call.status_http+' · '+call.duracao_ms+' ms';
    const decision=call.response?.motor_decisao?.resultado==='NEGADO'?' · Decisão NEGADO':'';
    ordered.push({key:call.call_id,parent:call.parent_call_id,linkedParent:parents.get(call.call_id)||null,depth,status,
      title:flowCallTitle(call),
      description:`${call.metodo} ${call.endpoint} · ${transport}${decision}`,call});
    for(const child of [...(children.get(call.call_id)||[])].reverse())stack.push({call:child,depth:depth+1});
  }
  return ordered;
}
function paintLocalFlow(){
  reconcileFlow([]);
}
function paintFlow(response=null){
  if(!flowContext){if(state.flowMode==='LOCAL')localFlow('Abertura do app');return;}
  if(state.flowMode==='LOCAL'){paintLocalFlow();return;}
  if(response)state.flowResponse=response;
  reconcileFlow(projectHTTPFlow());
}
flowMotion.addEventListener('change',()=>{if(flowContext)paintFlow();});
async function readEvents(correlation,generation=flowContext?.id){
  if(!state.session||!flowCurrent(generation,correlation))return;
  const context=flowContext;
  try{
    const response=await fetch(new URL(`api/v1/observabilidade/interacoes/${context.interaction}/chamadas`,new URL('.',location.href)),{headers:{'X-Demo-Session-ID':context.session||state.session,'X-Conta-ID':context.account}});
    if(!response.ok)throw new Error('Trace indisponível');
    const body=await response.json();if(!Array.isArray(body.dados?.itens))throw new Error('Trace inválido');
    if(!flowCurrent(generation,correlation))return;
    // Uma resposta de polling atrasada não regride uma chamada já concluída para pendente.
    const merged=new Map(state.events.map(call=>[call.call_id,call]));
    for(const call of body.dados.itens){const prior=merged.get(call.call_id);if(prior&&prior.estado!=='INICIADO'&&call.estado==='INICIADO')continue;merged.set(call.call_id,call);}
    state.events=[...merged.values()].sort((a,b)=>a.ordem_inicio-b.ordem_inicio);context.traceUnavailable=false;
    for(const call of state.events)if(call.response!==null&&call.response!==undefined)remember({callId:call.call_id,path:call.endpoint,method:call.metodo,request:call.request,response:call.response,status:call.status_http,elapsed:call.duracao_ms,...traceBodyPresence(call)});
    paintFlow();
  }catch(error){if(flowCurrent(generation,correlation)){context.traceUnavailable=true;paintFlow();}console.debug('Trace indisponível',error);}
}
function traceBodyPresence(call){
  // Nos contratos vigentes, GET/HEAD não enviam corpo. O trace pode conter {} normalizado pelo executor.
  return {hasRequestBody:!['GET','HEAD'].includes(call.metodo)&&call.request!==null&&call.request!==undefined,
    hasResponseBody:call.response!==null&&call.response!==undefined};
}
function inspectFlowCall(target){
  const call=state.events.find(item=>item.call_id===target.dataset.callId);
  if(!call||call.response===null||call.response===undefined)return;
  const captured=state.history.find(item=>item.callId===call.call_id)||traceBodyPresence(call);
  xrayRevision++;showHTTP(call.endpoint,call.metodo,call.request,call.response,call.status_http,call.duracao_ms,captured);
}
$('#flow-blocks').addEventListener('click',event=>{const target=event.target.closest('[data-call-id]');if(target)inspectFlowCall(target);});
$('#flow-blocks').addEventListener('keydown',event=>{if(['Enter',' '].includes(event.key)&&event.target.dataset.callId){event.preventDefault();inspectFlowCall(event.target);}});
// Presentation origin is local to the UI; it never changes server audit policy.
async function api(path,method='GET',body=null,key=null,technical=false,presentation='SIMULADOR'){
  const correlation=uuid(),headers={'X-Correlation-ID':correlation,'X-Conta-ID':state.account};if(state.session)headers['X-Demo-Session-ID']=state.session;if(body!==null)headers['Content-Type']='application/json';if(key)headers['Idempotency-Key']=key;
  const selection=technical?null:++xrayRevision;
  // Opções atualizam o Raio-X sem substituir o Fluxo da ação do apresentador.
  const tracksFlow=!technical&&presentation==='SIMULADOR';
  if(tracksFlow){
    if(!flowContext||flowContext.account!==state.account||flowContext.session!==state.session)localFlow('Interação com o simulador');
    flowContext.mode='HTTP';flowContext.path='/'+path.replace(/^\//,'');flowContext.correlation=correlation;
    state.flowMode='HTTP';state.activeCorrelation=correlation;headers['X-Interacao-ID']=flowContext.interaction;
  }
  const generation=tracksFlow?flowContext.id:null;
  const timer=tracksFlow?setInterval(()=>readEvents(correlation,generation),100):null;
  if(timer!==null)flowPollTimers.add(timer);
  const started=performance.now();
  try{
    const response=await fetch(new URL(path.replace(/^\//,''),new URL('.',location.href)),{method,headers,body:body===null?undefined:JSON.stringify(body)});
    const raw=await response.text(),hasResponseBody=raw.length>0;
    const document=hasResponseBody?JSON.parse(raw):undefined,elapsed=performance.now()-started;
    const presence={hasRequestBody:body!==null,hasResponseBody};
    if(!technical){
      remember({callId:response.headers.get('X-Call-ID'),path:'/'+path.replace(/^\//,''),method,request:body,response:document,status:response.status,elapsed,...presence});
      if(selection===xrayRevision)showHTTP('/'+path.replace(/^\//,''),method,body,document,response.status,elapsed,presence);
      if(tracksFlow&&flowCurrent(generation,correlation)){
        paintFlow(document);
        await readEvents(correlation,generation);
      }
    }
    return {ok:response.ok,body:document,data:document?.dados,status:response.status};
  }catch(error){
    if(tracksFlow&&flowCurrent(generation,correlation)){flowContext.failure='Falha de rede; sem resposta HTTP.';paintFlow();}
    toast('Não foi possível acessar o simulador. Verifique se o servidor está ativo.');throw error;
  }finally{clearInterval(timer);flowPollTimers.delete(timer);}
}
function inspectAPI(path,method='GET',body=null,key=null){return api(path,method,body,key,false,'INSPECAO');}

// O aviso pertence à conta/sessão e à navegação que o abriu, nunca a uma autorização global.
const offerNotice={generation:0,returnFocus:null};
function phoneContext(){return {session:state.session,account:state.account,screen:state.screen,revision:presenterRevision,generation:offerNotice.generation};}
function currentPhoneContext(context){return context.session===state.session&&context.account===state.account&&context.screen===state.screen&&context.revision===presenterRevision&&context.generation===offerNotice.generation;}
function closeOfferNotice(restore=true){
  const wasOpen=!$('#offer-notice').hidden,focus=offerNotice.returnFocus;
  offerNotice.generation++;offerNotice.returnFocus=null;$('#offer-notice').hidden=true;
  $('#screen').inert=false;$('#home-menu').inert=false;
  if(restore&&wasOpen&&!$('dialog[open]')){
    const fallback=$('#screen [data-action=preferences]')||$('#screen button');
    (focus?.isConnected&&focus.getClientRects().length?focus:fallback)?.focus();
  }
}
function showOfferNotice(){
  if(!$('#offer-notice').hidden)return;
  closeOfferNotice(false);offerNotice.returnFocus=document.activeElement.closest('#phone button');
  $('#offer-notice').hidden=false;$('#screen').inert=true;$('#home-menu').inert=true;
  if(!$('dialog[open]'))$('#offer-notice-continue').focus();
}
function go(scene,push=true){closeOfferNotice(false);if(push&&state.screen!==scene)state.stack.push(state.screen);state.screen=scene;render();}
function back(){if(!$('#offer-notice').hidden)return closeOfferNotice();if(state.screen==='login'){state.stack=[];go('desktop',false);}else go(state.stack.pop()||'login',false);}
function render(){for(const chart of state.charts)chart.destroy();state.charts=[];if(!['desktop','sicoob'].includes(state.screen))state.lastBanestes=state.screen;$('#phone').classList.toggle('dark',['login','desktop','sicoob'].includes(state.screen));$('#screen').innerHTML=screens[state.screen]();$('#home-menu').hidden=state.screen!=='home';$('#screen').scrollTop=0;requestAnimationFrame(()=>{if(state.screen==='debts')drawCharts();});if(state.flowMode==='LOCAL')paintFlow();}
const screens={
  login(){const a=account();return `<section class="login-screen" style="background-image:url('${assets.login}')"><div class="login-top"><img src="${assets.logo}" alt="Banestes"></div><div class="login-card"><div class="avatar">${esc(a.iniciais)}</div><div class="login-details"><strong>Olá, ${esc(a.nome_ficticio)}</strong><small>Ag: ${esc(a.agencia_mascarada)}<br>Conta: ${esc(a.conta_mascarada)}</small></div><div class="login-actions">${button('enter','Entrar','')}${button('accounts','Trocar','')}</div></div><div class="login-footer"><button data-action="accounts"><b aria-hidden="true">⇄</b>Alterar conta</button><button data-action="login-pix"><b aria-hidden="true">◇</b>Pix</button></div></section>`;},
  desktop(){const now=new Date();return `<section class="desktop-screen" style="background-image:url('${assets.desktop}')"><div class="desktop-clock">${now.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'})}</div><div class="desktop-date">${esc(now.toLocaleDateString('pt-BR',{weekday:'long',day:'numeric',month:'long'}))}</div><div class="desktop-apps"><button data-action="banestes"><img src="${assets.banestes}" alt="">Banestes</button><button data-action="sicoob"><img src="${assets.sicoob}" alt="">Banco Sicoob</button></div></section>`;},
  accounts(){return page('Alterar conta',`<h3>Escolha sua conta</h3>${state.accounts.map(a=>`<button class="account-option" data-account="${a.conta_id}"><span class="avatar">${esc(a.iniciais)}</span><span><strong>${esc(a.nome_ficticio)}</strong><small>${esc(a.perfil.replaceAll('_',' '))} · ${a.conta_id}</small></span></button>`).join('')}${hint('Todas as contas, valores e operações desta apresentação são fictícios.')}`);},
  preferences(){const p=state.preferences;return page('Preferências de Ofertas',`<h3>Você escolhe o que quer receber.</h3><p>Em atendimento às Resoluções BCB 602 e 603, escolha as modalidades sobre as quais deseja receber ofertas. Você pode recusar todas e alterar depois.</p><form data-form="preferences">${Object.entries(labels).map(([key,label])=>`<label class="check"><input type="checkbox" name="${key}" ${p?.modalidades[key]?'checked':''}>${esc(label)}</label>`).join('')}<hr class="divider"><label class="check"><input type="checkbox" name="pix" ${p?.ofertas_credito_pix?'checked':''}>Quero receber ofertas de crédito no Pix.</label>${hint('Cartão e empréstimo no Pix dependem desta autorização e da avaliação de capacidade. O empréstimo também exige a modalidade Crédito pessoal autorizada.')}${button('','Salvar minhas escolhas','primary','type="submit"')}</form>`);},
  preferenceConfirmation(){return page('Preferências salvas',`<div class="result-icon">✓</div><h3 class="center">Suas escolhas estão salvas.</h3><p>Para alterar a qualquer momento, acesse:</p>${callout('Início → Preferências de Ofertas')}${button('home','Ir para o início')}`);},
  home(){
    const a=account();
    return `<section class="home-screen">
      <header class="home-top"><div class="avatar">${esc(a.iniciais)}</div><div class="identity"><strong>${esc(a.nome_ficticio)}</strong><small>Ag 900 · Conta ${esc(a.conta_mascarada)}</small></div><button data-action="logout" aria-label="Sair">⇥</button></header>
      <div class="balance"><small>Conta corrente</small><div><strong>${state.hiddenBalance?'R$ •••••':money(a.saldo_brl)}</strong><button data-action="eye" aria-label="Ocultar ou exibir saldo">◉</button></div></div>
      <nav class="quick-actions" aria-label="Atalhos da conta">
        <button data-action="pix"><i aria-hidden="true">◇</i><span>Pix</span></button>
        ${order.filter(p=>p!=='SAQUE_FGTS').map((p,i)=>`<button data-product="${p}" aria-label="${esc(labels[p])}"><i aria-hidden="true">${['◷','⇄','▤','⌂','♧','▱'][i]}</i><span>${esc(labels[p])}</span></button>`).join('')}
        <button data-action="preferences"><i aria-hidden="true">☷</i><span>Preferências de Ofertas</span></button>
      </nav>
      <button class="debt-banner" data-action="debts"><small>SEU BEM-ESTAR FINANCEIRO</small><strong>Painel de Dívidas</strong><span>Conheça suas dívidas e planeje seus próximos passos.</span><b>↗</b></button>
    </section>`;
  },
  menu(){
    return heading('Menu')+`<div class="menu-body"><button class="menu-row" data-product="SAQUE_FGTS"><i aria-hidden="true">◇</i><span>Saque FGTS</span><b aria-hidden="true">›</b></button></div>`;
  },
  loans(){return page('Empréstimos',`<h3>Como podemos ajudar?</h3>${loanRows()}${button('contracts','Minhas operações e parcelas','secondary')}${hint('Taxas e elegibilidade fictícias. Cada simulação avalia sua situação atual e futura.')}`);},
  openFinance(){return page(state.afterConsent==='pix'?'Autorizar consulta':'Painel de Dívidas',`<h3>${state.afterConsent==='pix'?'Avaliar sua capacidade no Pix':'Suas dívidas, em um só lugar.'}</h3><p>Com sua autorização, vamos conectar as fontes simuladas Open Finance e SCR e reunir suas operações com as do Banestes.</p>${callout('Usaremos os dados para mostrar dívidas, parcelas e capacidade de pagamento. Você pode revogar a autorização no próprio Painel.')}${hint('Somente fontes locais e dados fictícios. A consulta SCR nesta demonstração não representa uma autorização jurídica de acesso real.')}${button('authorize-of','Autorizar e continuar')}${button('refuse-of','Agora não','secondary')}`);},
  debts(){const d=state.debts;if(!d)return page('Painel de Dívidas','<p>Consultando suas dívidas…</p>');return page('Painel de Dívidas',`<span class="flag ${d.flag_vulnerabilidade_semantica}">Vulnerabilidade ${d.flag_vulnerabilidade_semantica}</span><div class="metric-grid">${metric('Dívida total consolidada',money(d.divida_total_consolidada_brl),'wide')}${metric('Parcelas por mês',money(d.parcela_mensal_consolidada_brl))}${metric('Renda comprometida',pct(d.indice_comprometimento_renda_pct))}${metric('Exposição externa',pct(d.exposicao_externa_pct))}${metric('Parcela segura disponível',money(d.margem_segura_disponivel_brl))}</div>${d.flag_vulnerabilidade_semantica==='ALTA'?callout('Sua situação precisa de atenção. Novos créditos estão indisponíveis na política desta demonstração. Consulte opções de orientação e reorganização.','warning'):''}<div class="chart-card"><h4>Evolução mensal das dívidas</h4><canvas id="evolution-chart" aria-label="Evolução das dívidas" role="img"></canvas><div id="evolution-fallback"></div>${hint('Histórico fictício · linha tracejada indica projeção.')}<details><summary class="hint">Ver valores mensais</summary>${d.evolucao_mensal.map(r=>`<p>${esc(r.competencia)} · ${esc(r.tipo)}: ${money(r.divida_total_brl)}</p>`).join('')}</details></div><div class="chart-card"><h4>Por instituição</h4><canvas id="institution-chart" aria-label="Dívida por instituição" role="img"></canvas><div id="institution-fallback"></div>${d.por_instituicao.map(r=>`<p>${esc(r.nome)} · ${money(r.divida_total_brl)} (${pct(r.participacao_pct)})</p>`).join('')}</div><h3>Contratos consolidados</h3>${d.contratos.map(c=>`<article class="contract-item"><strong>${esc(c.instituicao_nome)}</strong><small>${esc(c.modalidade==='CARTAO_PIX'?'Cartão no Pix':labels[c.modalidade])} · ${money(c.saldo_devedor_brl)}</small><small>Parcela ${money(c.parcela_mensal_brl)} · ${esc(c.fontes.join(' + '))}</small><button ${c.modalidade==='CARTAO_PIX'?'data-card-parcels':'data-installments'}="${c.contrato_id}">Visualizar parcelas ›</button></article>`).join('')}${hint('Atualizado em '+new Date(d.atualizado_em).toLocaleString('pt-BR'))}${button('loans','Simular uma operação','secondary')}${button('revoke-of','Revogar conexão de fontes','danger-button')}`);},
  credit(){const p=state.rules?.produtos.find(p=>p.produto_id===state.product);return page('Operações de Crédito',`<h3>${esc(labels[state.product])}</h3><p>Veja como uma nova parcela pode impactar sua renda.</p><form data-form="simulate"><label>Valor desejado (R$)<input name="amount" type="number" step="0.01" min="100" max="1000000" value="${state.loanAmount}" ${state.pixContext?'readonly':''} required></label><label>Prazo em meses<input name="months" type="number" min="${p?.prazo_min||1}" max="${p?.prazo_max||120}" value="${state.loanMonths}" required></label>${hint(`Taxa demonstrativa: ${pct(Number(p?.taxa_mensal_decimal||.03)*100)} ao mês. Sem IOF, seguros ou tarifas. Cronograma mensal simplificado.`)}${button('','Simular','primary','type="submit"')}</form>`);},
  simulation(){const s=state.simulation;if(!s?.aprovada)return screens.denied();return page('Sua simulação',`<h3>${esc(labels[state.product])}</h3><div class="data-list"><div><span>Valor</span><strong>${money(s.valor_brl)}</strong></div><div><span>Parcelas</span><strong>${s.prazo_meses} × ${money(s.parcela_brl)}</strong></div><div><span>Taxa mensal</span><strong>${pct(s.taxa_mensal_pct)}</strong></div><div><span>Custo total simulado</span><strong>${money(s.custo_total_simulado_brl)}</strong></div></div>${beforeAfter(s)}${s.exige_ciencia_alerta?callout('Você tem uma reserva financeira. Compare o custo deste crédito com alternativas antes de contratar.','warning'):''}<form data-form="contract"><label class="check"><input name="terms" type="checkbox" required>Li e aceito as condições desta operação fictícia.</label>${s.exige_ciencia_alerta?'<label class="check"><input name="alert" type="checkbox" required>Estou ciente do alerta de adequação.</label>':''}${hint('IOF, seguros e tarifas não estão incluídos. Esta simulação não corresponde ao CET regulatório completo.')}${button('',state.pixContext?'Confirmar Pix com crédito':'Contratar','primary','type="submit"')}</form>${button('credit','Alterar simulação','secondary')}`);},
  denied(){const response=state.denial?.body;const message=response?.dados?.motivos?.map(m=>m.mensagem).join(' ')||response?.erro?.mensagem||'A operação não foi aprovada.';return page('Avaliação da operação',`<div class="result-icon error">!</div><h3>Vamos cuidar da sua capacidade.</h3>${callout(message,'error')}${beforeAfter(response?.motor_decisao?.prospectiva||{})}${button('credit','Reduzir valor e simular','secondary')}${button('debts','Ver Painel de Dívidas','secondary')}`);},
  success(){return page(state.successTitle||'Operação concluída',`<div class="result-icon">✓</div><h3 class="center">${esc(state.successTitle||'Operação concluída')}</h3>${callout(state.successMessage||'Operação fictícia registrada com sucesso.','success')}${state.lastContract?button('last-installments','Visualizar parcelas','secondary'):''}${state.lastCard?button('last-card-parcels','Visualizar parcelas do cartão','secondary'):''}${button('home','Voltar ao início')}`);},
  contracts(){return page('Minhas operações',`${(state.contracts||[]).map(c=>`<article class="contract-item"><strong>${esc(labels[c.modalidade])}</strong><small>${esc(c.instituicao_id)} · ${money(c.principal_brl)}</small><small>${c.prazo_meses} parcelas · ${money(c.parcela_mensal_brl)} por mês</small><button data-installments="${c.contrato_id}">Visualizar parcelas ›</button></article>`).join('')}${(state.cardOperations||[]).map(c=>`<article class="contract-item"><strong>Cartão no Pix</strong><small>Valor do Pix ${money(c.valor_pix_brl)} · total ${money(c.total_financiado_brl)}</small><small>${c.prazo_meses} parcelas</small><button data-card-parcels="${c.operacao_cartao_id}">Visualizar parcelas do cartão ›</button></article>`).join('')}`);},
  installments(){return page('Parcelas do contrato',`${hint('Cronograma fictício. Custo total simulado: '+money(state.installments?.custo_total_simulado_brl))}${(state.installments?.parcelas||[]).map(p=>`<div class="contract-item"><strong>Parcela ${p.numero} · ${money(p.valor_brl)}</strong><small>Vencimento ${esc(p.vencimento)} · ${esc(p.status)}</small><small>Amortização ${money(p.amortizacao_brl)} · Juros ${money(p.juros_brl)}</small></div>`).join('')}`);},
  pix(){return page('Pix',`<h3>Para quem você quer enviar?</h3><form data-form="pix-query"><label>Chave Pix fictícia<input name="key" type="text" value="${defaultPixCNPJ}" maxlength="100" required></label><label>Valor (R$)<input name="amount" type="number" min="0.01" max="1000000" step="0.01" value="50" required></label>${button('','Continuar','primary','type="submit"')}</form>`);},
  recipient(){const q=state.query;return page('Confirmar destinatário',`<h3>É para esta pessoa?</h3><div class="recipient-card"><strong>${esc(q.destinatario.nome_ficticio)}</strong><small>${esc(q.destinatario.documento_mascarado_ficticio)}</small><small>${esc(q.destinatario.instituicao_ficticia)}</small><strong>${money(q.valor_brl)}</strong></div>${button('confirm-recipient','Sim, confirmar destinatário')}${button('pix','Conferir a chave','secondary')}`);},
  payment(){const names={SALDO:'Saldo da conta',CARTAO:'Cartão de crédito — à vista ou parcelado',CREDITO:'Empréstimo para pagar o Pix'};return page('Forma de pagamento',`<h3>Como deseja pagar?</h3><p>${esc(state.query.destinatario.nome_ficticio)} · ${money(state.query.valor_brl)}</p>${(state.forms?.formas||[]).map(f=>`<button class="payment-choice" data-payment="${f.tipo}"><strong>${names[f.tipo]}</strong><small>${f.tipo==='SALDO'?'Saldo disponível: '+money(f.saldo_brl):f.tipo==='CARTAO'?'Limite disponível: '+money(f.limite_disponivel_brl):'Simule prazo, custos e parcelas do empréstimo.'}</small></button>`).join('')}${Object.entries(state.forms?.motivos_por_instrumento||{}).map(([type,reason])=>callout(`${type==='CARTAO'?'Cartão':'Empréstimo'}: ${reason.mensagem}`,reason.indisponibilidade_tecnica?'warning':'')).join('')}${state.forms?.autorizar_fontes?button('pix-authorize','Autorizar consulta para avaliação','secondary'):''}`);},
  card(){return page('Cartão no Pix',`<h3>Escolha o parcelamento</h3><p>${esc(state.query.destinatario.nome_ficticio)} · ${money(state.query.valor_brl)}</p><form data-form="card-simulate"><label>Parcelas<select name="months">${Array.from({length:Math.min(12,Math.round(state.query.valor_brl*100))},(_,i)=>`<option value="${i+1}">${i+1===1?'1 × — à vista':(i+1)+' parcelas'}</option>`).join('')}</select></label>${button('','Simular cartão','primary','type="submit"')}</form>${hint('Confira os custos calculados antes de confirmar o Pix.')}`);},
  cardQuote(){const q=state.cardQuote;if(!q)return screens.card();return page('Simulação do cartão',`<h3>${q.aprovada?'Confira as condições':'Avaliação do cartão'}</h3><div class="data-list"><div><span>Valor do Pix</span><strong>${money(q.valor_pix_brl)}</strong></div><div><span>Parcelamento</span><strong>${q.prazo_meses} × até ${money(q.parcela_maxima_brl)}</strong></div><div><span>Taxa mensal</span><strong>${pct(Number(q.taxa_mensal_decimal)*100)}</strong></div><div><span>Juros</span><strong>${money(q.juros_brl)}</strong></div><div><span>Total financiado</span><strong>${money(q.total_financiado_brl)}</strong></div><div><span>Limite antes → depois</span><strong>${money(q.limite.limite_disponivel_brl)} → ${money(q.limite_apos_brl)}</strong></div></div>${beforeAfter(q)}${q.motivos.map(r=>callout(r.mensagem,'warning')).join('')}${hint('Taxa demonstrativa. IOF, seguros e tarifas não modelados; não representa o CET completo.')}${q.aprovada?`<form data-form="card-pay"><label class="check"><input name="terms" type="checkbox" required>Li e aceito os custos e as condições do cartão.</label>${button('','Confirmar Pix no cartão','primary','type="submit"')}</form>`:''}${button('card','Alterar parcelamento','secondary')}`);},
  cardPending(){return page('Verificar Pix',`<h3>Conclusão em verificação</h3>${callout('Não faça outro pagamento. Vamos consultar o resultado desta operação e concluir as parcelas correspondentes.','warning')}${button('card-reconcile','Verificar conclusão')}`);},
  cardParcels(){const p=state.cardParcels;return page('Parcelas do cartão',`${hint('Limite disponível: '+money(p.limite.limite_disponivel_brl))}${hint('Total financiado: '+money(p.operacao.total_financiado_brl))}${p.parcelas.map(r=>`<article class="contract-item"><strong>Parcela ${r.numero} · ${money(r.valor_brl)}</strong><small>Fatura ${esc(r.competencia_fatura)} · vencimento ${esc(r.vencimento)}</small><small>Principal ${money(r.principal_brl)} · Juros ${money(r.juros_brl)}</small></article>`).join('')}`);},
  pixConfirm(){return page('Confirmar Pix',`<h3>Confira antes de confirmar.</h3><div class="recipient-card"><strong>${esc(state.query.destinatario.nome_ficticio)}</strong><small>Forma de pagamento: saldo da conta</small><strong>${money(state.query.valor_brl)}</strong></div>${button('pay-balance','Confirmar Pix')}${button('back','Voltar','secondary')}`);},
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
async function openPreferences(){
  const context=phoneContext(),r=await api(`api/v1/consentimentos/ofertas/${state.account}`);
  if(!currentPhoneContext(context))return false;
  if(!r.ok){toast(r.body?.erro?.mensagem||'Não foi possível consultar as preferências. Tente novamente.',true);return false;}
  state.preferences=r.data;state.preferencesPending=r.data.versao===0;go('preferences');
  $('#screen [data-form=preferences] input')?.focus();return true;
}
async function enterBanestes(){
  const context=phoneContext(),r=await api('api/v1/sessao/entrar','POST',{conta_id:state.account});
  if(!currentPhoneContext(context)||!r.ok)return;
  state.preferencesPending=r.data.preferencias_pendentes;state.preferences=null;state.stack=[];go('home',false);
  if(state.preferencesPending)showOfferNotice();
}
async function initialPreferencesReady(){
  if(state.preferencesPending===null){
    const context=phoneContext(),r=await api(`api/v1/consentimentos/ofertas/${state.account}`);
    if(!currentPhoneContext(context))return false;
    if(!r.ok){toast(r.body?.erro?.mensagem||'Não foi possível consultar as preferências. Tente novamente.',true);return false;}
    state.preferences=r.data;state.preferencesPending=r.data.versao===0;
  }
  if(state.preferencesPending){showOfferNotice();return false;}
  return true;
}
async function needConsent(destination){const context=phoneContext(),r=await api(`api/v1/consentimentos/open-finance/${state.account}`);if(!currentPhoneContext(context)||!r.ok)return false;state.consent=r.data;if(r.data.status!=='AUTORIZADO'){state.afterConsent=destination;go('openFinance');return false;}return true;}
async function openDebts(){
  if(!await needConsent('debts'))return;
  const r=await api(`api/v1/capacidades/painel-dividas/${state.account}?consumidor=APP_PF_BANESTES`);
  if(r.ok){state.debtFailure=null;state.debts=r.data;state.revision=r.body.arquitetura_dados.revisao_dados;go('debts',state.screen!=='openFinance');}
  else{state.debtFailure=r.body.erro.mensagem;if(state.screen==='debts'){render();$('#screen .phone-body').insertAdjacentHTML('afterbegin',callout('Exibição anterior: '+state.debtFailure,'warning'));}toast(r.body.erro.mensagem,true);}
}
async function startLoan(product,pix=false){const context=phoneContext();if(!await initialPreferencesReady()||!currentPhoneContext(context))return;state.product=product;state.pixContext=pix;state.loanAmount=pix?state.query.valor_brl:1000;state.loanMonths=Math.max(12,state.rules?.produtos.find(p=>p.produto_id===product)?.prazo_min||1);if(await needConsent('credit'))go('credit');}
async function loadInstallments(id){const r=await api(`api/v1/emprestimos/contratos/${id}/parcelas`);if(r.ok){state.installments=r.data;go('installments');}else toast(r.body.erro.mensagem,true);}
function success(title,message,contract=null,card=null){state.lastCard=card;state.successTitle=title;state.successMessage=message;state.lastContract=contract;go('success');}
function deny(r){state.denial=r;go('denied');}
// Consentimento contextual conserva a mesma consulta e nunca efetiva um pagamento.
async function refreshPixForms(){
  const query=state.query,context=state.pixConsentContext;
  if(!query||(context&&(context.account!==state.account||context.session!==state.session||context.query!==query.consulta_id))){state.afterConsent='debts';return go('pix',false);}
  const r=await api(`api/v1/pix/${query.consulta_id}/formas-pagamento`);
  if(state.query!==query)return;
  if(r.ok){state.forms=r.data;go('payment',false);}
  else{toast(r.body.erro.mensagem,true);if(r.status===409){state.query=null;state.forms=null;go('pix',false);}}
}
async function loadCardParcels(identifier){const context=pixContextSnapshot();const r=await api(`api/v1/cartoes/operacoes-pix/${identifier}/parcelas`);if(!samePixContext(context))return;if(r.ok){state.cardParcels=r.data;go('cardParcels');}else toast(r.body.erro.mensagem,true);}
function pendingKey(){return `banestes-pix-pendente:${state.session}:${state.account}`;}
function readPendingPix(){try{return JSON.parse(localStorage.getItem(pendingKey())||'null');}catch{return null;}}
function rememberPendingPix(value){state.pendingPix=value;try{if(value)localStorage.setItem(pendingKey(),JSON.stringify(value));else localStorage.removeItem(pendingKey());}catch{}}
function pixContextSnapshot(){return {account:state.account,session:state.session};}
function samePixContext(context){return context.account===state.account&&context.session===state.session;}
async function cardResult(r,context){
  if(context&&!samePixContext(context))return;
  if(r.status===202){rememberPendingPix({...state.pendingPix,consulta_id:r.data.consulta_id});go('cardPending');}
  else if(r.ok){rememberPendingPix(null);state.debts=null;success('Pix no cartão confirmado',`${money(r.data.valor_recebido_brl)} registrados integralmente para o destinatário.`,null,r.data.operacao_cartao_id);}
  else if(r.status>=500){go('cardPending');}
  else{toast(r.body.erro.mensagem,true);if(r.body.erro.codigo!=='IDEMPOTENCIA_CONFLITANTE')rememberPendingPix(null);if(r.body.erro.codigo==='OPERACAO_CANCELADA'){state.query=null;go('pix',false);}}
}
const actions={back,accounts:()=>go('accounts'),home:async()=>{await refreshAccounts();state.stack=[];go('home',false);},enter:enterBanestes,'login-pix':async()=>{await actions.enter();toast('Acesse Pix pelos atalhos da Home.',true);},banestes:async()=>{if(state.lastBanestes==='debts')await openDebts();else go(state.lastBanestes||'login');},sicoob:()=>go('sicoob'),logout:()=>{state.stack=[];state.pixContext=false;go('login',false);},eye:()=>{state.hiddenBalance=!state.hiddenBalance;render();},menu:()=>go('menu'),'expand-loans':()=>{state.menuExpanded=!state.menuExpanded;render();},loans:()=>{state.pixContext=false;go('loans');},credit:async()=>{if(await initialPreferencesReady())go('credit');},preferences:openPreferences,debts:openDebts,pix:()=>{state.pixContext=false;const pending=readPendingPix();if(pending){state.pendingPix=pending;go('cardPending');}else go('pix');},'authorize-of':async()=>{const r=await api(`api/v1/consentimentos/open-finance/${state.account}`,'POST',{autorizar:true,texto_versao:'OF-1',versao_esperada:state.consent?.versao||0});if(r.ok){state.consent=r.data;if(state.afterConsent==='credit')go('credit',false);else if(state.afterConsent==='pix')await refreshPixForms();else await openDebts();}},'refuse-of':async()=>{await api(`api/v1/consentimentos/open-finance/${state.account}`,'POST',{autorizar:false,texto_versao:'OF-1',versao_esperada:state.consent?.versao||0});if(state.afterConsent==='pix')await refreshPixForms();else go('home');},'revoke-of':async()=>{const r=await api(`api/v1/consentimentos/open-finance/${state.account}?versao_esperada=${state.consent.versao}`,'DELETE');if(r.ok){state.debts=null;state.consent=r.data;go('openFinance');}},contracts:async()=>{const r=await api(`api/v1/emprestimos/${state.account}`);if(r.ok){state.contracts=r.data.itens;go('contracts');}},'last-installments':()=>loadInstallments(state.lastContract),'confirm-recipient':async()=>{const r=await api('api/v1/pix/destinatarios/confirmar','POST',{conta_id:state.account,consulta_id:state.query.consulta_id,confirmo_destinatario:true});if(!r.ok)return toast(r.body.erro.mensagem,true);const forms=await api(`api/v1/pix/${state.query.consulta_id}/formas-pagamento`);if(forms.ok){state.forms=forms.data;go('payment');}},'pay-balance':async()=>{const r=await api('api/v1/pix/confirmar','POST',{conta_id:state.account,consulta_id:state.query.consulta_id,forma_pagamento:'SALDO',tipo_pix:'IMEDIATO'},state.paymentKey||=(uuid()));if(r.ok){await refreshAccounts();success('Pix confirmado',`${money(r.data.valor_recebido_brl)} registrados integralmente para ${state.query.destinatario.nome_ficticio}, no ambiente fictício.`);}else toast(r.body.erro.mensagem,true);}};
Object.assign(actions,{
  card:async()=>{if(await initialPreferencesReady())go('card');},
  'pix-authorize':async()=>{state.pixConsentContext={session:state.session,account:state.account,query:state.query.consulta_id};state.afterConsent='pix';if(await needConsent('pix'))await refreshPixForms();},
  'last-card-parcels':()=>loadCardParcels(state.lastCard),
  'card-reconcile':async()=>{if(state.reconciling)return;state.reconciling=true;const context=pixContextSnapshot();try{const p=state.pendingPix;if(p){let r=await api(`api/v1/pix/${p.consulta_id}/reconciliar`,'POST');if(!samePixContext(context))return;if(r.status===404&&p.body&&p.key)r=await api('api/v1/pix/confirmar','POST',p.body,p.key);await cardResult(r,context);}}catch{if(samePixContext(context))go('cardPending');}finally{state.reconciling=false;}},
  contracts:async()=>{const context=state.account;const loans=await api(`api/v1/emprestimos/${context}`);const cards=await api(`api/v1/cartoes/${context}/operacoes-pix`);if(state.account!==context)return;if(loans.ok&&cards.ok){state.contracts=loans.data.itens;state.cardOperations=cards.data.itens;go('contracts');}}
});
const forms={
 async 'card-simulate'(form){const query=state.query;const r=await api('api/v1/cartoes/pix/simular','POST',{conta_id:state.account,consulta_id:query.consulta_id,valor_brl:query.valor_brl,prazo_meses:Number(form.elements.months.value)});if(state.query!==query)return;if(r.ok){state.cardQuote=r.data;state.cardPaymentKey=uuid();go('cardQuote');}else toast(r.body.erro.mensagem,true);},
 async 'card-pay'(form){
   if(!state.cardQuote?.aprovada)return;
   const context=pixContextSnapshot(),body={conta_id:state.account,consulta_id:state.query.consulta_id,forma_pagamento:'CARTAO',simulacao_cartao_id:state.cardQuote.simulacao_cartao_id,aceito_condicoes:form.elements.terms.checked};
   // Guardar antes do envio também cobre recarregamento/perda da resposta do navegador.
   rememberPendingPix({consulta_id:body.consulta_id,body,key:state.cardPaymentKey});
   try{await cardResult(await api('api/v1/pix/confirmar','POST',body,state.cardPaymentKey),context);}
   catch{if(samePixContext(context))go('cardPending');}
 },
 async preferences(form){const context=phoneContext();const body={versao_esperada:state.preferences.versao,texto_versao:'OFERTAS-1',modalidades:Object.fromEntries(Object.keys(labels).map(k=>[k,form.elements[k].checked])),ofertas_credito_pix:form.elements.pix.checked};const r=await api(`api/v1/consentimentos/ofertas/${state.account}`,'PUT',body);if(!currentPhoneContext(context))return;if(r.ok){state.preferences=r.data;state.preferencesPending=false;go('preferenceConfirmation');}else toast(r.body.erro.mensagem,true);},
 async simulate(form){
   if(!await initialPreferencesReady())return;
   state.loanAmount=Number(form.elements.amount.value);
   state.loanMonths=Number(form.elements.months.value);
   state.simulation=null;state.contractKey=null;
   const body={conta_id:state.account,modalidade:state.product,valor_brl:state.loanAmount,prazo_meses:state.loanMonths,canal:state.pixContext?'PIX':'SOLICITACAO_CLIENTE'};
   if(state.pixContext)body.consulta_pix_id=state.query.consulta_id;
   const r=await api('api/v1/emprestimos/simular','POST',body);
   // Uma avaliação pode responder 200 e negar o crédito; conferir também a decisão financeira.
   if(r.ok&&r.data?.aprovada===true&&['APROVADO','APROVADO_COM_ALERTA'].includes(r.data.resultado)){
     state.simulation=r.data;state.contractKey=uuid();go('simulation');
   }else deny(r);
 },
 async contract(form){if(!await initialPreferencesReady())return;if(!state.simulation?.aprovada)return toast('Refaça uma simulação aprovada antes de contratar.',true);const body={conta_id:state.account,simulacao_id:state.simulation.simulacao_id,aceito_condicoes:form.elements.terms.checked,ciencia_alerta:!!form.elements.alert?.checked};let path='api/v1/emprestimos/contratar';if(state.pixContext){path='api/v1/pix/confirmar';Object.assign(body,{consulta_id:state.query.consulta_id,forma_pagamento:'CREDITO',tipo_pix:'IMEDIATO'});}const r=await api(path,'POST',body,state.contractKey);if(r.ok){await refreshAccounts();success(state.pixContext?'Pix com crédito confirmado':'Crédito contratado','Operação e parcelas registradas com evidência de auditoria.',r.data.contrato_id);state.debts=null;}else deny(r);},
 async 'pix-query'(form){const r=await api('api/v1/pix/destinatarios/consultar','POST',{conta_id:state.account,chave_pix:form.elements.key.value,valor_brl:Number(form.elements.amount.value)});if(r.ok){state.query=r.data;state.paymentKey=uuid();go('recipient');}else toast(r.body.erro.mensagem,true);},
 async sicoob(form){const body={conta_id:state.account,valor_brl:Number(form.elements.amount.value),prazo_meses:Number(form.elements.months.value)};const r=await api('external/banco-externo/v1/emprestimos/contratar','POST',body,uuid());if(r.ok){state.externalMessage=`Crédito externo contratado: ${body.prazo_meses} × ${money(r.data.parcela_mensal_brl)}. A nova dívida já está disponível nas fontes simuladas. Use Multitarefa para voltar ao Banestes.`;state.debts=null;render();toast('Dívida externa registrada nas fontes OF e SCR.',true);}else toast(r.body.erro.mensagem,true);}
};
async function tool(name){closeHistory();if(name==='scenarios')return abrirCenarios();const generation=++toolGeneration;$('.tools').removeAttribute('open');const dialog=$('#tool-dialog');$('#dialog-content').textContent='Carregando…';$('#dialog-title').textContent={semantic:'Camada Semântica',rules:'Regras do Motor',audit:'Auditoria • 5 anos',reset:'Resetar demonstração'}[name];dialog.showModal();if(name==='reset'){$('#dialog-content').innerHTML='<p>Reiniciar as três contas e suas preferências? As evidências e sessões anteriores serão preservadas.</p><button class="primary" data-reset>Confirmar reinício</button>';return;}
  const path={semantic:'api/v1/capacidades/painel-dividas/catalogo/semantico',rules:'api/v1/motor/regras',audit:'api/v1/auditoria/evidencias?limite=20'}[name];const r=await inspectAPI(path);if(generation!==toolGeneration||!dialog.open)return;if(!r.ok){$('#dialog-content').textContent=r.body.erro.mensagem;return;}if(name==='semantic')$('#dialog-content').innerHTML=`<p>Fonte única · ${esc(r.data.versao)} · ${esc(r.data.proprietario)}</p>${r.data.metricas.map(m=>`<article class="dialog-row"><strong>${esc(m.nome)}</strong>${esc(m.formula)}<p>${esc(m.unidade)} · ${esc(m.granularidade)}</p></article>`).join('')}`;else if(name==='audit'){state.auditRows=r.data.itens;state.auditCursor=r.data.proximo_cursor;renderAudit();}else $('#dialog-content').innerHTML='<pre>'+esc(JSON.stringify(r.data,null,2))+'</pre>';
}
function renderAudit(){$('#dialog-content').innerHTML='<p>Evidências dos procedimentos regulatórios, com fundamento e prazo mínimo identificado. Consultas comuns não geram uma nova prova. O histórico anterior permanece preservado; marcos posteriores podem ampliar o prazo efetivo sem modificar o documento original.</p>'+state.auditRows.map(e=>`<details class="dialog-row"><summary>${esc(e.acao)} · ${e.http_status} · ${esc(e.conta_id||'—')}</summary><pre>${esc(JSON.stringify(e,null,2))}</pre></details>`).join('')+'<button class="secondary" data-more-audit>Carregar próximas evidências</button>';}
document.addEventListener('click',event=>{
 const target=event.target.closest('button,a,summary');
 if(!target||!target.closest('#phone, .offer-controls')||target.closest('#offer-notice')||(!$('#offer-notice').hidden&&target.id==='android-back'))return;
 presenterRevision++;xrayRevision++;
 const action=target.getAttribute('aria-label')||target.textContent.trim();
 localFlow(action.slice(0,120)||'Interagir com o simulador');
},{capture:true});
document.addEventListener('click',async event=>{const target=event.target.closest('button,a');if(!target)return;try{
 if(target.id==='endpoint-path'){await openEndpointDocumentation(target);}
 else if(target.dataset.expandJson){openJSON(target.dataset.expandJson,target);}
 else if(target.hasAttribute('data-retry-doc')){documentationPromise=null;await openEndpointDocumentation(null,inspectionSnapshot);}
 else if(target.dataset.action&&actions[target.dataset.action]){await actions[target.dataset.action]();}
 else if(target.dataset.account){closeOfferNotice(false);state.preferencesPending=null;state.account=target.dataset.account;state.preferences=null;state.consent=null;state.debts=null;state.query=null;state.simulation=null;state.afterConsent='debts';state.cardQuote=null;state.lastCard=null;state.pendingPix=null;state.externalMessage=null;state.pixContext=false;state.stack=[];go('login',false);}
 else if(target.dataset.product){await startLoan(target.dataset.product);}
 else if(target.dataset.cardParcels){await loadCardParcels(target.dataset.cardParcels);}
 else if(target.dataset.installments){await loadInstallments(target.dataset.installments);}
 else if(target.dataset.payment){if(target.dataset.payment==='SALDO')go('pixConfirm');else if(await initialPreferencesReady()){if(target.dataset.payment==='CARTAO'){state.cardQuote=null;go('card');}else await startLoan('CREDITO_PESSOAL',true);}}
 else if(target.dataset.offer){const r=await api('api/v1/ofertas/disparar','POST',{conta_id:state.account,modalidade:target.dataset.offer});if(r.ok){toast(`${r.data.notificacao.titulo}: oferta autorizada.`,true);}else toast(r.body.erro.mensagem,true);}
 else if(target.dataset.tool){await tool(target.dataset.tool);}
 else if(target.dataset.history!==undefined){selectHistory(Number(target.dataset.history));}
 else if(target.hasAttribute('data-reset')){
   closeHistory();const previous=selectedHTTP&&structuredClone(selectedHTTP),revision=xrayRevision+1;
   const r=await inspectAPI('api/v1/demo/reset','POST',{confirmar:true},uuid());
   if(r.ok){
     presenterRevision++;closeOfferNotice(false);state.preferencesPending=null;clearFlow();state.session=r.data.nova_sessao_id;state.account='ACC-01';state.stack=[];state.preferences=null;state.consent=null;state.debts=null;state.externalMessage=null;state.pixContext=false;
     $('#tool-dialog').close();clearSessionHistory();clearXray();await refreshAccounts(true);go('login',false);toast('Nova sessão criada. Evidências anteriores preservadas.');
   }else if(xrayRevision===revision){
     // A tentativa recusada continua no histórico; a inspeção anterior permanece selecionada.
     if(previous)showHTTP(previous.path,previous.method,previous.request,previous.response,previous.status,previous.elapsed,previous);else clearXray();
     toast(r.body?.erro?.mensagem||'Não foi possível reiniciar a demonstração.');
   }
 }
 else if(target.hasAttribute('data-more-audit')){const generation=toolGeneration;const r=await inspectAPI(`api/v1/auditoria/evidencias?limite=20&apos_sequencia=${state.auditCursor}`);if(r.ok&&generation===toolGeneration&&$('#tool-dialog').open){state.auditRows.push(...r.data.itens);state.auditCursor=r.data.proximo_cursor;renderAudit();}}
 }catch(error){console.error(error);}});
document.addEventListener('submit',async event=>{const form=event.target;if(!form.dataset.form||!form.closest('#phone'))return;event.preventDefault();if(state.busy)return;localFlow('Enviar formulário');presenterRevision++;xrayRevision++;state.busy=true;const submit=form.querySelector('[type=submit]');if(submit)submit.disabled=true;try{await forms[form.dataset.form](form);}catch(error){console.error(error);}finally{state.busy=false;if(submit)submit.disabled=false;}});
document.addEventListener('input',event=>{if(event.target.id==='menu-search'){const text=event.target.value.toLocaleLowerCase('pt-BR');$$('.menu-row').forEach(r=>r.hidden=!r.textContent.toLocaleLowerCase('pt-BR').includes(text));}});
document.addEventListener('input',event=>{const field=event.target;if(field.matches('input,select,textarea')&&field.closest('#phone')){presenterRevision++;xrayRevision++;const label=field.labels?.[0]?.textContent.trim()||field.getAttribute('aria-label')||'campo do formulário';localFlow('Alterar '+label.slice(0,100));}});
$('#android-back').onclick=back;$('#android-home').onclick=()=>{state.stack=[];go('desktop',false);};$('#android-multi').onclick=async()=>{if(state.screen==='sicoob'){if(state.lastBanestes==='debts')await openDebts();else go(state.lastBanestes||'login',false);}else go('sicoob',false);};$('#close-dialog').onclick=()=>$('#tool-dialog').close();
$('#tool-dialog').addEventListener('close',()=>{toolGeneration++;});
// O menu devolvido pelo popup acompanha a navegação para outro controle da página.
document.addEventListener('pointerdown',event=>{if(!$('.tools').contains(event.target))$('.tools').removeAttribute('open');});
document.addEventListener('focusin',event=>{if(!$('.tools').contains(event.target))$('.tools').removeAttribute('open');});
$('#open-history').onclick=openHistory;
$('#close-history').onclick=closeHistory;
$('#history-dialog').addEventListener('cancel',event=>{event.preventDefault();closeHistory();});
$('#history-dialog').addEventListener('close',()=>{
  if($('#history-dialog').open)return;
  historySnapshot=[];
  if(!$('dialog[open]')){
    // O acionador agora pertence ao menu: torná-lo visível antes de devolver o foco.
    $('.tools').setAttribute('open','');$('#open-history').focus();
  }
});
$('#history-dialog').addEventListener('keydown',event=>{
  if(event.key!=='Tab')return;
  const buttons=[...event.currentTarget.querySelectorAll('button')].filter(el=>el.getClientRects().length);
  const first=buttons[0],last=buttons[buttons.length-1];
  if((event.shiftKey&&document.activeElement===first)||(!event.shiftKey&&document.activeElement===last)){
    event.preventDefault();(event.shiftKey?last:first)?.focus();
  }
});
$('#close-inspector').onclick=closeInspector;
// O evento close pode chegar depois de outro popup abrir; não invalidar sua captura.
$('#inspector-dialog').addEventListener('close',()=>{if(!$('#inspector-dialog').open)finishInspection();});
$('#inspector-dialog').addEventListener('cancel',event=>{event.preventDefault();closeInspector();});
$('#inspector-dialog').addEventListener('keydown',event=>{
  if(event.key!=='Tab')return;
  const dialog=event.currentTarget;
  const focusable=[...dialog.querySelectorAll('button:not(:disabled),a[href],input:not(:disabled),select:not(:disabled),textarea:not(:disabled),summary,[tabindex]:not([tabindex="-1"])')].filter(el=>el.getClientRects().length);
  const first=focusable[0],last=focusable[focusable.length-1];
  if((event.shiftKey&&document.activeElement===first)||(!event.shiftKey&&document.activeElement===last)||!dialog.contains(document.activeElement)){
    event.preventDefault();(event.shiftKey?last:first)?.focus();
  }
});
async function boot(){const initialRevision=presenterRevision;render();try{const s=await api('api/v1/demo/estado','GET',null,null,true);if(!s.ok)return;state.session=s.data.sessao_id;state.revision=s.data.revisao_dados;await refreshAccounts(true);const rules=await api('api/v1/motor/regras','GET',null,null,true);if(rules.ok)state.rules=rules.data;if(presenterRevision===initialRevision){render();localFlow('Abertura do app');}}catch(error){console.error(error);}}
let refreshing=false;setInterval(async()=>{const date=new Date();$('#phone-time').textContent=date.toLocaleTimeString('pt-BR',{hour:'2-digit',minute:'2-digit'});if(state.screen!=='debts'||refreshing||state.busy)return;refreshing=true;try{const s=await api('api/v1/demo/estado','GET',null,null,true);if(s.ok&&s.data.revisao_dados!==state.revision)await openDebts();}finally{refreshing=false;}},1000);
boot();

// Somente o espaço disponível é observado; a redistribuição dos filhos não realimenta o observer.
const jsonResize=new ResizeObserver(queueJSONLayout);
jsonResize.observe($("#json-panels"));
document.fonts.ready.then(queueJSONLayout);

$('#offer-notice-close').onclick=()=>closeOfferNotice();
$('#offer-notice-later').onclick=()=>closeOfferNotice();
$('#offer-notice-continue').onclick=async()=>{
  closeOfferNotice(false);localFlow('Configurar preferências');const context=phoneContext();
  const opened=await openPreferences();if(!opened&&currentPhoneContext(context))showOfferNotice();
};
$('#offer-notice').addEventListener('keydown',event=>{
  if(event.key==='Escape'){event.preventDefault();event.stopPropagation();closeOfferNotice();return;}
  if(event.key!=='Tab')return;
  const buttons=[...event.currentTarget.querySelectorAll('button')],first=buttons[0],last=buttons.at(-1);
  if((event.shiftKey&&document.activeElement===first)||(!event.shiftKey&&document.activeElement===last)){
    event.preventDefault();(event.shiftKey?last:first).focus();
  }
});
