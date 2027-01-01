'use strict'

// Compare matched prompts. Only the signals used for ranking the prefix change.
function visibilityResults(q){
  const {rows,tasks,probes,divisors,heads,layers,bins,blocks}=window.ATLAS.visibility
  const earlier=window.ATLAS.transfer
  const checkpoints=earlier.models
  const taskIds=Object.keys(tasks)
  const rules={full:'Full KV',...probes}
  const references={...rules,...earlier.policies}
  const short=['Single key','Competing keys','Four values','Variables','Paragraph']
  const description={
    tail:'The last 32 queries in the document determine which earlier positions survive.',
    other:'A different question from the same task guides selection. The model then answers the original question.',
    asked:'The actual question guides selection. The model then reads it again with the smaller cache.'
  }
  const repo='https://github.com/dmoliveira/kv-cache-atlas/tree/v1.6.0/checks/visibility'
  const valid=(field,obj,fallback)=>Object.hasOwn(obj,q.get(field))?q.get(field):fallback
  let model=valid('model',checkpoints,'vl4')
  let mode=valid('mode',probes,'asked')
  let ref=valid('ref',references,'full')
  let task=valid('task',tasks,'niah_multikey_2')
  let index=validIndex([0,1,2],q.get('index'),0)
  let budget=divisors.includes(+q.get('budget'))?+q.get('budget'):16
  const pct=x=>Number((x*100).toFixed(1))+'%'
  const size=r=>Number((r.cache_bytes/2**20).toFixed(1)).toLocaleString('en-US')+' MiB'
  const sum=xs=>xs.reduce((a,b)=>a+b,0)
  const mean=batch=>sum(batch.map(r=>r.score))/batch.length
  const ms=n=>count(Math.round(n))+' ms'
  const slots=probe=>probe==='full'?'full':probe+budget
  const group=(probe,t)=>rows.filter(r=>r.model===model&&r.mode===slots(probe)&&(!t||r.task===t))
  // Match by task and index, never by order of execution. Four-value runs use
  // the previous 128-token follow-up to match the current decoding limit.
  const matchRow=(probe,row)=>{
    const cohort=Object.hasOwn(rules,probe)?rows:row.task===earlier.retestTask?earlier.retest:earlier.rows
    const id=Object.hasOwn(rules,probe)?slots(probe):probe
    return cohort.find(r=>r.model===model&&r.mode===id&&r.task===row.task&&r.index===row.index)
  }
  const sample=probe=>group(probe,task).find(r=>r.index===index)
  const switcher=(field,label,options)=>`<div role="group" class="taskSwitch" aria-label="${label}">${Object.entries(options).map(([k,v])=>`<button type="button" data-${field}="${k}">${v}</button>`).join('')}</div>`
  main.innerHTML=`<div class="wrap page resultsPage probePage">
    ${resultHeader('visibility','Change what the selector sees before it discards tokens. Every branch answers the same question.','visibility','CSV · '+rows.length+' answers')}
    <div class="visibilityBoard panel">
      <div class="taskHero">
        <div><div class="eyebrow">Apple M5 Pro · 64 GiB · Text only</div><h2>Does the selector need the question?</h2>
        <p>Qwen3-VL · 4-bit weights · BF16 cache · 15 prompts per checkpoint</p></div>
        <div class="probeControls">
          ${switcher('network','Checkpoint',{vl4:'4B',vl8:'8B'})}
          ${switcher('budget','Prefix retained',Object.fromEntries(divisors.map(d=>[d,100/d+'% kept'])))}
        </div>
      </div>
      <div class="probeBody">
        <div id="probeScores" aria-live="polite"></div>
        <div class="probeHeading"><h3>Which positions survived?</h3>
          <div class="probeInputs">
            ${select('probeTask','Task',taskIds.map((id,i)=>[id,short[i]]))}
            ${switcher('example','Example',{0:'1',1:'2',2:'3'})}
          </div>
        </div>
        <div id="probeDetail"></div>
      </div>
    </div>
    <section class="panel taskDetail" id="probeAnswers" aria-live="polite"></section>
    <section class="panel taskMethod">
      <h2>What the experiment isolates</h2>
      <p>A reusable document cache may be built before anyone knows the question. Here we change only which 32 query vectors guide selection. The other question comes from the next example in the same task, cycling back after the third. It shares the task format and answer cue. A different question can still point to useful parts of the document.</p>
      <p><strong>Paired answers.</strong> Each mark compares the full-credit outcome of one prompt, from the reference to the selected rule. A dot means the outcome stayed the same, even if partial credit changed. Switch the reference to TurboQuant to compare with the earlier experiment on these same 15 prompts. All 30 full-cache answers matched token for token across the two runs.</p>
      <p><strong>Costs.</strong> Every selector starts from a full prefill. Both question probes run an extra pass against the full document. Their keys, values and first predictions are discarded. The retained bytes measure the stored prefix before generation. They cannot establish a lower peak or faster inference.</p>
      <p><strong>Method.</strong> For each layer and KV head we keep four starting positions and the last 32. We average attention over the remaining candidates, smooth over five positions and select the highest scores. Kept tokens retain their original order and rotary positions. This is a SnapKV-inspired experiment implemented separately from MLX-VLM.</p>
      <p><strong>Grading.</strong> Four RULER tasks score the fraction of expected strings present. LongBench retrieval scores the fraction of returned numbers that match. Each task has three fixed examples. The four-value task allows 128 output tokens and the rest allow 32. We excluded counting because all its questions were identical. Results describe this sample only.</p>
      <div class="links">${link('results?study=visibility','Published audit →')}${link('results?study=taskpress&set=1','TaskPress →')}${link('entry/snap','SnapKV →')}${link('tasks?cap=128','Compare with quantization →')}${out(repo,'Code and protocol')}${out(repo+'/runs','Raw observations')}</div>
    </section>
  </div>`
  function scores(){
    if(ref===mode)ref='full'
    const lines=Object.entries(rules).map(([id,label])=>{
      const batch=group(id)
      const strict=batch.filter(r=>r.score===1).length
      const tiles=taskIds.map((t,i)=>{
        const credit=mean(group(id,t))
        const text=`${label}, ${short[i]}, ${pct(credit)} mean credit`
        const cell=`<span>${pct(credit)}</span>`
        const color=`style="--tile:${Math.round(credit*100)}%"`
        return `<td>${id==='full'?`<span class="baseScore" ${color}>${cell}</span>`:
          `<button type="button" class="probeCell" data-probe="${id}" data-task="${t}" aria-label="${text}" title="${text}" aria-pressed="${id===mode&&task===t}" ${color}>${cell}</button>`}</td>`
      }).join('')
      return `<tr><th scope="row">${label}</th>${tiles}<td class="probeMean">${pct(mean(batch))}</td><td>${strict}/${batch.length}</td></tr>`
    }).join('')
    const current=group(mode)
    const matched=current.map(r=>matchRow(ref,r))
    const shifts=current.map((r,i)=>Number(r.score===1)-Number(matched[i].score===1))
    const dots=current.map((r,i)=>{
      const direction=shifts[i]
      const label=direction>0?'Gained':direction<0?'Lost':'Unchanged'
      const name=`${short[taskIds.indexOf(r.task)]}, example ${r.index+1} · ${label} · ${pct(matched[i].score)} → ${pct(r.score)}`
      return `<button type="button" data-pair="${i}" class="pair${label}" title="${name}" aria-label="${name}" aria-pressed="${r.task===task&&r.index===index}">${direction>0?'+':direction<0?'−':'·'}</button>`
    }).join('')
    const referenceLabel=references[ref]
    const old=!Object.hasOwn(rules,ref)
    const fullBytes=sum(group('full').map(r=>r.cache_bytes))
    const retained=xs=>Number((100*sum(xs.map(r=>r.cache_bytes))/fullBytes).toFixed(2))+'%'
    const sizes=retained(current)===retained(matched)?`Both kept ${retained(current)} of full KV.`:`Prefix bytes · ${retained(matched)} → ${retained(current)} of full KV.`
    const changes=`${shifts.filter(v=>v>0).length} gained · ${shifts.filter(v=>v<0).length} lost`
    $('#probeScores').innerHTML=`<div class="probeLabel"><b>Mean credit by task</b><span>3 examples per task · select a colored score</span></div>
      <table class="probeTable"><caption class="srOnly">${checkpoints[model]}, ${100/budget}% retained. Task averages and full-credit counts.</caption>
      <thead><tr><th scope="col">Selection</th>${short.map((text,i)=>`<th scope="col"><span>${i===4?'LongBench':'RULER'}</span>${text}</th>`).join('')}<th scope="col">Mean</th><th scope="col">Full credit</th></tr></thead><tbody>${lines}</tbody></table>
      <div class="probeShift">
        <div><b>${probes[mode]} vs.</b>${select('probeBase','Compare against',Object.entries(references).filter(([id])=>id!==mode))}</div>
        <div class="pairMarks" role="group" aria-label="Full credit changes. Open a prompt to inspect both answers.">${dots}</div>
        <span>${changes}</span>
      </div>
      <p class="pairKey">Select a mark to inspect a prompt. Full credit · <b>${matched.filter(r=>r.score===1).length}/15</b> → <b>${current.filter(r=>r.score===1).length}/15</b>. ${sizes}${old?' '+referenceLabel+' uses the earlier task runs with matching output limits.':''}</p>`
    $('#probeBase').value=ref
    $('#probeBase').oninput=e=>{
      ref=e.target.value
      render()
      $('#probeBase').focus({preventScroll:true})
    }
    all('[data-pair]').forEach(b=>b.onclick=()=>{
      const row=current[+b.dataset.pair]
      task=row.task
      index=row.index
      render()
      $('.pairMarks [aria-pressed=true]').focus({preventScroll:true})
      $('.probeHeading').scrollIntoView({block:'nearest'})
    })
    all('.probeCell').forEach(b=>b.onclick=()=>{
      mode=b.dataset.probe
      task=b.dataset.task
      render()
      $('.probeCell[aria-pressed=true]').focus({preventScroll:true})
    })
  }
  function mask(r){
    const groupSize=layers/blocks
    const ticks=r.spans.map(([start,end],i)=>`<i style="left:${50*(start+end)/r.prefix}%" title="${safe(r.targets[i])} · position ${count(start+1)}"></i>`).join('')
    const grid=r.hist.map((counts,i)=>{
      const range=`${1+i*groupSize}–${(i+1)*groupSize}`
      const cells=counts.map((n,j)=>{
        const lo=Math.floor(j*r.prefix/bins),hi=Math.floor((j+1)*r.prefix/bins)
        const fraction=n/(heads*groupSize*(hi-lo))
        const hint=`Layers ${range} · tokens ${count(lo+1)}–${count(hi)} · ${pct(fraction)} retained`
        return `<button type="button" tabindex="${i+j===0?0:-1}" data-bin="${i*bins+j}" aria-label="${hint}" style="--heat:${Math.sqrt(fraction)*100}%"></button>`
      }).join('')
      return `<div class="probeLine"><span>${range}</span><div>${cells}</div></div>`
    }).join('')
    return `<div class="probeMap">
      <div class="mapHeader"><span>Layers</span><b>Prefix position</b><span>0% <i></i> 100% kept</span></div>
      <div class="mapTicks" aria-hidden="true">${ticks}</div>
      <div class="mapGrid" role="group" aria-label="Kept fraction by layer and position. Use arrow keys to inspect cells.">${grid}</div>
      <div class="axisTicks"><span>1</span><span>${count(Math.floor(r.prefix/2))}</span><span>${count(r.prefix)}</span></div>
      <div id="mapReading" aria-live="polite">${ticks?'Orange markers show the reference numbers. ':''}Inspect a cell for its share. Color uses a square-root scale.</div>
    </div>`
  }
  function trace(r){
    if(!r.spans.length)return `<div class="probeTrace"><b>Expected answer</b><p>${safe(r.targets.join(' · '))}</p><small>Span coverage is available for the three numeric retrieval tasks. This task requires ${r.task==='vt'?'following a chain of assignments':'matching an abstract to a paragraph'}.</small></div>`
    return `<div class="probeTrace"><b>All seven digits together</b>
      ${r.complete.map((counts,i)=>{
        const n=sum(counts), hit=r.response.includes(r.targets[i])
        return `<div class="probeTarget"><code>${safe(r.targets[i])}</code><span>${n}/${heads*layers}</span><strong class="${hit?'foundNumber':'missedNumber'}">${hit?'Found':'Missed'}</strong></div>`
      }).join('')}
      <small>Count of layer and KV-head pairs that kept every digit. “Found” checks the generated answer separately.</small></div>`
  }
  function detail(){
    const r=sample(mode),full=sample('full')
    $('#probeDetail').innerHTML=`<div class="probePick">
        <div>${Object.entries(probes).map(([key,name])=>`<button type="button" data-rule="${key}" aria-pressed="${key===mode}">${name}</button>`).join('')}</div>
        <span>${count(r.kept)} / ${count(r.prefix)} positions · ${size(r)} of ${size(full)}</span>
      </div>
      <p class="probeExplain">${description[mode]}</p><div class="probeDisplay">${mask(r)}${trace(r)}</div>`
    all('[data-rule]').forEach(b=>b.onclick=()=>{
      mode=b.dataset.rule
      render()
      $('[data-rule][aria-pressed=true]').focus({preventScroll:true})
    })
    const cells=all('[data-bin]')
    const show=cell=>$('#mapReading').textContent=cell.getAttribute('aria-label')
    cells.forEach((cell,i)=>{
      cell.onpointerenter=cell.onfocus=()=>show(cell)
      cell.onclick=()=>show(cell)
      cell.onkeydown=e=>{
        const step={ArrowUp:-bins,ArrowDown:bins,ArrowLeft:-1,ArrowRight:1}[e.key]
        if(!step)return
        e.preventDefault()
        const next=cells[i+step]
        if(next){
          cell.tabIndex=-1
          next.tabIndex=0
          next.focus({preventScroll:true})
        }
      }
    })
  }
  function answers(){
    const r=sample(mode)
    const visible=Object.hasOwn(rules,ref)?rules:{...rules,[ref]:references[ref]}
    const body=Object.entries(visible).map(([key,label])=>{
      const row=matchRow(key,r)
      return `<article class="probeResponse ${key===mode?'active':key===ref?'referenceAnswer':''}">
        <header><h3>${label}</h3><b>${pct(row.score)}</b></header>
        <p>${safe(row.response)||'<em>Empty answer</em>'}</p>
        <small>${key===ref?'Reference · ':''}${size(row)}<br>${row.tokens.length} tokens · ${row.stop==='cap'?'limit reached':'end of generation'}</small>
      </article>`
    }).join('')
    const cost=Object.entries(rules).map(([key,label])=>{
      const item=sample(key)
      return `<tr><th scope="row">${label}</th>${['probe','rank','setup','first','wall'].map(k=>`<td>${item[k+'_ms']?Number(item[k+'_ms'].toFixed(1)).toLocaleString('en-US'):'—'}</td>`).join('')}</tr>`
    }).join('')
    $('#probeAnswers').innerHTML=`<h2>${tasks[task][1]} · Example ${index+1}</h2>
      <p class="probeExplain">${tasks[task][2]} Expected <strong>${safe(r.targets.join(' · '))}</strong>. Output limit ${r.cap} tokens.</p>
      <div class="probeResponses${Object.hasOwn(rules,ref)?'':' withReference'}">${body}</div>
      <details class="probeCost"><summary>Timing and source records</summary>
        <p>One observation in milliseconds. Shared prefill took ${ms(r.prefill_ms)}. Probe uses the full prefix. Ranking is shared across budgets. First token is part of answer time. Output lengths and system load vary.</p>
        <table><thead><tr><th scope="col">Selection</th><th scope="col">Probe</th><th scope="col">Rank</th><th scope="col">Gather</th><th scope="col">First token</th><th scope="col">Answer</th></tr></thead><tbody>${cost}</tbody></table>
        <p>${safe(task)} · source ${safe(r.source_id)} · question ${r.question} tokens · other question from example ${r.other_index+1} (${r.other_length} tokens)</p>
        <p>Input SHA-256 <code>${r.input_sha256}</code><br>Selected indices SHA-256 <code>${r.selection_sha256}</code></p>
      </details>
      <div class="links">${link('reuse?model='+model+'&budget='+budget+'&index='+index,'Try four questions on one document →')}${link('model/'+model,checkpoints[model]+' files →')}${link(`tasks?model=${model}&mode=tq4&task=${task}&cap=128`,'Same task with TurboQuant →')}${out(repo.replace('/tree/','/blob/')+'/runs/'+model+'.jsonl','Source JSONL')}</div>`
  }
  function render(){
    $('#probeTask').value=task
    for(const [field,value] of [['network',model],['budget',budget],['example',index]]){
      all(`[data-${field}]`).forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[field]===String(value))))
    }
    scores()
    detail()
    answers()
    sync('visibility',{model,budget,mode,task,index:String(index),ref:ref==='full'?'':ref})
  }
  $('#probeTask').oninput=e=>{task=e.target.value;render()}
  all('[data-network]').forEach(b=>b.onclick=()=>{model=b.dataset.network;render()})
  all('[data-example]').forEach(b=>b.onclick=()=>{index=+b.dataset.example;render()})
  all('[data-budget]').forEach(b=>b.onclick=()=>{budget=+b.dataset.budget;render()})
  render()
}
