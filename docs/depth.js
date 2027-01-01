'use strict'

// Each policy answers the same eight questions for each document.
function depthResults(q){
  const {rows,groups,modes,refs,chosen}=window.ATLAS.depth
  const at=new Map(rows.map(r=>[[r.model,r.mode,r.index,r.asked].join('/'),r]))
  const splits={original:[0,1,2],new:[3,4,5]}
  const letters='ABCDEFGH'
  let model=q.get('model')==='vl8'?'vl8':'vl4'
  let budget=q.get('budget')==='92'?92:84
  let mode=groups[budget].includes(q.get('mode'))?q.get('mode'):chosen[model][budget]
  let base=Object.hasOwn(modes,q.get('base'))&&q.get('base')!==mode?q.get('base'):refs[budget]
  const grades={numeric:'Numeric',strict:'Strict',finished:'Finished'}
  let rule=Object.hasOwn(grades,q.get('grade'))?q.get('grade'):'numeric'
  let split=q.get('split')==='original'?'original':'new'
  let doc=validIndex(splits[split],q.get('doc'),0), ask=validIndex(letters,q.get('asked'),0)
  const row=(m,i,j)=>at.get([model,m,i,j].join('/'))
  const grade=r=>rule==='strict'?r.score:rule==='finished'?r.finished_hit:r.numeric_score
  const sample=(m,p)=>splits[p].flatMap(i=>Array.from(letters,(_,j)=>row(m,i,j)))
  const sum=(xs,fn)=>xs.reduce((total,r)=>total+fn(r),0)
  const score=(m,p)=>sum(sample(m,p),grade)
  const label=m=>modes[m].name+' · '+modes[m].size+' B'
  const switcher=(key,title,choices)=>`<div><span>${title}</span><div class="taskSwitch" role="group" aria-label="${title}">
    ${choices.map(([v,t])=>`<button type="button" data-${key}="${v}">${t}</button>`).join('')}</div></div>`
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.17.0/checks/reuse/'
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Move four-bit keys across the model, then test the same layout on three new documents.','depth','CSV · '+count(rows.length)+' answers')}
    ${reuseTabs('depth')}
    <section class="panel reuseBoard depthBoard">
      <div class="taskHero">
        <div><div class="eyebrow">Apple M5 Pro · 64 GiB · MLX-VLM</div>
          <h2>Which layers need four-bit keys?</h2>
          <p>Qwen3-VL · 4-bit weights · Text only · TurboQuant seed 0</p></div>
        <div class="reuseControls">
          ${switcher('size','Model',[['vl4','4B'],['vl8','8B']])}
          ${switcher('bytes','Mean per head',[[84,'84 B'],[92,'92 B']])}
        </div>
      </div>
      <div class="depthColumns">
        <div class="depthLayouts">
          <div class="depthTop"><h3>Key precision by layer</h3>${switcher('rule','Scoring',Object.entries(grades))}</div>
          <p class="reuseHint" id="depthBudget"></p>
          <div class="depthLegend"><span>Layer 0</span><b id="depthLow"></b><b>4 bits</b><span>35</span></div>
          <div class="depthRow depthHeader"><span>Placement</span><span>36 layers</span><span>Original</span><span>New</span></div>
          <div id="depthList"></div>
          <p class="reuseHint depthRule" id="depthSelection"></p>
        </div>
        <div class="depthDetail">
          <div class="depthTop"><h3>Check the answers</h3>${switcher('panel','Questions',[['original','Original'],['new','New']])}</div>
          <div id="depthTally" aria-live="polite"></div>
          <div id="depthVs"></div>
          <div class="reuseHint">Target position · baseline → layout<br>Tap a third to step through its questions.</div>
          <div id="depthThirds"></div>
          <div id="depthGrid"></div>
          <div class="depthKey"><span class="gain">+ Gained</span><span class="loss">− Lost</span><span class="hit">✓ Both right</span><span class="miss">× Both missed</span></div>
          <div class="depthFact" id="depthFact" aria-live="polite"></div>
        </div>
      </div>
    </section>
    <section class="panel depthUniform">
      <h2>Uniform controls</h2>
      <p class="reuseHint" id="depthUniformHint"></p>
      <div id="depthUniformRows"></div>
    </section>
    <section class="panel depthGuide">
      <h2>Reading the experiment</h2>
      <div id="depthNotes"></div>
      <div class="links">
        <a href="data/depth-pairs.csv" download>96 matched comparisons ↓</a>
        ${out(repo+'DEPTH.md','Protocol and commands')} ${out(repo+'DEPTH-RESULTS.md','Full results')}
        ${out(repo+'runs/vl4-depth.jsonl','4B raw data')} ${out(repo+'runs/vl8-depth.jsonl','8B raw data')}
      </div>
    </section>
  </div>`
  const mark=(key,value)=>all('.depthBoard [data-'+key+']').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset[key]===String(value))))
  const state=(r,b)=>grade(r)?(grade(b)?['hit','✓','Both right']:['gain','+','Gained']):(grade(b)?['loss','−','Lost']:['miss','×','Both missed'])
  const third=r=>Math.floor(3*r.target_token/r.prefix)
  function detail(){
    const i=splits[split][doc], r=row(mode,i,ask), other=row(base,i,ask)
    const answer=(m,x)=>`<div><strong>${safe(label(m))}</strong><code>${safe(x.response)||'∅'}</code><small>${grade(x)?'Correct':rule==='finished'&&x.numeric_score?'Hit, cut off':'Miss'} · ${x.length} token${x.length===1?'':'s'}${x.stop==='cap'?' · limit':''}</small></div>`
    $('#depthFact').innerHTML=`<p>Doc ${i+1} · ${letters[ask]} · ${safe(r.key)} <b>${safe(r.target)}</b></p>
      <div>${answer(base,other)}${answer(mode,r)}</div>`
    const mib=r=>Number((r.cache_bytes/2**20).toFixed(1))
    $('#depthFact').insertAdjacentHTML('beforeend',`<small>Target at token ${count(r.target_token+1)} of ${count(r.prefix)} (${(100*r.target_token/r.prefix).toFixed(1)}%)<br>Prefix · ${mib(other)} → ${mib(r)} MiB stored</small>`)
    mark('case',doc*8+ask)
    mark('third',third(r))
    all('#depthGrid button').forEach((el,k)=>el.classList.toggle('inThird',third(row(mode,splits[split][Math.floor(k/8)],k%8))===third(r)))
    sync('depth',{model,budget,mode,base,split,doc:String(doc),asked:String(ask),grade:rule==='numeric'?'':rule})
  }
  function display(){
    mark('size',model)
    mark('bytes',budget)
    mark('rule',rule)
    mark('panel',split)
    const low=budget===84?2:3, pick=chosen[model][budget]
    const grading={numeric:'Numeric accepts valid comma groups.',strict:'Strict counts the first unbroken digits.',finished:'Finished requires a numeric hit and a stop before 32 tokens.'}
    $('#depthLow').textContent=low+' bits'
    $('#depthBudget').textContent=`18 layers use four-bit keys and 18 use ${low===2?'two':'three'}-bit keys. All values use two bits. ${grading[rule]}`
    const meter=n=>`<span class="depthMeter"><b>${n}</b><i aria-hidden="true"><i style="width:${100*n/24}%"></i></i></span>`
    $('#depthList').innerHTML=groups[budget].map(m=>`<button type="button" class="depthRow" data-layout="${m}" aria-pressed="${m===mode}"
        aria-label="${modes[m].name}${m===pick?', selected on original questions':''}, original ${score(m,'original')}, new ${score(m,'new')} out of 24">
        <span>${modes[m].name}${m===pick?' <b>★</b>':''}</span>
        <span class="depthBand" aria-hidden="true">${modes[m].keys.map(k=>`<i class="k${k}"></i>`).join('')}</span>
        ${meter(score(m,'original'))}${meter(score(m,'new'))}
      </button>`).join('')
    all('[data-layout]').forEach(btn=>btn.onclick=()=>{
      mode=btn.dataset.layout
      if(mode===base)base=refs[budget]
      display()
      $('.depthRow[aria-pressed=true]').focus({preventScroll:true})
    })
    const set=sample(mode,split), before=sample(base,split)
    const deltas=set.map((r,k)=>grade(r)-grade(before[k]))
    const tokens=rs=>sum(rs,r=>r.length)
    const selection=m=>sum(sample(m,'original'),r=>r.numeric_score)
    const tied=groups[budget].filter(m=>selection(m)===selection(pick))
    const costs=tied.map(m=>modes[m].name+' '+count(tokens(sample(m,'original')))).join(' · ')
    $('#depthSelection').innerHTML=`<b>★ ${modes[pick].name} · ${selection(pick)}/24 on the original questions.</b>
      ${tied.length===1?'This placement led on numeric accuracy.':`Lower output token count broke a ${tied.length}-way tie in numeric accuracy. ${costs} tokens.`}
      Changing the score keeps the selection fixed. Both columns are out of 24.`
    const delta=100*(budget/modes[base].size-1)
    const bytes=delta===0?'Same storage':Math.abs(+delta.toFixed(2))+'% '+(delta<0?'less':'more')+' storage'
    $('#depthTally').innerHTML=`<div><span>${modes[mode].name}${mode===pick?' ★':''}</span><strong>${score(mode,split)}/24</strong></div>
      <p><b>${deltas.filter(x=>x>0).length} gained · ${deltas.filter(x=>x<0).length} lost</b><br>${bytes} · ${tokens(before)} → ${tokens(set)} output tokens</p>`
    $('#depthVs').innerHTML=select('depthBase','Compare with',Object.keys(modes).filter(m=>m!==mode).map(m=>[m, label(m)+' · '+score(m,split)+'/24']))
    $('#depthBase').value=base
    $('#depthBase').onchange=()=>{base=val('depthBase');display();$('#depthBase').focus({preventScroll:true})}
    const bins=[0,1,2].map(t=>set.map((r,k)=>third(r)===t?k:-1).filter(k=>k>=0))
    $('#depthThirds').innerHTML=bins.map((indices,t)=>{
      const n=indices.length
      const hits=rows=>sum(indices,k=>grade(rows[k]))
      const bar=x=>`<i aria-hidden="true"><i style="width:${100*x/n}%"></i></i>`
      return `<button type="button" data-third="${t}">${['First','Middle','Last'][t]}
        <strong>${hits(before)} → ${hits(set)}/${n}</strong>${bar(hits(before))}${bar(hits(set))}</button>`
    }).join('')
    all('#depthThirds button').forEach((btn,t)=>btn.onclick=()=>{
      const indices=bins[t], k=indices[(indices.indexOf(doc*8+ask)+1)%indices.length]
      doc=Math.floor(k/8)
      ask=k%8
      detail()
    })
    $('#depthGrid').innerHTML=`<span></span>${Array.from(letters,l=>`<b>${l}</b>`).join('')}`+splits[split].map((i,d)=>
      `<b>Doc ${i+1}</b>`+Array.from(letters,(l,j)=>{
        const [cls,symbol,meaning]=state(row(mode,i,j),row(base,i,j))
        return `<button type="button" class="${cls}" data-case="${d*8+j}" aria-label="Document ${i+1}, question ${l}, ${meaning}">${symbol}</button>`
      }).join('')).join('')
    all('#depthGrid button').forEach(btn=>btn.onclick=()=>{doc=Math.floor(+btn.dataset.case/8);ask=+btn.dataset.case%8;detail()})
    $('#depthUniformHint').textContent=`Qwen3-VL ${model==='vl4'?'4B':'8B'} · ${grades[rule]} scoring. Each document has eight questions. Select a control to compare it with ${label(mode)} above.`
    const digit=(m,i)=>sum(Array.from(letters,(_,j)=>row(m,i,j)),grade)
    const scores=(m,p)=>`<span><b>${score(m,p)}/24</b><small>${splits[p].map(i=>digit(m,i)).join(' · ')}</small></span>`
    $('#depthUniformRows').innerHTML=`<div><span>Baseline</span><span>Bytes</span><span>Original<small>Docs 1–3</small></span><span>New<small>Docs 4–6</small></span></div>`+
      ['tq2','tq32','tq42','full'].map(m=>`<button type="button" data-control="${m}" aria-pressed="${base===m}"><span>${modes[m].name}</span><span>${modes[m].size}</span>${scores(m,'original')}${scores(m,'new')}</button>`).join('')
    all('#depthUniformRows button').forEach(btn=>btn.onclick=()=>{
      base=btn.dataset.control
      display()
      $('#depthBase').focus({preventScroll:true})
      $('.depthDetail').scrollIntoView({block:'center'})
    })
    $('#depthNotes').innerHTML=`
      <p><strong>What to check first.</strong> The first 18 layers won the original selection at both budgets for both models. On the new 8B questions, moving four-bit keys into the first half at 84 B ${link('depth?model=vl8&budget=84&doc=2&asked=4','gained seven answers and lost one')}. At 92 B, 8B matched uniform K4/V2 on numeric hits but ${link('depth?model=vl8&budget=92&grade=finished','finished only 9 of 24 correctly')} before the limit. Uniform K4/V2 finished 19.</p>
      <p><strong>What the bytes cover.</strong> Each strip runs left to right from layer 0 to 35. One KV head holds a 128-dimensional key and value per position, plus two 16-bit norms when compressed. The ${budget} B layout averages ${(low+4)/2} key bits and uses ${(budget/512*100).toFixed(2)}% of BF16 storage. ${budget===84?'Uniform K3/V2 is an exact storage match.':'Uniform K4/V2 costs 100 B. There is no uniform 3.5-bit setting in this test.'} A smaller stored prefix can still require a large peak during prefill.</p>
      <p><strong>How to read a score.</strong> Each document has eight questions. Numeric scoring accepts grouped commas in the first number. Strict scoring stops at the first break in its digits. Finished requires a numeric hit and a natural stop before the 32-token limit. The response cards show the baseline first. Click a cell to inspect both outputs. All three views use the same responses. Questions sharing one document are correlated.</p>
      <p><strong>Target position.</strong> We locate the first digit of the unique answer in the cached prefix and divide the prefix into equal token spans. Dots mark questions in the selected third. Counts vary by span. Different keys occur at different positions, so these exploratory slices cannot isolate a position effect. ${link('move','Move the same facts through all three positions →')} See ${out('https://arxiv.org/abs/2307.03172','Lost in the Middle')} and the ${out(repo+'DEPTH.md#target-position','offset audit')}.</p>
      <p><strong>What can transfer.</strong> Use the star to evaluate the original choice on new documents. Browsing other placements is exploratory. These schedules are fixed by layer, with one seed on one RULER task. Compare the calibration methods in ${item(byId.kvmix)}, ${item(byId.ratequant)} and ${item(byId.multialloc)} separately.</p>
      <div class="links">${link('allocation?model='+model,'Uniform bit pairs →')}${link('seeds?panel=lookups&model='+model,'Three seeds →')}${link('model/'+model,'Model files →')}</div>`
    detail()
  }
  for(const key of ['size','bytes','panel','rule'])all('.depthBoard [data-'+key+']').forEach(btn=>btn.onclick=()=>{
    const v=btn.dataset[key]
    if(key==='size'||key==='bytes'){
      if(key==='size')model=v
      else budget=+v
      mode=chosen[model][budget]
      base=refs[budget]
    }else if(key==='panel')split=v
    else rule=v
    display()
  })
  display()
}
