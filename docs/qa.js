'use strict'

function qaResults(q){
  const rows=window.ATLAS.qa
  const modes=['full','tq42','first-92'], labels=['BF16','Uniform','Split']
  const tasks=['Qasper','MultiFieldQA','2Wiki']
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.18.0/checks/reuse/'
  let model=q.get('model')==='vl8'?'vl8':'vl4'
  let mode=q.get('mode')==='tq42'?'tq42':'first-92'
  let chosen=rows.find(r=>String(r.index)===q.get('case'))?.index??12
  const label=k=>labels[modes.indexOf(k)]
  const subset=k=>rows.filter(r=>r.model===model&&r.mode===k)
  const points=x=>(100*x).toFixed(1)
  const delta=x=>x===0?'=':(x>0?'+':'−')+(Math.abs(x)<.01?'&lt;1':Math.round(Math.abs(x)*100))
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Compare answers to the same 18 document questions under three cache layouts.','qa','CSV · 108 answers')}
    ${reuseTabs('qa')}
    <section class="panel reuseBoard liveBoard qaBoard">
      <div class="taskHero"><div><div class="eyebrow">Apple M5 Pro · 64 GiB · MLX-VLM</div>
        <h2>Which answers change with a smaller cache?</h2>
        <p>LongBench v1 sample · Qwen3-VL Instruct · 4-bit weights · Text only</p></div>
        <div class="taskSwitch" role="group" aria-label="Checkpoint"><button data-qa-model="vl4">4B</button><button data-qa-model="vl8">8B</button></div>
      </div>
      <div class="depthColumns">
        <div class="depthLayouts">
          <h3>All 18 questions</h3>
          <div class="liveRow liveHead"><span>Cache</span><span>Mean F1</span><span>Exact</span><span>KV size</span></div>
          <div id="qaList"></div>
          <p class="reuseHint">F1 measures word overlap on a 0–100 scale. Exact counts normalized matches. KV size is stored prefix bytes relative to BF16.</p>
          <h3>F1 change from BF16</h3>
          <div class="taskSwitch" role="group" aria-label="Compare with BF16"><button data-qa-mode="tq42">Uniform</button><button data-qa-mode="first-92">Split</button></div>
          <div id="qaGrid"></div>
          <p class="reuseHint" id="qaSummary" aria-live="polite"></p><p id="qaSensitivity"></p>
        </div>
        <div class="depthDetail" id="qaDetail" aria-live="polite"></div>
      </div>
    </section>
    <section class="panel depthGuide">
      <h2>Reading the comparison</h2>
      <p>Each model read each full document once in BF16. Uniform uses four bits per key and two per value. Split keeps four key bits in the first 18 layers and three in the remaining layers, with two bits per value throughout. Both use TurboQuant with seed zero.</p>
      <p>We used the first six questions from each dataset and allowed up to 32 generated tokens. The best word overlap across references gets credit. A paraphrase can score poorly and a wrong answer can share many words. Inspect the answers before drawing conclusions from this small sample.</p>
      <p>To reproduce the layouts, use ${out('https://github.com/Blaizzy/mlx-vlm/blob/v0.8.1/mlx_vlm/turboquant.py#L6322-L6358','MLX-VLM 0.8.1')} with the layer loop in ${out(repo+'measure_depth.py','the runner')}. The Swift cache exposes separate widths, while vLLM’s named presets use different settings. ${out(repo+'QA.md#engine-compatibility','Compare implementation paths →')}</p>
      <div class="links">${out(repo+'QA.md','Results and protocol')}${out(repo+'runs/vl4-qa.jsonl','4B raw data')}${out(repo+'runs/vl8-qa.jsonl','8B raw data')}${out('https://arxiv.org/abs/2308.14508','LongBench paper')}${link('extended','Longer answers →')}${link('depth','Layer schedules →')}</div>
    </section></div>`
  const signed=x=>(x>0?'+':'')+(x&&Math.abs(x)<.0005?(100*x).toFixed(3):points(x))
  const avg=xs=>xs.reduce((a,b)=>a+b,0)/xs.length
  function differences(){
    const base=subset('full')
    return subset(mode).map((r,i)=>r.score-base[i].score)
  }
  function inspect(i){
    chosen=i
    all('[data-qa-case]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.qaCase===i))
    const answers=modes.map(k=>subset(k)[i]), r=answers[0]
    $('#qaDetail').innerHTML=`<div class="eyebrow">${tasks[Math.floor(i/6)]} · ${r.sample+1} / 6 · ${count(r.prefix)} prefix tokens</div>
      <h3>${safe(r.query)}</h3>
      <p><b>Reference</b> · ${[...new Set(r.target)].map(s=>safe(s)).join(' / ')}</p>
      ${answers.map(a=>`<article><b>${label(a.mode)} · ${points(a.score)} F1${a.exact?' · Exact':''}</b>
        <p>${safe(a.response)||'No output'}</p><small>${a.tokens.length} tokens${a.stop==='cap'?' · Limit reached':''} · ${(a.cache_bytes/1048576).toFixed(1)} MiB</small></article>`).join('')}`
    const changes=differences()
    const rest=avg(changes.filter((_,j)=>j!==i))
    $('#qaDetail').insertAdjacentHTML('beforeend',`<aside><b>Without this question</b><p>${label(mode)} vs BF16 goes from ${signed(avg(changes))} to ${signed(rest)} F1 points across the other 17 questions.${rest*avg(changes)<0?' The higher-scoring layout changes.':''}</p></aside>`)
    sync('qa',{model,mode,case:String(i)})
  }
  function display(){
    all('[data-qa-model]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.qaModel===model))
    all('[data-qa-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.qaMode===mode))
    const base=subset('full')
    $('#qaList').innerHTML=modes.map(k=>{
      const a=subset(k), mean=points(a.reduce((s,r)=>s+r.score,0)/a.length)
      return `<div class="liveRow"><b>${label(k)}</b><span>${mean}<i class="mvBar" style="--pct:${mean}%"></i></span><span>${a.filter(r=>r.exact).length}/18</span><span>${points(a[0].cache_bytes/base[0].cache_bytes)}%</span></div>`
    }).join('')
    const changes=differences()
    $('#qaGrid').innerHTML=tasks.map((task,j)=>`<div><b>${task}</b>${changes.slice(j*6,j*6+6).map((x,n)=>`<button class="${x>0?'gain':x<0?'loss':'tie'}" data-qa-case="${6*j+n}" aria-label="${task} ${n+1}, ${points(x)} point change">${delta(x)}</button>`).join('')}</div>`).join('')
    all('[data-qa-case]').forEach(b=>b.onclick=()=>{
      inspect(+b.dataset.qaCase)
      if(matchMedia('(max-width:800px)').matches) $('#qaDetail').scrollIntoView({block:'start'})
    })
    const changed=subset(mode).filter((r,i)=>r.response!==base[i].response).length
    $('#qaSummary').textContent=`${label(mode)} · ${changed}/18 texts changed. F1 · ${changes.filter(x=>x>0).length} higher · ${changes.filter(x=>x===0).length} tied · ${changes.filter(x=>x<0).length} lower. Select a cell to read all three answers. Rows follow source order. Values are rounded to whole points.`
    const drop=changes.map((_,i)=>avg(changes.filter((_,j)=>i!==j)))
    $('#qaSensitivity').textContent=`Mean change ${signed(avg(changes))} points. Leaving out one question at a time gives ${signed(Math.min(...drop))} to ${signed(Math.max(...drop))} points.`
    inspect(chosen)
  }
  all('[data-qa-model]').forEach(b=>b.onclick=()=>{model=b.dataset.qaModel;display()})
  all('[data-qa-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.qaMode;display()})
  display()
}
