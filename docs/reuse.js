'use strict'

// A score always belongs to a (model, prefix, selector, requested key) tuple.
// Only the 12 off-diagonal cells repeat questions under three different masks.
function reuseResults(q) {
  const {rows,heads}=window.ATLAS.reuse
  const checkpoints=window.ATLAS.transfer.models
  const questions=['A','B','C','D']
  const controls={tail:'Document tail',pool:'All four known',full:'Full KV',a4:'Affine 4-bit',tq4:'TurboQuant 4-bit'}
  const selectors=['q0','q1','q2','q3']
  const repo='https://github.com/dmoliveira/kv-cache-atlas/tree/v1.7.0/checks/reuse'
  const present=Object.fromEntries(Object.entries(checkpoints).filter(([k])=>rows.some(r=>r.model===k)))
  let model=Object.hasOwn(present,q.get('model'))?q.get('model'):'vl4'
  let budget=q.get('budget')==='16'?16:4
  let index=validIndex([0,1,2],q.get('index'),0)
  let asked=validIndex(questions,q.get('asked'),1)
  let source=[...selectors,...Object.keys(controls)].includes(q.get('source'))?q.get('source'):'q0'
  let grading=q.get('grade')==='strict'?'strict':'numeric'
  const credit=r=>grading==='strict'?r.score:r.numeric_score
  const summary=xs=>xs.reduce((n,r)=>n+credit(r),0)+'/'+xs.length
  const pct=v=>Number((v*100).toFixed(3))+'%'
  const mib=n=>Number((n/2**20).toFixed(1)).toLocaleString('en-US')+' MiB'
  const names=k=>controls[k]||'Question '+questions[+k[1]]
  const mode=k=>['full','a4','tq4'].includes(k)?k:k+'-'+budget
  const byKey=new Map(rows.map(r=>[[r.model,r.index,r.mode,r.asked].join('/'),r]))
  const find=(s,j=asked,i=index)=>byKey.get([model,i,mode(s),j].join('/'))
  const group=(field,label,items)=>`<div class="taskSwitch" role="group" aria-label="${label}">${Object.entries(items).map(([k,v])=>`<button type="button" data-${field}="${k}">${v}</button>`).join('')}</div>`
  const limits=`<aside class="reuseGuide panel">
    <h3>What this test covers</h3>
    <p>Three text documents from the 8K RULER split contain hundreds of key–number pairs. A is the published question. B, C and D ask about other facts near 15%, 50% and 85% of the text. Each answer starts from an independent copy of the same saved prefix. Previous answers never enter the next question.</p>
    <p>Each selector keeps four starting positions and the last 32. It ranks the rest separately for each KV head, using the final 32 query vectors of the named input. The pooled rule sees all four questions in advance. The tail rule sees only the document. Both 4-bit controls store every position.</p>
    <p>Only the first number counts, with a 32-token output limit. Numeric grading allows correctly grouped commas. Strict grading uses the first uninterrupted sequence of digits from the original run. Two 8B affine answers change grade. This is a custom post-prefill selection test. The three documents and related questions give a small sample. They cannot establish a general model ranking or a serving speedup.</p>
    <div class="links">${out(repo,'Protocol and source ↗')} ${out(repo+'/RESULTS.md','Score tables ↗')} ${link('results?study=contrast','ContrastKV on SCBench →')} ${link('results?study=baton','BatonKV on images →')}</div>
  </aside>`
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Choose a question to guide compression, then ask about another fact in the same document.','reuse','CSV · '+rows.length+' answers')}
    ${reuseTabs("reuse")}
    <section class="panel reuseBoard">
      <div class="taskHero">
        <div><div class="eyebrow">Apple M5 Pro · 64 GiB · Text only</div>
          <h2>Can one cache answer four questions?</h2>
          <p>Qwen3-VL · 4-bit weights · One shared document per trial</p></div>
        <div class="reuseControls">
          <div>Model ${group('size','Model',Object.fromEntries(Object.keys(present).map(k=>[k,k.slice(-1)+'B'])))}</div>
          <div>Retain ${group('keep','Positions retained',{4:'25%',16:'6.25%'})}</div>
        </div>
      </div>
      <div class="reuseGrader"><span id="reuseRule"></span>${group('grade','Answer grading',{numeric:'Numeric',strict:'Strict digits'})}</div>
      <div class="reuseStats"  aria-live="polite"></div>
      <div class="reuseWork">
        <div class="reuseLeft">
          <div class="reuseLine"><h3>One document</h3>${group('doc','Document',{0:1,1:2,2:3})}</div>
          <div class="reuseAxis"></div>
          <table class="reuseMatrix" aria-label="Answer correctness by guiding question and requested question"></table>
          <p class="reuseHint">Choose a cell to inspect the answer. The first four rows each reuse one question’s selection across all four requests.</p>
        </div>
        <div id="reuseAnswer" aria-live="polite"></div>
      </div>
    </section>
    <section class="panel reuseAll"><div class="reuseLine"><h3>Across all three documents</h3><span id="reuseCohort"></span></div>
      <div id="reuseSummary"></div>
      <p id="reuseOutput"></p><p class="reuseHint">Bars show the share of full prefix bytes, including quantizer metadata. Each cell uses the same full prefill before conversion. Storage excludes model weights, temporary tensors, new tokens and the original cache kept by the test harness.</p>
    </section>${limits}
  </div>`

  function scores(){
    $('#reuseRule').textContent=grading==='strict'?'Original scoring · Match the first uninterrupted run of digits.':'Numeric scoring · Allow thousands separators in the first number.'
    const batch=rows.filter(r=>r.model===model)
    const single=batch.filter(r=>r.mode.startsWith('q')&&r.mode.endsWith('-'+budget))
    const fixed=k=>batch.filter(r=>r.mode===mode(k))
    const own=single.filter(r=>+r.mode[1]===r.asked)
    const other=single.filter(r=>+r.mode[1]!==r.asked)
    const stats=[['Same question',own,'Guided by the requested key'],['Different question',other,'Three other keys per selection'],['All four known',fixed('pool'),'Four probes before selection'],['TurboQuant 4-bit',fixed('tq4'),'All positions, no probe']]
    $('.reuseStats').innerHTML=stats.map(([name,cohort,desc])=>`<div><span>${name}</span><strong>${summary(cohort)}</strong><small>${desc}</small></div>`).join('')
    $('#reuseCohort').textContent=checkpoints[model]+' · '+pct(1/budget)+' selection'
    const tokens=k=>fixed(k).reduce((n,r)=>n+r.tokens.length,0)
    $('#reuseOutput').textContent=`Across 12 answers, full KV generated ${tokens('full')} tokens, affine 4-bit generated ${tokens('a4')} and TurboQuant generated ${tokens('tq4')}. Each question had one turn and a 32-token limit.`
    const policies=[['Full KV',fixed('full')],['Affine 4-bit',fixed('a4')],['TurboQuant 4-bit',fixed('tq4')],['Document tail',fixed('tail')],...stats.slice(0,3)]
    const total=(xs,f)=>xs.reduce((v,r)=>v+f(r),0)
    $('#reuseSummary').innerHTML=`<div class="reuseBars"><b>Cache rule</b><b>Prefix bytes</b><b>Correct</b><b title="Reached the token limit">At limit</b>${policies.map(([label,cohort])=>{
      const ratio=total(cohort,r=>r.cache_bytes)/total(cohort,r=>find('full',r.asked,r.index).cache_bytes)
      return `<strong>${label}</strong><div class="reuseBar"><i><i style="width:${pct(ratio)}"></i></i>${pct(ratio)}</div><span>${summary(cohort)}</span><span>${cohort.filter(r=>r.stop==='cap').length}</span>`
    }).join('')}</div>`
  }

  function grid(){
    const r=find('full')
    $('.reuseAxis').textContent=count(r.prefix)+' prefix tokens · '+count(find('tail').kept)+' kept per head when selecting'
    function row(k){
      return `<tr><th scope="row">${names(k)}</th>${questions.map((letter,j)=>{
        const x=find(k,j)
        const grade=credit(x)?'Correct':'Miss'
        return `<td><button type="button" class="reuseCell ${credit(x)?'hit':'miss'}" data-rule="${k}" data-ask="${j}" aria-label="${names(k)}, asked ${letter}, ${grade}" title="${safe(x.key)} · ${grade}"><span aria-hidden="true">${credit(x)?'✓':'×'}</span><small>${grade}</small></button></td>`
      }).join('')}</tr>`
    }
    $('.reuseMatrix').innerHTML=`<thead><tr><th scope="col">Selected with</th>${questions.map((l,j)=>`<th scope="col" title="${safe(find('full',j).key)}">Ask ${l}</th>`).join('')}</tr></thead>
      <tbody>${selectors.map(row).join('')}</tbody><tbody>${['tail','pool'].map(row).join('')}</tbody><tbody>${['full','a4','tq4'].map(row).join('')}</tbody>`
    all('.reuseCell').forEach(b=>b.onclick=()=>{
      source=b.dataset.rule
      asked=+b.dataset.ask
      detail()
    })
  }

  function detail(){
    const r=find(source), baseline=find('full'), guide=selectors.includes(source)?find('full',+source[1]):null
    const at=pct(r.span[0]/r.prefix)
    const same=guide?.asked===asked
    const first=r.response.match(/\d+(?:,\d+)*/)?.[0]||'None'
    const formatNote=first.includes(',')?`<p class="reuseComma">${grading==='strict'?`Strict scoring reads only the initial ${first.split(',')[0]}.`:`Numeric scoring compares ${r.numeric_answer||'no valid number'} with the expected answer.`} ${r.numeric_score!==r.score?'Only the formatting changes this grade.':'The digits differ under both rules.'}</p>`:''
    all('.reuseCell').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.rule===source&&+b.dataset.ask===asked)))
    const description=guide?`The selector used ${same?'this same key':`<b>${safe(guide.key)}</b>`} to rank the document. The answer starts from the saved positions alone.`:
      ({full:'All positions are stored in BF16. The entire document is available to answer the question.',
        pool:'The selector pooled four independent 32-token windows. All four questions had to be available before compression.',
        tail:'Only the last 32 queries in the document guided selection. No user question was available.',
        a4:'Affine quantization encodes groups of 64 values at 4 bits with scale and bias. It keeps every position.',
        tq4:'MLX-VLM TurboQuant at 4 bits keeps every position. The stored data includes per-vector norms.'})[source]
    $('#reuseAnswer').innerHTML=`<div class="reuseLine"><div class="eyebrow">Document ${index+1} · Asked ${questions[asked]}</div>
      <span class="reuseGrade ${credit(r)?'hit':'miss'}">${credit(r)?'✓ Correct':'× Miss'}</span></div>
      <h3>${names(source)} <span aria-hidden="true">→</span> Ask ${questions[asked]}</h3>
      <p class="reuseHint">${description}</p>
      <div class="reusePrompt">What is the special magic number for <b>${safe(r.key)}</b>?</div>
      <div class="reuseNumbers"><div>Expected<strong>${r.target}</strong></div><div>First number<strong>${safe(first)}</strong></div></div>
      ${formatNote}<div class="reuseLocation"><b>Answer position</b><span>${at} into the document</span></div>
      <div class="reuseRuler" aria-hidden="true">${questions.map((label,j)=>`<i class="${j===asked?'requested':''}" style="left:${pct(find('full',j).span[0]/r.prefix)}"></i>`).join('')}</div>
      <div class="reuseLocation"><b>Stored prefix</b><span>${mib(r.cache_bytes)} · ${pct(r.cache_bytes/baseline.cache_bytes)}</span></div>
      <div class="reuseLocation"><b>All seven digits</b><span>${r.complete===null?'All positions stored':r.complete+' / '+heads+' layer–head pairs'}</span></div>
      <p class="reuseHint">${r.complete===null?'The cache stores each position at the precision selected above.':'A pair means one KV head in one layer. Other tokens can also carry the answer.'}</p>
      <div class="reuseRaw"><b>Model output</b><span>${r.tokens.length} tokens · ${r.stop==='cap'?'at limit':'end token'}</span><code>${safe(r.response)||'No output'}</code></div>
      <details class="reuseTiming"><summary>Timing and provenance</summary>
        <p>One timed answer under variable system load. Compare storage and retrieval here. Output lengths and startup costs vary.</p>
        <p>Shared setup · ${count(Math.round(r.prefill_ms))} ms prefill · ${count(Math.round(r.probe_ms))} ms probe · ${count(Math.round(r.rank_ms))} ms ranking · ${count(Math.round(r.setup_ms))} ms cache preparation.</p>
        <p>This answer · ${count(Math.round(r.first_ms))} ms to the first token · ${count(Math.round(r.wall_ms))} ms including generation.</p>
        <p>Input SHA-256 <code>${r.input_sha256}</code>${r.selection_sha256?`<br>Selection SHA-256 <code>${r.selection_sha256}</code>`:''}</p>
      </details>
      <div class="links">${link('model/'+model,'Model files →')} ${link('visibility?model='+model+'&budget='+budget+'&index='+index,'Original question maps →')} ${out(repo+'/runs/'+model+'.jsonl','Run log ↗')}</div>`
    all('.guideTabs a')[1].href=`#guides?model=${model}&budget=${budget}&index=${index}&asked=${asked}`
    all('.guideTabs a')[2].href=`#allocation?model=${model}&budget=${budget}&index=${index}&asked=${asked}`
    sync('reuse',{model,budget,index:String(index),source,asked:String(asked),grade:grading==='strict'?'strict':''})
  }

  function draw(){
    for(const [attr,v] of [['size',model],['keep',budget],['doc',index],['grade',grading]]){
      all('.reuseBoard [data-'+attr+']').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[attr]===String(v))))
    }
    scores()
    grid()
    detail()
  }
  all('.reuseBoard [data-size]').forEach(b=>b.onclick=()=>{model=b.dataset.size;draw()})
  all('.reuseBoard [data-keep]').forEach(b=>b.onclick=()=>{budget=+b.dataset.keep;draw()})
  all('.reuseBoard [data-grade]').forEach(b=>b.onclick=()=>{grading=b.dataset.grade;draw()})
  all('.reuseBoard [data-doc]').forEach(b=>b.onclick=()=>{index=+b.dataset.doc;draw()})
  draw()
}
