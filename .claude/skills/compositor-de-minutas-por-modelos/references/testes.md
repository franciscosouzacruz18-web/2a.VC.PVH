# Testes antes de publicar

O ambiente tem Chromium e Playwright prontos (`require('playwright')`, sem instalar nada).
Guarde os scripts de teste no diretório de rascunho da sessão, não no repositório.

## Roteiro mínimo

```js
const {chromium}=require('playwright');
(async()=>{
  const b=await chromium.launch(), p=await b.newPage({viewport:{width:1360,height:900}});
  const errs=[]; p.on('pageerror',e=>errs.push(e.message));
  p.on('console',m=>{if(m.type()==='error')errs.push(m.text())});
  const html=require('fs').readFileSync('<caminho>/compositor.html','utf8');
  await p.setContent('<!doctype html><html><head><meta charset="utf-8"></head><body>'+html+'</body></html>');
  const n=await p.$$eval('[data-act=pre]',a=>a.length);
  for(let i=0;i<n;i++){                       // todas as minutas dos modelos prontos
    await p.click(`[data-act=pre][data-v="${i}"]`);
    console.log('=== '+i+'\n'+await p.$eval('#sheet',e=>e.innerText));
  }
  console.log(await p.$eval('#codigo',e=>e.textContent.slice(0,600)));   // HTML do editor
  // combinação mista feita por cliques, inclusive troca de fase e campos de texto
  // simulação de colagem no modo Limpar:
  await p.click('[data-act=mode][data-v=limpar]');
  await p.evaluate(()=>{const dt=new DataTransfer();
    dt.setData('text/html','<p style="text-align:center"><b>DESPACHO</b></p><p>Defiro.</p>');
    dt.setData('text/plain','DESPACHO\nDefiro.');
    document.getElementById('entrada').dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))});
  await p.setViewportSize({width:390,height:844});
  console.log('scrollWidth', await p.evaluate(()=>document.documentElement.scrollWidth)); // deve ser 390
  console.log('ERRS',errs); await b.close();
})();
```

## O que ler nas minutas geradas

- Vírgula depois de oração reduzida ("Realizada a pesquisa no SISBAJUD, não houve…").
- Enumerações: "a, b e c"; ponto e vírgula só quando um item interno tem vírgula.
- Singular/plural ("a ordem foi protocolada" × "as ordens foram protocoladas"; "o resultado
  segue anexo" × "os resultados seguem anexos").
- Artigos e contrações ("pelo SISBAJUD", "pela CNIB", "à parte exequente").
- Tarefa repetida na intimação, prazo diferente para a mesma finalidade, "Contudo" sem oração
  anterior, parágrafo de sigilo duplicado, DESPACHO onde há conteúdo decisório.
- Campos vazios: obrigatórios viram `[[PENDENTE]]`; opcionais somem sem deixar vírgula sobrando.

Uma captura de tela basta para conferir o leiaute (deviceScaleFactor 1 se só você vai olhar).
