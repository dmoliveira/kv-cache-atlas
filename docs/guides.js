'use strict'

function reuseTabs(active) {
  return `<nav class="guideTabs" aria-label="Shared document experiments">
    <a href="#reuse" ${active==='reuse'?'aria-current="page"':''}>One question</a>
    <a href="#guides" ${active==='guides'?'aria-current="page"':''}>Question sets</a>
    <a href="#allocation" ${active==='allocation'?'aria-current="page"':''}>Bits &amp; positions</a>
    <a href="#depth" ${active==='depth'?'aria-current="page"':''}>Layer placement</a>
    <a href="#move" ${active==='move'?'aria-current="page"':''}>Move facts</a>
    <a href="#qa" ${active==='qa'?'aria-current="page"':''}>Document QA</a>
    <a href="#extended" ${active==='extended'?'aria-current="page"':''}>Output limits</a>
    <a href="#live" ${active==='live'?'aria-current="page"':''}>Live stops</a>
  </nav>`
}

function guideResults(q){
  const {rows,subsets,heads}=window.ATLAS.reuse
  const letters='ABCD', docs=[0,1,2], asks=[0,1,2,3]
  const allRows=rows.concat(subsets)
  const byKey=new Map(allRows.map(r=>[[r.model,r.index,r.mode,r.asked].join('/'),r]))
  const repo='https://github.com/dmoliveira/kv-cache-atlas/tree/v1.8.0/checks/reuse'
  let model=q.get('model')==='vl8'?'vl8':'vl4'
  let budget=q.get('budget')==='16'?16:4
  let index=validIndex(docs,q.get('index'),0)
  let asked=validIndex(asks,q.get('asked'),2)
  // Each bit represents one question known at selection. Zero uses only the document tail.
  const keys=mask=>asks.filter(j=>mask&(1<<j)).map(j=>letters[j]).join('')
  const masks=Array.from({length:16},(_,i)=>i)
  const initial=q.get('keys')?.toUpperCase()
  let mask=masks.find(m=>(keys(m)||'NONE')===initial)??3
  function mode(m,d=budget){
    const s=keys(m)
    const name=m===0?'tail':m===15?'pool':s.length===1?'q'+letters.indexOf(s):s.toLowerCase()
    return name+'-'+d
  }
  const lookup=(i,rule,j)=>byKey.get([model,i,rule,j].join('/'))
  const answers=(m)=>docs.flatMap(i=>asks.map(j=>lookup(i,mode(m),j)))
  const hits=xs=>xs.reduce((a,r)=>a+r.numeric_score,0)
  const score=xs=>xs.length?hits(xs)+'/'+xs.length:'—'
  const known=(m,r)=>Boolean(m&(1<<r.asked))
  const pct=x=>Number((100*x).toFixed(3))+'%'
  const toggle=(field,label,items)=>`<div>${label}<div class="taskSwitch" role="group" aria-label="${label}">${items.map(([k,t])=>`<button type="button" data-${field}="${k}">${t}</button>`).join('')}</div></div>`
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Build a cache with the questions you know, then check what it remembers about the others.','guides','CSV · '+allRows.length+' answers')}
    ${reuseTabs('guides')}
    <section class="panel reuseBoard guideBoard">
      <div class="taskHero">
        <div><div class="eyebrow">Apple M5 Pro · 64 GiB · Text only</div>
          <h2>What if the next question is a surprise?</h2>
          <p>Qwen3-VL · 4-bit weights · Three documents · Every combination of four questions</p></div>
        <div class="reuseControls">
          ${toggle('size','Model',[['vl4','4B'],['vl8','8B']])}
          ${toggle('keep','Retain',[[4,'25%'],[16,'6.25%']])}
        </div>
      </div>
      <div class="guideWork">
        <div>
          <h3>Which questions are known?</h3>
          <p class="reuseHint">Toggle A–D to change the selection. Pick a result to read the answer.</p>
          <div class="guideGrid">
            <span>Ask →</span>
            ${asks.map(j=>`<button type="button" data-key="${j}" aria-label="Use question ${letters[j]} to guide selection"><b>${letters[j]}</b><small></small></button>`).join('')}
            ${docs.map(i=>`<strong>Doc ${i+1}</strong>${asks.map(j=>`<button type="button" class="guideCell" data-doc="${i}" data-ask="${j}" aria-controls="guideRead"></button>`).join('')}`).join('')}
          </div>
          <div class="guideScore" aria-live="polite"></div>
        </div>
        <div class="guideAcross">
          <h3>Across every combination</h3>
          <p class="reuseHint">Each row groups all caches built with that many questions.</p>
          <div id="guideTotals"></div>
          <p class="reuseHint" id="guideNote"></p>
        </div>
      </div>
      <div id="guideRead" aria-live="polite"></div>
    </section>
    <section class="panel reuseAll">
      <h3>What changes when you add one question?</h3>
      <p id="guideEffectIntro" class="reuseHint"></p>
      <div id="guideEffects"></div>
      <p class="reuseHint">Each comparison uses the same document and retention budget. A gain turns a miss into a correct answer. A loss goes the other way. Totals include unchanged answers. Each starting set can be extended in several ways, so the same prompt can contribute more than once.</p>
    </section>
    <section class="panel reuseAll">
      <div class="reuseLine"><h3>One shared cache or four dedicated caches?</h3><b id="guideModel"></b></div>
      <p class="reuseHint">Fixed comparison at about a quarter of full storage. One cache sees all four questions and keeps 25% of positions. Four smaller caches each keep 6.25% and serve only their own question.</p>
      <div id="guideRoutes"></div>
      <p id="routeChange"></p><div id="routeAnswers"></div>
      <p class="reuseHint">Each prefix counts once per document, including repeated positions in separate caches. Retained positions round down per head. Both selection strategies need the four questions up front. Routing also needs the right cache for each question. The sizes come from measured branches and exclude construction, prompts added later and peak memory.</p>
    </section>
    <section class="panel reuseGuide">
      <h3>How to read this experiment</h3>
      <p>Each document contains hundreds of key–number pairs. A comes from the original RULER sample. B, C and D ask about facts near 15%, 50% and 85% of the text. The test repeats twelve distinct prompts per model. These are related observations on three synthetic documents.</p>
      <p>Each selected question contributes its final 32 query vectors to one ranking per head. Clearing every question uses the last 32 document queries. All four answers start independently from the same compressed prefix. A correct answer starts with the expected number, allowing grouped commas. The original controls and 480 new answers are both in the download.</p>
      <p>These local runs use a custom selection rule. The papers below explore how to handle unknown questions, predict useful tokens or recover discarded context.</p>
      <div class="links">${link('results?study=kvsquared','KV² · reconstruct') } ${link('results?study=fasprojection','FAS-KV · predict')} ${link('results?study=spill','SpillKV · recover')} ${link('results?study=defect','DEFECT vs TurboQuant')}</div>
      <div class="links">${out(repo,'Test protocol')} ${out(repo+'/GUIDES.md','Score tables')} ${link('reuse','Original question grid →')}</div>
    </section>
  </div>`

  function grid(){
    all('.guideGrid [data-key]').forEach(b=>{
      const selected=Boolean(mask&(1<<b.dataset.key))
      b.setAttribute('aria-pressed',String(selected))
      b.querySelector('small').textContent=selected?'Known':'Held out'
    })
    all('.guideCell').forEach(b=>{
      const i=+b.dataset.doc,j=+b.dataset.ask
      const r=lookup(i,mode(mask),j)
      const hit=Boolean(r.numeric_score)
      b.className='guideCell '+(hit?'hit':'miss')
      b.textContent=hit?'✓':'×'
      b.setAttribute('aria-label',`Document ${i+1}, ask ${letters[j]}, ${hit?'correct':'miss'}`)
      b.setAttribute('aria-pressed',String(i===index&&j===asked))
    })
    const xs=answers(mask)
    $('.guideScore').innerHTML=`<span>Known <b>${score(xs.filter(r=>known(mask,r)))}</b></span>
      <span>Held out <b>${score(xs.filter(r=>!known(mask,r)))}</b></span><span>Overall <b>${score(xs)}</b></span>`
  }

  function detail(){
    const r=lookup(index,mode(mask),asked)
    const log=model+(keys(mask).length===2||keys(mask).length===3?'-subsets':'')+'.jsonl'
    const prompt=`Document ${index+1} · Ask ${letters[asked]} · ${known(mask,r)?'Known':'Held out'}`
    $('#guideRead').innerHTML=`<div>
      <div class="eyebrow">${prompt}</div>
      <h3>What is the number for ${safe(r.key)}?</h3>
      <div class="guideNumbers"><span>Expected <b>${r.target}</b></span><span>First number <b>${safe(r.numeric_answer||'—')}</b></span></div>
      <p class="reuseHint">${keys(mask)?'Guided by '+[...keys(mask)].join(' + '):'Document tail only'} · ${count(r.kept)} positions per head · ${r.complete}/${heads} layer–head pairs kept all seven digits</p>
    </div>
    <div class="reuseRaw"><b>Model output</b><span>${r.tokens.length} tokens · ${r.stop==='cap'?'at limit':'end token'}</span>
      <code>${safe(r.response)||'No output'}</code>
      ${link('model/'+model,'Model files →')} ${out(repo+'/runs/'+log,'Raw answers')}
    </div>`
    all('.guideTabs a')[2].href=`#allocation?model=${model}&budget=${budget}&index=${index}&asked=${asked}`
    sync('guides',{model,budget,keys:keys(mask)||'none',index:String(index),asked:String(asked)})
    all('.guideTabs a')[0].href=`#reuse?model=${model}&budget=${budget}&index=${index}&asked=${asked}`
  }

  function totals(){
    const meter=(xs,kind)=>`<span class="guideMeter ${kind}"><i><i style="width:${xs.length?pct(hits(xs)/xs.length):'0%'}"></i></i><b>${score(xs)}</b></span>`
    const n=keys(mask).length
    const cohorts=[0,1,2,3,4].map(k=>{
      const choices=masks.filter(m=>keys(m).length===k)
      const cases=choices.flatMap(m=>answers(m).map(r=>({r,seen:known(m,r)})))
      return {choices,seen:cases.filter(c=>c.seen).map(c=>c.r),held:cases.filter(c=>!c.seen).map(c=>c.r)}
    })
    $('#guideTotals').innerHTML=`<div class="guideLine"><span>Known</span><span>In selection</span><span>Held out</span><span>All</span></div>`+
      cohorts.map(({choices,seen,held},k)=>`<div class="guideLine ${n===k?'guideFocus':''}"><strong>${k} of 4</strong>${meter(seen,'seen')}${meter(held,'held')}<b>${score([...seen,...held])}</b></div>`).join('')
    const held=cohorts.slice(1,4).flatMap(c=>c.held)
    $('#guideNote').textContent=`With 1–3 questions known, ${score(held)} held-out requests succeeded. Zero known uses the document tail. A dash means no eligible requests.${n===2||n===3?' The highlighted row includes all '+cohorts[n].choices.length+' combinations.':''}`
  }

  function effects(){
    $('#guideEffectIntro').textContent=`${model.slice(-1)}B · ${100/budget}% retained · All possible additions to sets of one, two or three questions.`
    $('#guideEffects').innerHTML=[1,2,3].map(n=>{
      const added=[],earlier=[]
      for(const m of masks.filter(m=>keys(m).length===n)){
        for(const k of asks){
          if(m&(1<<k))continue
          const next=m|(1<<k)
          for(const i of docs)for(const j of asks){
            if(!(next&(1<<j)))continue
            const change=lookup(i,mode(next),j).numeric_score-lookup(i,mode(m),j).numeric_score
            const bucket=j===k?added:earlier
            bucket.push(change)
          }
        }
      }
      const cell=(name,xs)=>`<div><span>${name} · ${xs.length} checks</span><b>${xs.filter(x=>x>0).length} gained</b><b>${xs.filter(x=>x<0).length} lost</b></div>`
      return `<article><h4>${n} → ${n+1} known</h4>${cell('New question',added)}${cell('Earlier questions',earlier)}</article>`
    }).join('')
  }

  function routes(){
    const batch=code=>docs.flatMap(i=>asks.map(j=>lookup(i,code==='routed'?'q'+j+'-16':code,j)))
    const stored=xs=>[...new Map(xs.map(r=>[r.index+'/'+r.mode,r.cache_bytes])).values()].reduce((a,b)=>a+b,0)
    const full=stored(batch('full'))
    $('#guideModel').textContent=`Qwen3-VL · ${model.slice(-1)}B`
    $('#guideRoutes').innerHTML=`<div class="reuseBars"><b>Layout</b><b>Prefix bytes</b><b>Correct</b><b>Tokens</b>${[
      ['pool-4','One shared'],['routed','Four dedicated'],['tq4','TurboQuant 4-bit'],['a4','Affine 4-bit'],['full','Full KV']
    ].map(([code,label])=>{
      const xs=batch(code),ratio=pct(stored(xs)/full)
      return `<strong>${label}</strong><div class="reuseBar"><i><i style="width:${ratio}"></i></i>${ratio}</div><span>${score(xs)}</span><span>${xs.reduce((a,r)=>a+r.tokens.length,0)}</span>`
    }).join('')}</div>`
    const shared=batch('pool-4')
    const dedicated=batch('routed')
    const delta=dedicated.map((r,k)=>r.numeric_score-shared[k].numeric_score)
    const capped=xs=>xs.filter(r=>r.stop==='cap').length
    const show=(r,d,group)=>link('guides?model='+model+'&budget='+d+'&keys='+group+'&index='+r.index+'&asked='+r.asked,
      (d===4?'Shared':'Dedicated')+' · '+(r.numeric_answer||'—'))
    $('#routeChange').innerHTML=`Switching to dedicated caches recovered ${delta.filter(x=>x===1).length} answers and lost ${delta.filter(x=>x===-1).length} of the original hits. Tokens count all twelve outputs. The shared cache reached the 32-token limit ${capped(shared)} times and the dedicated caches ${capped(dedicated)} times.`
    $('#routeAnswers').innerHTML=delta.map((change,k)=>{
      const r=shared[k],j=letters[r.asked]
      return change===0?'':`<div class="routeAnswer"><b class="${change>0?'got':'lost'}">${change>0?'Gained':'Lost'}</b>
        <span>Doc ${r.index+1} · Ask ${j}</span><span>Expected <strong>${r.target}</strong></span>
        ${show(r,4,'ABCD')} ${show(dedicated[k],16,j)}</div>`
    }).join('')
  }

  function draw(){
    for(const [field,value] of [['size',model],['keep',budget]]){
      all('.guideBoard [data-'+field+']').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[field]===String(value))))
    }
    grid()
    totals()
    effects()
    routes()
    detail()
  }
  all('.guideBoard [data-size]').forEach(b=>b.onclick=()=>{model=b.dataset.size;draw()})
  all('.guideBoard [data-keep]').forEach(b=>b.onclick=()=>{budget=+b.dataset.keep;draw()})
  all('.guideGrid [data-key]').forEach(b=>b.onclick=()=>{mask^=1<<b.dataset.key;grid();totals();detail()})
  all('.guideCell').forEach(b=>b.onclick=()=>{index=+b.dataset.doc;asked=+b.dataset.ask;grid();detail()})
  draw()
}
