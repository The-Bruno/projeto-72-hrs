// Inspeção de composição. As APIs retornam 503 deliberadamente; não é aceitação HTTP.
const fs=require('node:fs'),http=require('node:http'),path=require('node:path');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'..'),staticDir=path.join(root,'app/static');
let html=fs.readFileSync(path.join(root,'app/templates/index.html'),'utf8');
for(const name of ['fundo-desktop.jpg','fundo-app-menina.png','logo-app.png','logo-app-banestes.png','logo-sicoob.png'])html=html.replaceAll('{{'+name+'}}','data:image/'+(name.endsWith('.jpg')?'jpeg':'png')+';base64,'+fs.readFileSync(path.join(staticDir,'img',name)).toString('base64'));
const css=fs.readFileSync(path.join(staticDir,'css/style.css'),'utf8').replace('{{NUNITO_FONT}}',()=> 'data:font/ttf;base64,'+fs.readFileSync(path.join(staticDir,'fonts/nunito/nunito.ttf')).toString('base64'));
html=html.replace('{{CSS}}',()=>css).replace('{{JS}}',()=>fs.readFileSync(path.join(staticDir,'js/app.js'),'utf8')).replace('{{CHART}}','');
const server=http.createServer((req,res)=>{if(req.url==='/'){res.setHeader('Content-Type','text/html; charset=utf-8');res.end(html);}else{res.writeHead(503,{'Content-Type':'application/json'});res.end(JSON.stringify({dados:null,erro:{mensagem:'Inspeção estática: backend não iniciado.'}}));}});
(async()=>{await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));let browser;const results=[],errors=[];try{
  browser=await chromium.launch({channel:'chrome',headless:true});
  const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});page.on('pageerror',error=>errors.push(String(error)));
  await page.goto('http://127.0.0.1:'+server.address().port+'/');
  const fixture=JSON.parse(fs.readFileSync(path.join(root,'artifacts/preview-fixture.json'),'utf8'));
  await page.evaluate(data=>Object.assign(state,data),fixture);
  fs.mkdirSync(path.join(root,'artifacts/screenshots'),{recursive:true});
  for(const scene of ['login','desktop','home','menu','preferences','debts','credit','simulation','recipient','payment','sicoob']){
    await page.evaluate(scene=>{state.screen=scene;render();},scene);await page.waitForTimeout(100);
    await page.screenshot({path:path.join(root,'artifacts/screenshots',scene+'.png'),fullPage:true});
    const metrics=await page.evaluate(()=>({body:document.body.scrollWidth,viewport:innerWidth,phone:document.querySelector('.phone').clientWidth,screen:document.querySelector('#screen').scrollWidth}));results.push({scene,...metrics});
    if(metrics.body>metrics.viewport+1||metrics.screen>metrics.phone+1)throw new Error('Overflow em '+scene+': '+JSON.stringify(metrics));
  }
  for(const width of [1920,1280,390]){await page.setViewportSize({width,height:900});await page.evaluate(()=>{state.screen='login';render();});await page.waitForTimeout(50);const body=await page.evaluate(()=>document.body.scrollWidth);if(body>width+1)throw new Error('Overflow viewport '+width);results.push({width,body});}
  await page.evaluate(()=>{document.querySelector('#response-json').innerHTML=highlight({ficticio:'<img src=x onerror=alert(1)>'});});
  if(await page.locator('#response-json img').count())throw new Error('JSON não escapado');
  if(errors.length)throw new Error(errors.join('\n'));
  fs.writeFileSync(path.join(root,'artifacts/static-inspection.json'),JSON.stringify({mode:'STATIC_FIXTURES_NOT_HTTP_ACCEPTANCE',results,errors},null,2));
  console.log(JSON.stringify({screens:11,viewports:4,errors,overflow:false,mode:'STATIC_FIXTURES_NOT_HTTP_ACCEPTANCE'}));
}finally{if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}})().catch(error=>{console.error(error);process.exitCode=1;});
