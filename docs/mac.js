'use strict'

// Scores are paired within a checkpoint, prefix length and prompt digest.
// Timing quantiles interpolate between adjacent ordered observations.
function quantile(values, p=.5) {
  const sorted=[...values].sort((a,b)=>a-b)
  const i=(sorted.length-1)*p, a=Math.floor(i)
  return sorted[a]+(sorted[Math.ceil(i)]-sorted[a])*(i-a)
}

function macResults(q) {
  const rows=window.ATLAS.mac
  const names={vl4:'Qwen3-VL 4B',vl8:'Qwen3-VL 8B',phi:'Phi-4 Reasoning'}
  const kinds={
    full:['Full KV','16-bit baseline','Reuse the original key and value tensors at every layer.'],
    a8:['Affine 8-bit','Group size 64','Use a scale and bias for each group of 64 values. The cache size includes this metadata.'],
    a4:['Affine 4-bit','Group size 64','Pack 64 values per group with a scale and bias. Compare this simpler codec with TurboQuant at the same nominal precision.'],
    tq4:['TurboQuant','4-bit · seed 0','The MLX-VLM cache uses 4-bit TurboQuant at every layer. Stored KV excludes the shared rotation tables and temporary tensors.'],
    ring:['Rotating KV','512 slots','Keep four initial tokens and the newest 508. Earlier entries may be evicted, but surviving states can still carry information about them.']
  }
  const options=Object.entries(names).filter(([k])=>rows.some(r=>r.model===k))
  let active=Object.hasOwn(kinds,q.get('mode'))?q.get('mode'):'tq4'
  const depths=[10,50,95]
  const score=r=>r.answer===r.prediction
  const rate=r=>1000*r.steps/r.decode_ms
  const ms=x=>count(+x.toFixed(2))+' ms'
  const fmt=x=>count(+x.toFixed(3))
  const delta=(a,b)=>a===b?'0%':(a<b?'−':'+')+Math.abs(100*(a/b-1)).toFixed(1)+'%'
  const baseURL='https://github.com/dmoliveira/kv-cache-atlas/'
  main.innerHTML=`<div class="wrap page resultsPage">
    ${resultHeader('mac','Compare five ways to store the same prompt on a 64 GiB Apple M5 Pro.','mac','Download CSV · '+rows.length+' rows')}
    <section class="macDashboard panel" aria-label="Measured cache comparison">
      <div class="macSetup">${select('model','4-bit checkpoint',options)}${select('prefix','Prefix', [['4096','4,096 tokens'],['1024','1,024 tokens']])}${select('sort','Order by',[['default','Cache type'],['storage','Smallest KV'],['speed','Fastest decode'],['score','Most correct']])}</div>
      <div id="macSummary" aria-live="polite"></div>
      <div id="macChart"></div>
      <div class="macKey"><span>Select a row to inspect the probes.</span><div><i class="hit">✓</i> Correct <i class="miss">×</i> Miss <span> · 4 lookups per position</span></div></div>
    </section>
    <div id="macDetail"></div>
  </div>`
  const ids=['model','prefix','sort']
  restore(q,ids)
  function draw(){
    const {model,prefix,sort}=filterValues(ids)
    const cohort=rows.filter(r=>r.model===model&&r.prefix===+prefix)
    const stats=Object.keys(kinds).map(id=>{
      const data=cohort.filter(r=>r.mode===id)
      return {id,data,storage:data[0].cache_bytes/2**20,score:data.filter(score).length,speed:quantile(data.map(rate))}
    })
    const full=stats[0], focus=stats.find(k=>k.id===active)
    const fastest=Math.max(...stats.map(k=>k.speed))
    const [name,subtitle,explanation]=kinds[active], tests=focus.data
    const summary=(label,n,detail)=>`<div><span>${label}</span><strong>${n}</strong><small>${detail}</small></div>`
    $('#macSummary').innerHTML=`<div class="macHighlight">
      <div class="macPick"><span>${names[model]} · ${count(prefix)} tokens</span><h2>${name}</h2><small>${active==='full'?'Reference cache':subtitle+' vs full KV'}</small></div>
      ${summary('Stored KV',delta(focus.storage,full.storage),fmt(focus.storage)+' MiB')}
      ${summary('Decode rate',delta(focus.speed,full.speed),focus.speed.toFixed(2)+' steps/s')}
      ${summary('Correct',focus.score+' / 12',full.score+' with full KV')}
    </div>`
    if(sort!=='default')stats.sort((a,b)=>sort==='storage'?a.storage-b.storage:b[sort]-a[sort])
    const meter=(value,max,label,unit,cls)=>`<span class="macMetric ${cls}"><span class="macTrack"><i style="width:${100*value/max}%"></i></span><b>${label}<small> ${unit}</small></b></span>`
    const row=s=>`<button class="macGrid macMethod" type="button" data-mode="${s.id}" aria-pressed="${s.id===active}">
      <span class="macPolicy"><strong>${kinds[s.id][0]}</strong><small>${kinds[s.id][1]}</small></span>
      ${meter(s.storage,full.storage,fmt(s.storage),'MiB','storage')}
      ${meter(s.speed,fastest,s.speed.toFixed(2),'steps/s','speed')}
      <span class="macMarks">${depths.map((d,i)=>{
        const part=s.data.filter(r=>r.depth===d)
        return `<span class="macGroup" aria-label="${d}% depth, ${part.filter(score).length} of 4 correct"><small>${['Early','Middle','Late'][i]}</small>${part.map(r=>`<i aria-hidden="true" class="${score(r)?'hit':'miss'}" title="Probe ${r.probe+1} · expected ${r.answer}, selected ${r.prediction}">${score(r)?'✓':'×'}</i>`).join('')}</span>`
      }).join('')}</span>
      <b class="macScore">${s.score}<span>/12</span></b>
    </button>`
    $('#macChart').innerHTML=`<div class="macGrid macHead"><span>Cache policy</span><span>Stored KV · MiB</span><span>Median steps/s</span><div><span>Early</span><span>Middle</span><span>Late</span></div><span>Score</span></div>${stats.map(row).join('')}`
    all('.macMethod').forEach(b=>b.onclick=()=>{
      active=b.dataset.mode
      draw()
      $('.macMethod[aria-pressed=true]').focus({preventScroll:true})
    })
    const median=field=>quantile(tests.map(r=>r[field]))
    const timing=(label,key)=>[label,...[.5,.95,.99].map(p=>ms(quantile(tests.map(r=>r[key]),p)))]
    const mark=(r)=>`<span class="probeChoice ${score(r)?'hit':'miss'}">${r.prediction} ${score(r)?'✓':'×'}</span>`
    $('#macDetail').innerHTML=`<div class="macNotes">
      <section class="panel"><div class="eyebrow">Selected policy</div><h2>${name} · ${names[model]}</h2>
        <p>${explanation}</p>
        <p>${model==='phi'?'Phi uses MLX-LM with a local adapter for TurboQuant that calls MLX-VLM.':'We used the MLX-VLM language decoder without images.'} The full cache uses ${tests[0].dtype} across ${tests[0].layers} layers.</p>
        <div class="links">${out(models[model].files,'Pinned weights')}${link('model/'+model,'Memory estimates')}${link('test/tq','TurboQuant test plan')}</div>
      </section>
      <section class="panel"><div class="eyebrow">Timing · 12 probes</div><h2>Where time went</h2>
        ${table(['Stage','p50','p95','p99'],[timing('Shared prefill','prefill_ms'),timing('Cache setup','convert_ms'),timing('20 steps','decode_ms')])}
        <p>Median MLX peak during decode was <b>${unit(median('peak_bytes')/2**30)}</b> with weights and the shared full prefix still resident. This overstates the memory needed to store just one cache.</p>
      </section>
    </div>
    <section class="panel probePanel">
      <div class="row split"><div><div class="eyebrow">Probe log</div><h2>Which answers changed?</h2></div><div class="links">${out(baseURL+'blob/v1.4.0/checks/runs/'+model+'.jsonl','Raw JSONL')}${out(baseURL+'tree/v1.3.0/checks','Reproduce this test')}</div></div>
      <p>We put a labeled item among distractors at 10%, 50% or 95% of the prefix. After 20 fixed question tokens, we chose the highest logit among A, B, C and D. Each position has one correct answer of each letter.</p>
      <div class="probeGrid">${depths.map((d,i)=>{
        const probes=tests.filter(r=>r.depth===d)
        return `<div><h3>${['Early','Middle','Late'][i]} · ${d}%<span>${probes.filter(score).length}/4</span></h3>
          ${table(['#','Key','Full','Pick','Steps/s'],probes.map(r=>[r.probe+1,r.answer,mark(full.data.find(t=>t.probe===r.probe)),mark(r),rate(r).toFixed(2)]))}</div>`
      }).join('')}</div>
      <p>Key is the expected answer. Pick is the result with ${name}. Each row shares its prompt and prefill with the full-cache control.</p>
    </section>
    ${policyOverview(rows,options,active,model,prefix,name,score,rate,delta)}
    <section class="macLimits"><h2>How to read these results</h2>
      <p>This small retrieval check measures a single text sequence, with 4-bit weights throughout. It cannot establish general model quality, free generation speed or performance on longer contexts. Runs on one machine can vary with load.</p>
      <p>Stored KV counts cache buffers after conversion and before the question. The rate is the median of 12 individually timed, 20-step decodes. Prefill and setup are separate. Bars start at zero and scale to the largest value in each column. Percentiles interpolate between ordered times, so p95 and p99 depend heavily on the slowest trial.</p>
      <div class="links">${link('measurements','Synthetic layer checks')}${link('results?study=turboquant','Published results')}${link('checkpoints?role=Atlas+benchmark','Tested models')}</div>
    </section>`
    sync('mac',{model,prefix,mode:active,sort:sort==='default'?'':sort})
  }
  on(ids,draw)
  draw()
}

