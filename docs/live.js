'use strict'

function liveResults(q){
  const rows=window.ATLAS.live
  const models=['vl4','vl8'], modes=['full','tq42','first-92']
  const layouts=models.flatMap(m=>modes.map(k=>[m,k]))
  const labels=['BF16','Uniform','Split']
  const names=['First','Middle','Last']
  const orders=['all','natural','field']
  let order=orders.includes(q.get('order'))?q.get('order'):'all'
  let model=models.includes(q.get('model'))?q.get('model'):'vl8'
  let mode=modes.includes(q.get('mode'))?q.get('mode'):'first-92'
  let chosen=q.get('case')
  const key=r=>String((r.index-3)*9+r.asked*3+r.third)
  const subset=(m,k)=>rows.filter(r=>r.model===m&&r.mode===k&&(order==='all'||order===r.first_arm)).sort((a,b)=>+key(a)-key(b))
  const sum=(a,f)=>a.reduce((s,r)=>s+r[f],0)
  const median=a=>{
    const sorted=a.map(r=>r.saved_ms).sort((a,b)=>a-b), n=sorted.length
    return (sorted[Math.floor(n/2)]+sorted[Math.floor((n-1)/2)])/2
  }
  const ms=n=>count(Math.round(n))+' ms'
  const delta=n=>(n<0?'+':'−')+ms(Math.abs(n))
  const label=(m,k)=>m.slice(-1)+'B · '+labels[modes.indexOf(k)]
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.18.0/checks/reuse/'
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Compare normal generation with a live stop at the first complete seven-digit field.','live','CSV · 162 pairs')}
    ${reuseTabs('live')}
    <section class="panel reuseBoard liveBoard">
      <div class="taskHero"><div><div class="eyebrow">Apple M5 Pro · 64 GiB · MLX-VLM</div>
        <h2>What happens if we stop after the number?</h2>
        <p>324 fresh answers · Qwen3-VL with 4-bit weights · Shared prefixes</p></div>
        <div class="taskSwitch" role="group" aria-label="Run order">${['All pairs','Normal first','Stop first'].map((s,i)=>`<button type="button" data-run-order="${orders[i]}">${s}</button>`).join('')}</div>
      </div>
      <div class="depthColumns">
        <div class="depthLayouts">
          <h3>Normal → live stop</h3>
          <div class="liveRow liveHead"><span>Model · cache</span><span>Output tokens</span><span>Correct</span><span>Time Δ</span></div>
          <div id="liveList"></div>
          <p class="reuseHint">Time Δ is the median change per question. A minus sign means less time. Bars show the share of output tokens retained.</p>
          <h3>Change in answer time</h3>
          <div id="liveChart"></div>
          <p class="reuseHint" id="liveSummary" aria-live="polite"></p>
        </div>
        <div class="depthDetail"><h3>Inspect a pair</h3>
          <div id="liveDetail" aria-live="polite"></div>
        </div>
      </div>
    </section>
    <section class="panel depthGuide">
      <h2>What the stop checks</h2>
      <p>After each generated token the live decoder checks for a complete seven-digit number inside the leading bold markers. It never sees the expected value. A valid field can be wrong. ${link('live?model=vl4&mode=tq42&case=6','Inspect a wrong number →')}</p>
      <p>Timing starts with the question on a cached document. It includes the live check and excludes loading, shared prefill and cache setup. Normal generation ends at a stop token or 32 output tokens. The decoder makes one extra prediction for a natural end token. That prediction contributes time but adds no output token.</p>
      <p>Use the order filters to check sensitivity to running first. They show different subsets of questions. Timings are single observations on a shared Mac. Each cache uses nine questions at three positions across three documents. Uniform uses four-bit keys throughout. Split uses four bits in the first half and three in the second. Both use two-bit values and TurboQuant seed 0.</p>
      <details class="livePorts"><summary>Where else could I test this?</summary>
        <p>Only the Atlas loop over MLX-VLM ran here. These source links show what to check for a port.</p>
        <p>${out('https://github.com/ml-explore/mlx-lm/blob/bd0c171d51c5791b9640688ae23b915cf3fdf4b5/mlx_lm/generate.py#L475-L496','MLX-LM')} queues the next prediction before yielding the current one. Count model calls as well as returned tokens.</p>
        <p>${out('https://github.com/huggingface/transformers/blob/bca8e2bce57fcb10b418a54c37b8585d35449c16/src/transformers/generation/stopping_criteria.py#L48','Transformers')} exposes a stopping criterion. Check each generated answer separately and exclude the prompt.</p>
        <p>${out('https://github.com/vllm-project/vllm/blob/deac4a4f50e71fe4e80bd55021f483d49e33aa2a/vllm/sampling_params.py#L388-L402','vLLM')} and ${out('https://github.com/ggml-org/llama.cpp/blob/af9545a50850bd6ccde01ff25f4b419139dacd29/tools/server/README.md#L601','llama.cpp')} support stop strings. The opening and closing bold markers are identical, so a plain stop string could stop before the number.</p>
      </details>
      <div class="links">${out(repo+'LIVE.md','Results and protocol')}${out(repo+'runs/vl4-live.jsonl','4B raw data')}${out(repo+'runs/vl8-live.jsonl','8B raw data')}${link('move','Earlier replay →')}</div>
    </section></div>`
  function inspect(r){
    chosen=key(r)
    all('[data-live-case]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.liveCase===chosen)))
    const response=(arm,title)=>`<article>
      <strong>${title} · ${r[arm+'_numeric_score']?'Correct':'Wrong'}</strong>
      <code>${safe(r[arm+'_response'])||'∅'}</code>
      <small>${r[arm+'_tokens']} tokens · ${ms(r[arm+'_wall_ms'])} · ${({cap:'Limit',field:'Field closed',eog:'Natural stop'})[r[arm+'_stop']]}</small>
    </article>`
    $('#liveDetail').innerHTML=`<p><b>${label(model,mode)}</b> · Doc ${r.index+1} · ${names[r.third]} third</p>
      <p>${safe(r.key)} · Expected <b>${r.target}</b></p>
      ${response('natural','Normal')}${response('field','Live stop')}
      <p>${r.first_arm==='field'?'Live stop':'Normal'} ran first. Replay predicted ${r.replay_tokens} tokens. ${r.replay_match?'The live tokens matched exactly.':'The live tokens differed.'}</p>
      ${link(`move?model=${model}&mode=${mode}&fact=${Math.floor(+chosen/3)}`,'See all three positions →')}`
    sync('live',{model,mode,case:chosen,order:order==='all'?'':order})
  }
  function display(){
    all('[data-run-order]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.runOrder===order)))
    $('#liveList').innerHTML=layouts.map(([m,k],i)=>{
      const a=subset(m,k), orig=sum(a,'natural_tokens'), live=sum(a,'field_tokens')
      return `<button class="liveRow" data-live-layout="${i}" aria-pressed="${m===model&&k===mode}"><b>${label(m,k)}</b>
        <span>${orig} → ${live}<i class="mvBar" style="--pct:${100*live/orig}%"></i></span>
        <span>${sum(a,'natural_numeric_score')} → ${sum(a,'field_numeric_score')}</span><span>${delta(median(a))}</span></button>`
    }).join('')
    all('[data-live-layout]').forEach(b=>b.onclick=()=>{
      const index=+b.dataset.liveLayout
      model=layouts[index][0]
      mode=layouts[index][1]
      display()
      $('#liveList [aria-pressed=true]').focus({preventScroll:true})
    })
    const a=subset(model,mode), max=Math.max(1,...a.map(r=>Math.abs(r.saved_ms)))
    const title=r=>`Doc ${r.index+1} · ${r.key} · ${names[r.third]} · ${delta(r.saved_ms)}`
    $('#liveChart').innerHTML=`<div><span>Faster</span><span>Slower</span></div>`+a.map(r=>`<button type="button" data-live-case="${key(r)}" class="${r.saved_ms>=0?'faster':'slower'}" title="${safe(title(r))}" aria-label="${safe(title(r))}"><i style="height:${Math.max(2,48*Math.abs(r.saved_ms)/max)}%"></i></button>`).join('')
    all('[data-live-case]').forEach((b,i)=>b.onclick=()=>inspect(a[i]))
    $('#liveSummary').textContent=`${label(model,mode)} · ${a.filter(r=>r.saved_ms>0).length}/${a.length} faster · ${sum(a,'replay_match')}/${a.length} matched replay. Select a bar to inspect the answers. Scale ±${ms(max)}.`
    inspect(a.find(r=>key(r)===chosen)||a.reduce((x,y)=>x.saved_ms>y.saved_ms?x:y))
  }
  all('[data-run-order]').forEach(b=>b.onclick=()=>{order=b.dataset.runOrder;display()})
  display()
}
