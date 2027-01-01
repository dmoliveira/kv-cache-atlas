'use strict'

// Each cell always represents three adjacent examples in one task and checkpoint.
function taskResults(q) {
  const {rows,retest,retestTask,extended,tasks,policies,models:checkpoints,limit,steps}=window.ATLAS.transfer
  const choose=(obj,field,fallback)=>Object.hasOwn(obj,q.get(field))?q.get(field):fallback
  const metrics={credit:'Mean credit',hits:'Full credit',caps:'Capped'}
  const short=['Single key','Many keys','Four values','Variables','Retrieval','Counting']
  let model=choose(checkpoints,'model','vl4')
  let mode=choose(policies,'mode','tq4')
  let task=choose(tasks,'task','niah_multivalue')
  let metric=choose(metrics,'metric','credit')
  let cap=Number(q.get('cap'))===extended?extended:limit
  const answerLimit=t=>t===retestTask?cap:limit
  const keys=Object.keys(tasks)
  const format=n=>count(+n.toFixed(1))
  const percent=x=>format(100*x)+'%'
  const mean=a=>a.reduce((s,x)=>s+x,0)/a.length
  const mib=r=>format(r.cache_bytes/2**20)
  const capped=r=>r.stop==='cap'
  const repo='https://github.com/dmoliveira/kv-cache-atlas/tree/v1.5.0/checks/transfer'
  const notes={
    full:'All positions in BF16. Every cache starts from the same full prefill for this checkpoint and prompt.',
    a4:'Affine quantization keeps all positions. Each group of 64 scalars also stores a scale and a bias.',
    tq4:'MLX-VLM TurboQuant keeps every position. The 4-bit payload includes per-vector metadata.',
    recent:'Keep the last quarter of the prefix once, before the question. Earlier keys are no longer available.',
    sink:'Keep the first four positions and fill the remaining quarter-budget with the newest positions. This is a single eviction step.',
    norm:'Keep the first four and last 64 positions. Fill each KV head’s remaining slots with the smallest key norms, then restore position order.'
  }
  const group=(m,t,n=answerLimit(t))=>(n===extended?retest:rows).filter(r=>r.model===model&&r.mode===m&&(!t||t===r.task))
  function values(batch){
    const hits=batch.filter(r=>r.score===1).length
    const caps=batch.filter(capped).length
    const credit=mean(batch.map(r=>r.score))
    const value={credit,hits:hits/3,caps:caps/3}[metric]
    return {hits,caps,credit,value,label:metric==='credit'?percent(credit):(metric==='caps'?caps:hits)+'/3'}
  }
  function control(data,field,label){
    return `<div class="taskSwitch" role="group" aria-label="${label}">${Object.entries(data).map(([id,text])=>`<button type="button" data-${field}="${id}">${text}</button>`).join('')}</div>`
  }
  main.innerHTML=`<div class="wrap page resultsPage taskPage">
    ${resultHeader('tasks','Compare six cache policies on the same 18 prompts from RULER and LongBench.','task-runs','CSV · '+(rows.length+retest.length)+' answers')}
    ${taskTabs('tasks')}
    <section class="panel taskPanel" aria-labelledby="taskTitle">
      <div class="taskHero">
        <div><div class="eyebrow">Apple M5 Pro · 64 GiB · MLX</div><h2 id="taskTitle">Which answers survive?</h2>
        <p>Text only · 4-bit weights · 7,503–16,289 prefix tokens</p></div>
        ${control(checkpoints,'checkpoint','Checkpoint')}
      </div>
      <div class="taskBody">
        <div class="taskTop">${control(metrics,'grading','Cell metric')}<div id="taskKey"></div></div>
        <div id="taskGrid"></div>
        <div class="capToggle">
          <div><b>Four values · answer limit</b><span id="capEffect" aria-live="polite"></span></div>
          ${control({[limit]:limit+' tokens',[extended]:extended+' tokens'},'cap','Answer limit for four values only')}
        </div>
        <div class="taskHint"><p id="gradingNote"></p><button type="button" id="jumpAnswers">See selected answers ↓</button></div>
      </div>
    </section>
    <section class="panel taskDetail" id="taskAnswers" tabindex="-1" aria-live="polite"></section>
    <section class="panel taskMethod"><h2>How to read this pilot</h2>
      <p>Each cell covers the first three examples of one task. The same tokens go to both checkpoints. These small samples use a Qwen chat wrapper and a ${limit}-token answer limit. We repeated the four-value task at ${extended} tokens after seeing truncated answers. Only that column switches. Every repeat starts with the original generated tokens. The 36 repeats use the same prompts and stay separate from the 216 original answers.</p>
      <p><strong>RULER</strong> gives credit for each expected string found in the answer, ignoring case. <strong>LongBench</strong> scores the proportion of numbers in the answer equal to the target. Extra words can earn full credit. A capped response can still contain the answer.</p>
      <p>The active KV column measures stored cache bytes before asking the question. All branches share the dense prefill. The three eviction variants keep one quarter of the positions once and preserve absolute positions. These variants test selection rules without reproducing a full streaming system. Setup and answer timings reflect a shared Mac under varying load.</p>
      <div class="links">${link('visibility','Test question visibility →')}${link('entry/ruler','RULER')}${link('entry/longbench','LongBench')}${link('results?study=fastkv','Published RULER curves →')}${link('results?study=compresskv','Published LongBench scores →')}${out(repo,'Protocol & raw runs')}</div>
    </section>
  </div>`
  function renderMatrix(){
    for(const [field,chosen] of [['checkpoint',model],['grading',metric],['cap',String(cap)]]){
      all(`[data-${field}]`).forEach(b=>b.setAttribute('aria-pressed',String(b.dataset[field]===chosen)))
    }
    const warm=metric==='caps'
    const info={
      credit:'Average partial credit on three examples. Select a cell to compare answers with full KV.',
      hits:'Answers with 100% credit, including any that reached the output limit.',
      caps:'Answers that reached their output limit. A cap can cut off a correct response.'
    }
    $('#gradingNote').textContent=info[metric]
    $('#taskKey').innerHTML=`<span>${metric==='credit'?'0%':'0/3'}</span>${[0,1,2,3,4].map(i=>`<i class="heat${i}"></i>`).join('')}<span>${metric==='credit'?'100%':'3/3'}</span>`
    $('.taskPanel').classList.toggle('capMode',warm)
    const ref=group('full')
    $('#taskGrid').innerHTML=`<table class="taskMatrix"><caption class="srOnly">${checkpoints[model]} · ${metrics[metric]} by cache policy and task</caption>
      <thead><tr><th scope="col" rowspan="2">Cache policy</th><th scope="col" rowspan="2">Active KV</th><th scope="colgroup" colspan="4">RULER</th><th scope="colgroup" colspan="2">LongBench</th></tr>
      <tr>${short.map((name,i)=>`<th scope="col" title="${tasks[keys[i]][1]}"><span class="taskWide">${name}${cap===extended&&keys[i]===retestTask?' · 128':''}</span><span class="taskNarrow">${["Single","Keys",cap===extended?"4 · 128":"Four","Vars","Find","Count"][i]}</span></th>`).join('')}</tr></thead>
      <tbody>${Object.entries(policies).map(([m,name])=>{
        const batch=group(m)
        const bytes=mean(batch.map((r,i)=>r.cache_bytes/ref[i].cache_bytes))
        return `<tr data-policy="${m}"><th scope="row">${name}</th><td><div class="taskBytes">${percent(bytes)}<span><i style="width:${100*bytes}%"></i></span></div></td>
          ${keys.map(t=>{
            const {value,label}=values(group(m,t))
            const degree=value===0?0:value===1?4:value<.34?1:value<.67?2:3
            const title=`${name} · ${tasks[t][1]} · ${metrics[metric]} ${label}`
            return `<td><button class="cellScore heat${degree}" type="button" data-m="${m}" data-t="${t}" aria-controls="taskAnswers" aria-label="${title}" title="${title}">${label}</button></td>`
          }).join('')}</tr>`
      }).join('')}</tbody></table>`
    all('.cellScore').forEach(el=>el.onclick=()=>{mode=el.dataset.m;task=el.dataset.t;renderAnswers()})
    renderAnswers()
  }
  function answer(r,label){
    return `<div class="taskAnswer"><div><b>${label}</b><span>${percent(r.score)}</span>${capped(r)?`<em>${answerLimit(r.task)}-token cap</em>`:''}</div>
      <pre>${safe(r.response||'∅')}</pre>
      <small>${r.tokens.length} tokens · ${mib(r)} MiB · ${count(Math.round(r.first_ms))} ms to first token</small></div>`
  }
  function renderAnswers(){
    all('.cellScore').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.m===mode&&el.dataset.t===task)))
    all('.taskMatrix tr[data-policy]').forEach(el=>el.classList.toggle('chosen',el.dataset.policy===mode))
    const scores=[limit,extended].map(n=>percent(values(group(mode,retestTask,n)).credit))
    $('#capEffect').textContent=`${policies[mode]} earned ${scores[0]} at 32 tokens and ${scores[1]} at 128. Other tasks stay at 32.`
    const batch=group(mode,task)
    const full=group('full',task)
    const {credit,caps,hits}=values(batch)
    const [suite,title,question]=tasks[task]
    const route={tq4:'tq',sink:'stream',norm:'knorm',recent:'window'}[mode]
    const sample=batch[0]
    const rate=steps*1000/[...sample.trace_ms].sort((a,b)=>a-b)[1]
    $('#taskAnswers').innerHTML=`<div class="taskBreakdown">
      <div><div class="eyebrow">${suite} · ${checkpoints[model]} · ${answerLimit(task)}-token limit</div><h2>${title} <span>· ${policies[mode]}</span></h2><p>${question}</p></div>
      <div class="taskSummary"><div>Mean credit<b>${percent(credit)}</b></div><div>Full credit<b>${hits}/3</b></div><div>Capped<b>${caps}/3</b></div></div></div>
      <p class="taskNote">${notes[mode]}</p>
      ${batch.map((r,i)=>`<article class="taskExample ${mode==='full'?'taskSolo':''}">
        <div class="taskTarget"><small>Example ${i+1} · ${count(r.prefix)} prefix</small><b>Expected</b><code>${safe(r.targets.join(' · '))}</code></div>
        ${mode!=='full'?answer(full[i],'Full KV'):''}${answer(r,policies[mode])}
      </article>`).join('')}
      <details class="taskTiming"><summary>Timing and provenance for these prompts</summary>
        <p>First-token time starts with the question on a ready cache. The shared prefill and policy setup are separate. For example 1 we also forced ${steps} identical decode steps three times on the trimmed cache. The median trial gives ${format(rate)} steps/s.</p>
        <p>Trial durations in ms · ${sample.trace_ms.map(format).join(' / ')}</p>
        ${batch.map(r=>`<p><b>${task} · ${safe(r.source_id)}</b><br>Prefill ${format(r.prefill_ms)} ms · setup ${format(r.setup_ms)} ms · answer ${format(r.wall_ms)} ms · ${count(r.kept)} retained positions<br><code>SHA-256 ${r.digest}</code></p>`).join('')}
      </details>
      <div class="links">${pick(model)}${out(models[model].files,'Pinned files')}${route?link('entry/'+route,'Related method →'):''}${link('mac?model='+model,'1K–4K lookups →')}${out(repo.replace('/tree/','/blob/')+'/runs/'+model+(answerLimit(task)===extended?'-'+extended:'')+'.jsonl','Raw answers')}</div>`
    taskLinks(model,cap,mode,task)
    sync('tasks',{model,mode,task,metric:metric==='credit'?'':metric,cap:cap===limit?'':cap})
  }
  all('[data-cap]').forEach(el=>el.onclick=()=>{cap=+el.dataset.cap;task=retestTask;renderMatrix()})
  all('[data-checkpoint]').forEach(el=>el.onclick=()=>{model=el.dataset.checkpoint;renderMatrix()})
  all('[data-grading]').forEach(el=>el.onclick=()=>{metric=el.dataset.grading;renderMatrix()})
  $('#jumpAnswers').onclick=()=>{$('#taskAnswers').focus({preventScroll:true});$('#taskAnswers').scrollIntoView({block:'start'})}
  renderMatrix()
}