// Pivot the same policy across all six settings. The baseline for each change
// remains the corresponding model and length. Counts include repeated prompts.
function policyOverview(rows, options, active, model, prefix, name, score, rate, delta) {
  const allRows=rows.filter(r=>r.mode===active)
  const nRight=data=>data.filter(score).length
  const full=rows.filter(r=>r.mode==='full')
  const seconds=data=>(data.reduce((s,r)=>s+r.decode_ms,0)/1000).toFixed(2)
  const comparisons=options.map(([id,label])=>`<div><h3>${label}</h3>${[1024,4096].map(size=>{
    const keep=r=>r.model===id&&r.prefix===size
    const sample=allRows.filter(keep), base=full.filter(keep)
    const change=delta(quantile(sample.map(rate)),quantile(base.map(rate)))
    return `<a href="#mac?model=${id}&amp;prefix=${size}&amp;mode=${active}" ${id===model&&size===+prefix?'aria-current="true"':''}>
      <span>${count(size)} tokens</span><b>${nRight(sample)}/12</b><span>${change} <span aria-hidden="true">↗</span></span></a>`
  }).join('')}</div>`).join('')
  return `<section class="panel policyOverview">
    <div class="eyebrow">All six settings</div><h2>${name} · ${nRight(allRows)} of ${allRows.length} correct</h2>
    <p>Open a setting to see its probes. Each link shows the number correct and the change in median decode rate against full KV on the same model and prefix.</p>
    <div class="policyModels">${comparisons}</div>
    <p>Across these repeated tasks, ${name} took ${seconds(allRows)} s to replay the questions. Full KV took ${seconds(full)} s and got ${nRight(full)} correct. Both totals exclude setup and prefill. Small score differences can come from a single prompt.</p>
  </section>`
}
