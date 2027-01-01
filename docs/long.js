'use strict'

// Pair answers only within a policy, archive stop and task. The two runtimes
// have different prefill paths, so each curve uses its own full-cache control.
function longResults(q) {
  const {pairs,profiles,tasks,manifest,alignment}=window.ATLAS.long
  const sizes=Object.keys(tasks).map(Number)
  const modes=Object.keys(profiles)
  const K=n=>n/1024+'K'
  const mib=row=>row.cache_bytes/2**20
  const precision=(v,d=1)=>count(+v.toFixed(d))
  const ms=v=>precision(v)+' ms'
  const get=(id,n)=>pairs.find(p=>p.mode===id&&p.size===n)
  const label=id=>profiles[id][1]
  const which=id=>profiles[id][0]==='MLX'?'mlx16':'cpp16'
  const file='https://huggingface.co/'+manifest.repo+'/blob/'+manifest.revision+'/'+manifest.file
  const repo='https://github.com/dmoliveira/kv-cache-atlas/tree/v1.4.0/checks/long'
  const metricOptions={
    rate:['Decode steps/s',r=>r.rate,1],
    kv:['Active KV · MiB',mib,0],
    score:['Correct out of 9',r=>r.score,0],
    prefill:['Prefill · seconds',r=>r.prefill_ms/1000,2],
    ttft:['Warm first token · ms',r=>r.ttft,1]
  }
  const groups=[['Retrieval',3],['Reasoning',2],['Python',2],['Chat',2]]
  let size=sizes.includes(+q.get('size'))?+q.get('size'):sizes.at(-1)
  let mode=modes.includes(q.get('mode'))?q.get('mode'):'tq4'
  const deepCase=tasks[size].find(t=>t.key===q.get('case'))
  let opened=deepCase?.key||''
  const tip=spec=>spec.title+(spec.depth?' · '+spec.depth+'%':'')
  const flag=pass=>pass?'✓':'×'
  const word=pass=>pass?'Pass':'Miss'
  main.innerHTML=`<div class="wrap page resultsPage longPage">
    ${resultHeader('long','One GGUF on two runtimes. Check recall, arithmetic, Python and two-turn conversations.','long-cases','252 paired answers')}
    <section class="panel longDashboard" aria-label="Long-context benchmark">
      <div class="lcBanner">
        <div><div class="eyebrow">${safe(manifest.hardware)} · Q4_0 GGUF</div><h2>Llama 3.2 1B Instruct</h2></div>
        <div class="lcSwitch" role="group" aria-label="Archive length">${sizes.map(n=>`<button data-size="${n}" aria-label="${count(n)} tokens">${K(n)}</button>`).join('')}</div>
      </div>
      <div id="lcGrid"></div>
      <div class="lcFoot"><span>Choose a row to inspect its answers.</span><span><i>✓</i> Pass <i>×</i> Miss · Both chat turns must pass</span></div>
    </section>
    <div class="lcCaveat">KV covers the populated prefix only. llama.cpp stores the chosen format during prefill. MLX converts a shared FP16 prefix. The decode test replays fixed tokens, while the answers below use greedy generation.</div>
    <section class="panel lcExplore" aria-label="Comparison across lengths">
      <div class="lcPlot">
        <div class="lcTop"><h2>Across lengths</h2>${select('metric','Chart metric',Object.entries(metricOptions).map(([id,[title]])=>[id,title]))}</div>
        <div id="lcTrend"></div>
      </div>
      <div id="lcPoint" aria-live="polite"></div>
    </section>
    <section class="lcProof" aria-label="Task pairs">
      <div class="lcTop"><div><div class="eyebrow">Same questions · shorter archive</div><h2 id="lcPairTitle"></h2></div>
      ${select('outcome','Show tasks',[['all','All outcomes'],['lost','Pass only at 1K'],['gained','Pass only when long'],['kept','Pass at both'],['missed','Miss at both']])}</div>
      <p>The 1K control keeps the same target facts at similar depths. The long archive also contains more distractors. A changed answer alone cannot identify the cause.</p>
      <div class="lcHighlights" role="group" aria-label="Filter task pairs by outcome"></div>
      <div id="lcAnswers"></div>
    </section>
    <section class="lcProtocol panel">
      <div class="eyebrow">Method · ${when(manifest.date_utc)}</div><h2>How to read this run</h2>
      <div class="lcColumns">
        <div><h3>One checkpoint</h3><p>Both engines used the same ${out(file,'GGUF')} and llama.cpp tokenizer. The two short alignment prompts matched on next token and all ten top candidates. Logit cosine similarities were ${alignment.map(r=>r.cosine).join(' and ')}. Different kernels and weight handling can still change answers.</p></div>
        <div><h3>Seven cache settings</h3><p>Compare against the 16-bit row of the same engine. llama.cpp payload comes from its block layout. MLX reports cache bytes after materialization. The TurboQuant row uses an MLX-VLM adapter. Values exclude unused slots, model weights, shared tables and temporary buffers.</p></div>
        <div><h3>One growing archive</h3><p>Times can vary under load. Prefill sums 512-token chunks. Decode takes the median of three 24-step replays. Warm latency measures from submitting a question on a populated prefix to its first token, across 11 turns. All answers stop at an end token or 24 generated tokens.</p></div>
      </div>
      <div class="links">${out(repo,'Protocol & code')} ${out(repo+'/runs','Raw JSONL')} <a download href="data/long-summary.csv">28 measurements ↓</a><a download href="data/long-cases.csv">252 paired answers ↓</a>${link('mac','1K–4K lookup tests →')}${link('entry/tq','TurboQuant research →')}</div>
    </section>
  </div>`
  restore(q,['metric','outcome'])
  function share(){
    sync('long',{size,mode,metric:val('metric')==='rate'?'':val('metric'),outcome:val('outcome')==='all'?'':val('outcome'),case:opened})
  }
  function grid(){
    const rows=modes.map(m=>get(m,size).long)
    const scale=Math.max(...rows.map(r=>r.rate))
    const meter=(value,max,d,kind,unit)=>`<span class="lcMeasure ${kind}"><span class="lcFill"><i style="width:${value/max*100}%"></i></span><b>${precision(value,d)}<small> ${unit}</small></b></span>`
    const families=groups.map(([label])=>`<span>${label}</span>`).join('')
    const header=`<div class="lcLine lcHead"><span>Runtime & cache</span><span>Active KV · MiB</span><span>Decode · steps/s</span><div class="lcDots">${families}</div><span>Score</span></div>`
    $('#lcGrid').innerHTML=header+rows.map(r=>{
      const [runtime,name]=profiles[r.mode]
      let i=0
      const dots=groups.map(([family,length])=>`<span data-family="${family}">${Array.from({length},()=>{
        const {passed}=r.cases[i], title=tip(tasks[size][i++])+' · '+word(passed)
        return `<i class="${passed?'ok':'err'}" title="${title}"><span class="srOnly">${title}</span>${flag(passed)}</i>`
      }).join('')}</span>`).join('')
      return `<button type="button" class="lcLine lcRow" data-mode="${r.mode}" aria-pressed="${mode===r.mode}">
        <span class="lcName"><small>${runtime}</small><b>${name}</b></span>
        ${meter(mib(r),mib(rows[0]),0,'lcBytes','MiB')}
        ${meter(r.rate,scale,1,'lcRate','steps/s')}
        <span class="lcDots">${dots}</span>
        <span class="lcScore">${r.score}<small>/9</small></span>
      </button>`
    }).join('')
    for(const el of all('.lcRow'))el.onclick=()=>{
      mode=el.dataset.mode
      for(const row of all('.lcRow'))row.setAttribute('aria-pressed',String(mode===row.dataset.mode))
      details()
      share()
    }
    for(const el of all('.lcSwitch button'))el.setAttribute('aria-pressed',String(size===+el.dataset.size))
  }
  function plot(){
    const metric=val('metric')
    const [title,read,digits]=metricOptions[metric]
    const ref=which(mode)
    const equal=ref!==mode&&sizes.every(n=>read(get(ref,n).long)===read(get(mode,n).long))
    const series=mode===ref||equal?[mode]:[ref,mode]
    const values=id=>sizes.map(n=>read(get(id,n).long))
    const ymax=metric==='score'?9:Math.max(1,Math.ceil(Math.max(...series.flatMap(values))))
    const x=i=>72+i*136, y=v=>184-v/ymax*154
    const lines=series.map(id=>{
      const points=values(id).map((v,i)=>[x(i),y(v)])
      return `<g class="${mode===id?'lcCurrent':'lcReference'}"><polyline points="${points.join(' ')}"/>${points.map(([a,b],i)=>`<circle cx="${a}" cy="${b}" r="${sizes[i]===size?7:4.5}"/>`).join('')}</g>`
    }).join('')
    const ticks=(metric==='score'?[0,3,6,9]:[0,ymax/2,ymax]).map(v=>`<line x1="59" x2="513" y1="${y(v)}" y2="${y(v)}"/><text x="49" y="${y(v)+5}" text-anchor="end">${precision(v)}</text>`).join('')
    const legend=series.map(id=>`<span class="${mode===id?'lcCurrent':'lcReference'}">${label(id)}${equal?' = '+label(ref):''}</span>`).join('')
    $('#lcTrend').innerHTML=`<div class="lcLegend">${legend}</div>
      <svg viewBox="0 0 550 202" role="img" aria-label="${title} for ${profiles[mode][0]} across four archive lengths">
        <rect x="${x(sizes.indexOf(size))-20}" y="10" width="40" height="185" rx="9" fill="#e1f5ee"/>
        ${ticks}${lines}
      </svg>
      <div class="lcAxis">${sizes.map(n=>`<button data-at="${n}" aria-pressed="${size===n}"><b>${K(n)}</b>${series.map(id=>`<span class="${mode===id?'lcCurrent':'lcReference'}"><span class="srOnly">${label(id)}</span>${precision(read(get(id,n).long),digits)}</span>`).join('')}</button>`).join('')}</div>`
    for(const el of all('.lcAxis button'))el.onclick=()=>choose(+el.dataset.at,true)
  }
  function showPoint(){
    const {long:r,short}=get(mode,size)
    const baseline=get(which(mode),size).long
    const decrease=100*(1-mib(r)/mib(baseline))
    const [runtime,policy]=profiles[mode]
    const note=mode==='tq4'?'MLX-VLM TurboQuant, 4 bits and seed 0, via a local attention adapter.':
      mode.startsWith('cpp')?'llama.cpp reserves 66,048 slots. The chart counts only the active slots.':
      mode==='mlx16'?'MLX builds this FP16 prefix once and reuses it to measure the three conversion paths.':
      'MLX stores an affine scale and bias per group of 64 values. This differs from ggml blocks.'
    const stat=(key,value)=>`<div><dt>${key}</dt><dd>${value}</dd></div>`
    $('#lcPoint').innerHTML=`<div class="eyebrow">${runtime} · ${count(size)} tokens</div><h2>${policy}</h2>
      <p class="lcReduction"><strong>${precision(mib(r))} MiB</strong> ${decrease?precision(decrease)+'% smaller than '+label(which(mode)):'Full cache reference'}</p>
      <dl>${stat('Cumulative prefill',precision(r.prefill_ms/1000,2)+' s')}${stat('Conversion',r.setup_ms?ms(r.setup_ms):'None')}${stat('Median decode',precision(r.rate,2)+' steps/s')}${stat('Warm first token',ms(r.ttft))}${stat('1K control',short.score+' / 9')}${stat(K(size)+' archive',r.score+' / 9')}</dl>
      <p>${note}</p><p><b>24-step trials</b> &nbsp; ${r.trace_ms.map(ms).join(' · ')}</p>`
  }
  function answers(){
    const pair=get(mode,size)
    const change=(a,b)=>b?(a?'kept':'gained'):(a?'lost':'missed')
    const names={kept:'Pass at both',gained:'Long only',lost:'1K only',missed:'Miss at both'}
    const allCases=tasks[size].map((spec,i)=>{
      const a=pair.short.cases[i],b=pair.long.cases[i]
      return {a,b,spec,status:change(a.passed,b.passed)}
    })
    const visible=allCases.filter(o=>val('outcome')==='all'||o.status===val('outcome'))
    const highlights=$('.lcHighlights')
    const labels={kept:'Pass at both',lost:'Pass only at 1K',gained:'Pass only at '+K(size),missed:'Miss at both'}
    highlights.innerHTML=Object.entries(labels).map(([key,title])=>{
      const n=allCases.filter(o=>o.status===key).length
      const chosen=val('outcome')===key
      return `<button data-status="${key}" aria-pressed="${chosen}" ${!n&&!chosen?'disabled':''}><b>${n}</b> ${title}</button>`
    }).join('')
    for(const btn of highlights.querySelectorAll('button'))btn.onclick=()=>{
      const key=btn.dataset.status
      $('#outcome').value=val('outcome')===key?'all':key
      answers()
      highlights.querySelector(`[data-status="${key}"]`).focus({preventScroll:true})
      share()
    }
    if(!visible.some(o=>o.spec.key===opened)) opened=''
    const response=(turn,len)=>`<div class="lcReply ${turn.correct?'ok':'err'}">
        <div><b>${len} answer</b> <span>${flag(turn.correct)} ${word(turn.correct)}</span></div>
        <pre>${turn.response?safe(turn.response):'<em>Empty response</em>'}</pre>
        <small>${turn.completion_tokens} tokens · ${ms(turn.wall_ms)} · ${turn.stop==='cap'?'24-token limit':'End token'}</small>
        ${turn.note?`<p>${safe(turn.note)}</p>`:''}</div>`
    $('#lcPairTitle').textContent=profiles[mode][0]+' '+label(mode)+' · 1K vs '+K(size)
    $('#lcAnswers').innerHTML=`<div class="lcCounts" aria-live="polite">${visible.length} of 9 tasks · Select a task for the full exchange</div>`+visible.map(({a,b,spec,status})=>{
      const mark=(p,n)=>`<span class="lcMark ${p?'ok':'err'}">${n} ${flag(p)}<span class="srOnly">${word(p)}</span></span>`
      const hint=spec.family==='Python'?'Equivalent expressions pass on seven inputs. Assignments and code fences fail the requested format.':
        spec.family==='Conversation'?'The second prompt follows this run’s own first answer. Both turns must pass.':
        spec.depth?'The target record starts at token offset '+count(spec.position)+' in the long archive.':'Only the expected number, with an optional final period, passes.'
      return `<details name="lcCase" class="lcCase" data-case="${spec.key}" ${opened===spec.key?'open':''}>
        <summary><span class="lcType">${spec.family}</span><b>${tip(spec)}</b>${mark(a.passed,'1K')}${mark(b.passed,K(size))}<span class="lcState">${names[status]}</span></summary>
        <div class="lcConversation"><p>${hint}</p>${spec.questions.map((question,j)=>`<div class="lcPrompt"><strong>${spec.questions.length>1?'Turn '+(j+1)+' · ':''}${safe(question)}</strong><p>${spec.family==='Python'?'Reference':'Expected'} <code>${safe(spec.answers[j])}</code></p></div>
        <div class="lcCompare">${response(a.turns[j],'1K')}${response(b.turns[j],K(size))}</div>`).join('')}</div>
      </details>`
    }).join('')+(visible.length?'':'<p class="empty">No tasks match this outcome. Choose another outcome or cache.</p>')
    for(const el of all('.lcCase'))el.ontoggle=()=>{
      if(!el.isConnected)return
      opened=$('.lcCase[open]')?.dataset.case||''
      share()
    }
  }
  function details(){
    plot()
    showPoint()
    answers()
  }
  function choose(n,axis=false){
    size=n
    grid()
    details()
    if(axis)$(`.lcAxis [data-at="${n}"]`).focus({preventScroll:true})
    share()
  }
  for(const el of all('.lcSwitch button'))el.onclick=()=>choose(+el.dataset.size)
  on(['metric'],()=>{plot();share()})
  on(['outcome'],()=>{answers();share()})
  grid()
  details()
  if(deepCase&&opened)requestAnimationFrame(()=>$('.lcCase[open]')?.scrollIntoView({block:'center'}))
}
