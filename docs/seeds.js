'use strict'

// A seed changes only the quantizer's signs. Every column reuses the same tokenized inputs.
function taskTabs(active){
  const views=[['tasks','Six policies'],['seeds','Seeds · 6 tasks'],['lookups','Seeds · 24 lookups']]
  return `<nav class="guideTabs seedTabs" aria-label="Task experiments">${views.map(([id,t])=>`<a data-panel="${id}" href="#${id==='tasks'?'tasks':'seeds?panel='+id}" ${id===active?'aria-current="page"':''}>${t}</a>`).join('')}</nav>`
}
function taskLinks(model,cap,mode,task,index=0){
  const common='model='+model+'&cap='+cap
  const prompt='&task='+task+'&index='+index
  const pair=['tq4','tq3','tq42','tq24'].includes(mode)?mode:'tq42'
  $('.seedTabs [data-panel=tasks]').href='#tasks?'+common+'&mode=tq4&task='+task
  $('.seedTabs [data-panel=seeds]').href='#seeds?panel=tasks&'+common+'&mode='+pair+prompt
  $('.seedTabs [data-panel=lookups]').href='#seeds?panel=lookups&model='+model+'&mode='+pair+(task==='niah_multikey_2'?'&index='+index:'')
}

function seedResults(q){
  const {rows,lookups,methods,seeds}=window.ATLAS.seeds
  const {tasks,limit,extended,retestTask}=window.ATLAS.transfer
  const keys=Object.keys(tasks)
  const modes=Object.keys(methods).filter(m=>m!=='full')
  const lookup=q.get('panel')==='lookups'
  const panel=lookup?'lookups':'tasks'
  const data=lookup?lookups:rows
  const modelIDs=Object.keys(window.ATLAS.transfer.models)
  let model=modelIDs.includes(q.get('model'))?q.get('model'):modelIDs[0]
  let mode=modes.includes(q.get('mode'))?q.get('mode'):'tq42'
  let cap=q.get('cap')===String(limit)?limit:extended
  let strict=q.get('grade')==='strict'
  let pairSeed=seeds.find(s=>String(s)===q.get('seed'))??seeds[0]
  const ids=[0,1,2],letters=[...'ABCDEFGH']
  const doc=validIndex(ids,q.get('index'),0)
  const tasksShort=['Single key','Many keys','Four values','Variables','Retrieval','Counting']
  const groups=lookup?ids.map(i=>'Doc '+(i+1)):tasksShort
  const fields=lookup?letters:['1','2','3']
  const n=groups.length*fields.length
  const initialTask=keys.includes(q.get('task'))?q.get('task'):retestTask
  let selected=lookup?doc*8+validIndex(letters,q.get('asked'),0):keys.indexOf(initialTask)*3+doc
  const id=r=>lookup?r.index*8+r.asked:keys.indexOf(r.task)*3+r.index
  const table=new Map(data.map(r=>[[r.model,r.mode,r.seed,id(r)].join('/'),r]))
  const row=(m,s,i=selected)=>table.get([model,m,s,i].join('/'))
  const full=i=>row('full',null,i)
  const indices=Array.from({length:n},(_,i)=>i)
  const batch=(m,s)=>indices.map(i=>row(m,s,i))
  const perPrompt=(m,i)=>seeds.map(s=>row(m,s,i))
  const short=r=>!lookup && cap===limit && r.task===retestTask
  const credit=r=>lookup&&strict?r.strict_score:short(r)?r.short_score:r.score
  const pass=r=>credit(r)===1
  const hits=xs=>xs.filter(pass).length
  const length=r=>short(r)?Math.min(limit,r.tokens.length):r.tokens.length
  const capped=r=>length(r)===(short(r)?limit:r.cap)
  const answer=r=>short(r)?r.early:r.response
  const pct=(x,d=1)=>Number((x*100).toFixed(d))+'%'
  const cost=xs=>xs.reduce((s,r)=>s+length(r),0)
  const title=m=>m==='full'?'Full BF16':'K'+methods[m][0]+' / V'+methods[m][2]
  const defaultBase=()=>mode==='tq4'?'tq42':'tq4'
  const validBase=m=>Object.hasOwn(methods,m)&&m!==mode
  let base=validBase(q.get('base'))?q.get('base'):defaultBase()
  const baseSeed=s=>base==='full'?null:s
  const rank=r=>pass(r)?'yes':credit(r)===0?'no':'part'
  const format=(m,s)=>`<span>${hits(batch(m,s))}<small>/${n}</small></span>`
  const buttonSet=(label,key,pairs)=>`<div><span>${label}</span><div class="taskSwitch" aria-label="${label}" role="group">
    ${pairs.map(([v,t])=>`<button type="button" data-${key}="${v}">${t}</button>`).join('')}</div></div>`
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.10.0/checks/transfer/'
  main.innerHTML=`<div class="wrap page resultsPage seedPage">
    ${resultHeader('tasks','Change only the TurboQuant seed and check which answers still earn full credit.',lookup?'seed-lookups':'seeds','CSV · '+data.length+' rows')}
    ${taskTabs(lookup?'lookups':'seeds')}
    <section class="panel taskPanel seedBoard">
      <div class="taskHero">
        <div><div class="eyebrow">Apple M5 Pro · 64 GiB · MLX-VLM</div>
          <h2>Does the result depend on the seed?</h2>
          <p>Qwen3-VL · 4-bit weights · ${lookup?'Three documents × eight questions':'Six tasks × three prompts'} · Greedy decoding</p></div>
        <div class="reuseControls">${buttonSet('Model','size',[['vl4','4B'],['vl8','8B']])}
          ${lookup?buttonSet('First number','grade',[['numeric','Numeric'],['strict','Strict']]):
            buttonSet('Four-value limit','limit',[[limit,'32 tokens'],[extended,'128 tokens']])}</div>
      </div>
      <div class="seedInside">
        <div class="seedHeadline"><h3>Full-credit answers</h3><span id="seedBaseline"></span></div>
        <p class="seedNote">A seed changes the signs used to quantize the cache. Each column tests the same ${n} prompts. Select a row to inspect it.</p>
        <div class="seedChart">
          <div class="seedHeader"><b>Key / value bits</b>${seeds.map(s=>`<b>Seed ${s}</b>`).join('')}<b>Full credit across the three seeds</b></div>
          ${modes.map(m=>`<button type="button" class="seedRow" data-pair="${m}" aria-controls="seedResults seedPrompt"></button>`).join('')}
        </div>
        <div class="seedLegend">
          <span><i class="steady"></i>All three seeds</span><span><i class="mixed"></i>One or two</span><span><i class="never"></i>No seed</span>
        </div>
      </div>
      <div id="seedResults" aria-live="polite"></div>
    </section>
    <section class="panel seedDetails">
      <div class="seedHeadline"><h3 id="seedQuestionTitle"></h3><button type="button" id="seedNext"></button></div>
      <p class="seedNote">Each cell is one prompt. The three marks show seeds 0, 17 and 42 in order. Pick a cell to compare the raw answers.</p>
      <div class="seedEntries ${lookup?'wide':''}">
        <span>${lookup?'Ask':'Example'}</span>${fields.map(f=>`<b>${f}</b>`).join('')}
        ${groups.map((name,g)=>`<b>${name}</b>${fields.map((f,j)=>`<button type="button" data-prompt="${g*fields.length+j}" aria-controls="seedPrompt"></button>`).join('')}`).join('')}
      </div>
      <div class="seedLegend"><span><i class="yes"></i>Full</span>${lookup?'':'<span><i class="part"></i>Partial</span>'}<span><i class="no"></i>Zero credit</span></div>
      <div id="seedPrompt" aria-live="polite"></div>
    </section>
    <section class="panel seedDetails">
      <div class="seedHeadline">
        <h3 id="seedPairTitle"></h3>
        <label class="seedAgainst">Compare with <select id="seedBase"></select></label>
      </div>
      <p class="seedNote" id="seedBudget"></p>
      <p class="seedNote">Gains and losses compare the same prompt at the same seed. BF16 uses one shared control. Select a count to step through the affected prompts.</p>
      <div class="seedChanges"></div>
      <p class="seedNote">Output tokens include all ${n} answers. A gain means the prompt reached full credit. Partial scores remain visible in the answer cards.</p>
      <div class="seedInfo" id="seedPaired" tabindex="-1">
        <div class="seedHeadline"><h3 id="pairSource"></h3>${buttonSet('Matched seed','matched',seeds.map(s=>[s,s]))}</div>
        <div id="pairText" aria-live="polite"></div>
      </div>
    </section>
    <section class="panel seedDetails">
      <h3>Reading these measurements</h3>
      ${lookup?`<p>Numeric accepts properly grouped commas in the first number. Strict takes the first uninterrupted digit run. The 32-token limit applies throughout. The seed-zero and BF16 rows come from the earlier bit grid. For seeds 17 and 42, question A comes from the six-task run and B–H were measured separately.</p>`:
      `<p>RULER scores the share of reference strings present. LongBench gives credit for the share of extracted numbers matching the target. The longer limit affects only the three four-value prompts. The 32-token view reads the first 32 tokens of each saved answer.</p>`}
      <p>Full BF16 has no quantizer seed. All four splits keep every position. Storage is the active prefix divided by BF16 bytes. The 4/2, 3/3 and 2/4 splits each use 100 bytes per position per KV head. The 4/4 split uses 132.</p>
      <p>Three seeds are repeated measurements on the same prompts. Three prompts appear in both panels under different grading rules. The sample covers two related text decoders. Timings include other workloads on the Mac.</p>
      <div class="links">${out(repo+'SEEDS.md','Protocol and commands')} ${out(repo+'SEEDS-RESULTS.md','All scores')} <a download href="data/seed-pairs.csv">Matched comparisons ↓</a> ${link('allocation','Original bit grid →')}</div>
    </section>
  </div>`

  function evidence(r){
    const raw=answer(r)
    if(lookup){
      const first=raw.match(strict?/\d+/:/\d+(?:,\d+)*/)?.[0]??''
      const valid=strict||!first.includes(',')||/^\d{1,3}(?:,\d{3})+$/.test(first)
      const value=valid?first.replaceAll(',',''):'Invalid grouping'
      return `<span>First number · ${safe(value||'No digits')}</span>`
    }
    if(tasks[r.task][0]==='LongBench'){
      const numbers=raw.match(/\d+/g)||[]
      const target=r.targets[0].split(' ').at(-1)
      const correct=numbers.filter(n=>n===target).length
      return `<span>${numbers.length?correct+' of '+numbers.length+' numbers match':'No digits'}</span>`
    }
    const expected=r.targets
    const text=raw.toLowerCase()
    const tags=expected.map(t=>{
      const found=text.includes(t.toLowerCase())
      return `<span class="${found?'yes':'no'}">${found?'✓':'×'} ${safe(t)}</span>`
    })
    return `<div class="seedMatches" aria-label="Reference strings found">${tags.join('')}</div>`
  }
  function alternateGrade(x){
    if(x.task!=='niah_multikey_2'||(lookup&&x.asked!==0))return ''
    const other=(lookup?rows:lookups).filter(r=>r.model===model&&r.index===x.index&&r.task===x.task&&(lookup||r.asked===0))
    const explanations=[]
    for(const r of [x,...perPrompt(mode,selected)]){
      const counterpart=other.find(t=>t.mode===r.mode&&t.seed===r.seed)
      if(!counterpart||counterpart.response!==r.response)continue
      const task=lookup?counterpart:r,probe=lookup?r:counterpart
      if(new Set([task.score,probe.score,probe.strict_score]).size>1){
        const who=r.seed===null?'BF16':'Seed '+r.seed
        explanations.push(`<b>${who}</b> · RULER ${pct(task.score)} · Numeric ${pct(probe.score)} · Strict ${pct(probe.strict_score)}`)
      }
    }
    if(!explanations.length)return ''
    const query='&model='+model+'&mode='+mode+'&index='+x.index
    const route=lookup?'seeds?panel=tasks'+query+'&task='+x.task:'seeds?panel=lookups'+query+'&asked=0'
    return `<div class="seedGradeNote">${explanations.join('<br>')}<br>This answer appears under both grading rules. RULER looks for the exact digit string anywhere. Numeric accepts grouped commas in the first number. Strict reads the first digit run. ${link(route,lookup?'View task →':'View lookup →')}</div>`
  }
  function read(){
    const x=full(selected)
    for(const b of all('.seedEntries button'))b.setAttribute('aria-pressed',+b.dataset.prompt===selected)
    const source=lookup?`Document ${x.index+1} · ${letters[x.asked]} · ${safe(x.key)}`:tasks[x.task][1]+' · Example '+(x.index+1)
    const targets=`<div class="seedTargets"><b>Expected</b>${x.targets.map(t=>`<code>${safe(t)}</code>`).join('')}</div>`
    const card=(r,label)=>`<article class="seedResponse">
        <div><strong>${label||(r.mode==='full'?'BF16':'Seed '+r.seed)}</strong><b class="${rank(r)}">${pct(credit(r))}</b></div>
        <small>${length(r)} tokens · ${capped(r)?'at limit':'end token'} · ${(r.cache_bytes/2**20).toFixed(1)} MiB prefix</small>
        ${evidence(r)}
        <code>${safe(answer(r)||'No output')}</code>
        ${answer(r)&&!answer(r).trim()?'<span>Whitespace only</span>':''}
      </article>`
    $('#seedPrompt').innerHTML=`<div class="seedHeadline"><h3>${source}</h3><span>${count(x.prefix)} prefix tokens</span></div>
      <p class="seedNote">${lookup?'Retrieve the seven-digit number.':safe(tasks[x.task][2])}</p>
      ${targets}
      ${alternateGrade(x)}
      <div class="seedAnswers">${[x,...perPrompt(mode,selected)].map(r=>card(r)).join('')}</div>
      <div class="links">${lookup?link('allocation?model='+model+'&mode='+mode+'&index='+x.index+'&asked='+x.asked+(strict?'&grade=strict':''),'Inspect seed zero →'):
        link('tasks?model='+model+'&task='+x.task+'&mode=tq4&cap='+cap,'Earlier task controls →')} ${pick(model)} </div>`
    $('#pairSource').textContent=groups[Math.floor(selected/fields.length)]+' · '+(lookup?'Question ':'Example ')+fields[selected%fields.length]+' · '+model.slice(2)+'B'
    all('[data-matched]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.matched===pairSeed))
    $('#pairText').innerHTML=`${targets}
      <div class="seedAnswers">${card(row(base,baseSeed(pairSeed)),title(base)+(base==='full'?'':' · Seed '+pairSeed))}${card(row(mode,pairSeed),title(mode)+' · Seed '+pairSeed)}</div>`
    sync('seeds',{panel,model,mode,seed:pairSeed?String(pairSeed):'',base:base===defaultBase()?'':base,task:lookup?'':x.task,index:String(x.index),asked:lookup?String(x.asked):'',cap:lookup?'':String(cap),grade:lookup&&strict?'strict':''})
    taskLinks(model,cap,mode,x.task,x.index)
  }
  function paired(){
    const ref=$('#seedBase')
    ref.innerHTML=Object.keys(methods).filter(validBase).map(m=>`<option value="${m}">${title(m)}</option>`).join('')
    ref.value=base
    const bytes=m=>row(m,m==='full'?null:0).cache_bytes/full().prefix/36/8
    const diff=bytes(mode)/bytes(base)-1
    $('#seedBudget').textContent=diff===0?`Both splits use ${bytes(mode)} bytes per position per KV head.`:
      `${bytes(base)} → ${bytes(mode)} bytes per position per KV head · ${pct(Math.abs(diff),2)} ${diff>0?'more':'less'} prefix storage.`
    $('#seedPairTitle').textContent=title(base)+' → '+title(mode)+' · Paired changes'
    const countButton=(s,type,xs)=>xs.length?`<button type="button" data-open="${xs.join(',')}" data-seed="${s}" aria-label="${xs.length} ${type} at seed ${s}. Show next.">${xs.length} ↗</button>`:'<span>0</span>'
    $('.seedChanges').innerHTML=`<div><b>Seed</b><b>Full credit</b><b>Gains</b><b>Losses</b><b>Output tokens</b></div>${seeds.map(s=>{
      const a=batch(base,baseSeed(s)),b=batch(mode,s)
      const changes=t=>indices.filter(i=>Number(pass(b[i]))-Number(pass(a[i]))===t)
      return `<div><strong>${s}</strong><span>${hits(a)} → ${hits(b)}</span>${countButton(s,'gains',changes(1))}${countButton(s,'losses',changes(-1))}<span>${cost(a)} → ${cost(b)}</span></div>`
    }).join('')}`
    all('.seedChanges [data-open]').forEach(b=>b.onclick=()=>{
      const changed=b.dataset.open.split(',').map(Number)
      const current=pairSeed===+b.dataset.seed?changed.indexOf(selected):-1
      pairSeed=+b.dataset.seed
      selected=changed[(current+1)%changed.length]
      read()
      const target=$('#seedPaired')
      target.focus({preventScroll:true})
      target.scrollIntoView({block:'center'})
    })
  }
  function draw(){
    for(const [k,v] of [['size',model],['grade',strict?'strict':'numeric'],['limit',String(cap)]]){
      all(`.seedBoard [data-${k}]`).forEach(b=>b.setAttribute('aria-pressed',b.dataset[k]===v))
    }
    $('#seedBaseline').textContent='Full BF16 · '+hits(indices.map(full))+'/'+n
    for(const b of all('.seedRow')){
      const m=b.dataset.pair
      const counts=indices.map(i=>hits(perPrompt(m,i)))
      const allThree=counts.filter(h=>h===3).length,none=counts.filter(h=>h===0).length
      const parts=[['steady',allThree,'always'],['mixed',n-none-allThree,'mixed'],['never',none,'never']]
      b.setAttribute('aria-pressed',mode===m)
      b.innerHTML=`<span class="seedType"><strong>${title(m)}</strong><small>${pct(row(m,0).cache_bytes/full().cache_bytes,2)} of BF16</small></span>
        ${seeds.map(s=>format(m,s)).join('')}
        <span class="seedBand"><span class="seedStrip">${parts.map(([c,x])=>`<i class="${c}" style="width:${pct(x/n,5)}"></i>`).join('')}</span>
          <span>${parts.map(([c,x,l])=>`<small>${x} ${l}</small>`).join('')}</span></span>`
    }
    const varied=indices.filter(i=>new Set(perPrompt(mode,i).map(credit)).size>1)
    const changed=indices.filter(i=>new Set(perPrompt(mode,i).map(answer)).size>1)
    const caps=seeds.map(s=>batch(mode,s).filter(capped).length)
    $('#seedResults').innerHTML=`<b>${title(mode)}</b><span>${varied.length}/${n} scores changed</span><span>${changed.length}/${n} outputs changed</span><span>At limit by seed · ${caps.join(' / ')}</span><button type="button">Inspect answers ↓</button>`
    $('#seedQuestionTitle').textContent=title(mode)+' · '+model.slice(2)+'B · Prompt results'
    $('#seedResults button').onclick=()=>{
      $('.seedEntries [aria-pressed=true]').focus({preventScroll:true})
      $('.seedDetails').scrollIntoView({block:'start'})
    }
    const next=$('#seedNext')
    const options=varied.length?varied:changed
    next.hidden=!options.length
    next.textContent=varied.length?'Next score change →':'Next text change →'
    next.onclick=()=>{selected=options.find(i=>i>selected)??options[0];read()}
    for(const b of all('.seedEntries button')){
      const i=+b.dataset.prompt,rs=perPrompt(mode,i)
      const label=groups[Math.floor(i/fields.length)]+' '+fields[i%fields.length]
      b.setAttribute('aria-label',label+' · '+rs.map(r=>'Seed '+r.seed+' '+pct(credit(r))).join(', '))
      b.title=b.getAttribute('aria-label')
      b.innerHTML=rs.map(r=>`<i class="${rank(r)}">${pass(r)?'✓':credit(r)?'~':'×'}</i>`).join('')
    }
    paired()
    read()
  }
  all('[data-matched]').forEach(b=>b.onclick=()=>{pairSeed=+b.dataset.matched;read()})
  all('.seedEntries button').forEach(b=>b.onclick=()=>{selected=+b.dataset.prompt;read()})
  $('#seedBase').onchange=e=>{base=e.target.value;paired();read()}
  all('.seedRow').forEach(b=>b.onclick=()=>{
    const standard=base===defaultBase()
    mode=b.dataset.pair
    if(standard||!validBase(base))base=defaultBase()
    draw()
  })
  all('.seedBoard [data-size]').forEach(b=>b.onclick=()=>{model=b.dataset.size;draw()})
  all('.seedBoard [data-grade]').forEach(b=>b.onclick=()=>{strict=b.dataset.grade==='strict';draw()})
  all('.seedBoard [data-limit]').forEach(b=>b.onclick=()=>{cap=+b.dataset.limit;selected=keys.indexOf(retestTask)*3+selected%3;draw()})
  draw()
}
