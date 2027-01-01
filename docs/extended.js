'use strict'

function extendedResults(q){
  const rows=window.ATLAS.extended
  const modes=['full','tq42','first-92'], labels=['BF16','Uniform','Split']
  const tasks={qasper:'Qasper',multifieldqa_en:'MultiFieldQA', '2wikimqa':'2Wiki'}
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.18.0/checks/reuse/'
  let model=q.get('model')==='vl8'?'vl8':'vl4'
  let mode=modes.includes(q.get('mode'))?q.get('mode'):'first-92'
  let chosen=rows.find(r=>String(r.index)===q.get('case'))?.index??4
  let arm=q.get('limit')==='source'?'source':'long'
  const group=k=>rows.filter(r=>r.model===model&&r.mode===k)
  const label=k=>labels[modes.indexOf(k)]
  const sum=(a,key)=>a.reduce((s,r)=>s+r[key],0)
  const points=x=>(x*100).toFixed(1)
  const change=r=>r[arm+'_score']-r.short_score
  const name=r=>tasks[r.dataset]+' '+(r.sample+1)
  const delta=x=>x===0?'=':(x>0?'+':'−')+points(Math.abs(x))
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Compare two measured generation limits and a replay of the LongBench settings.','extended','CSV · 36 pairs')}
    ${reuseTabs('extended')}
    <section class="panel reuseBoard liveBoard outputBoard">
      <div class="taskHero"><div><div class="eyebrow">Apple M5 Pro · MLX-VLM · 64 GiB</div>
        <h2>Does more room improve the answer?</h2>
        <p>Qwen3-VL Instruct · Six questions where at least one answer hit 32 tokens</p></div>
        <div class="taskSwitch" role="group" aria-label="Checkpoint"><button data-output-model="vl4">4B</button><button data-output-model="vl8">8B</button></div>
      </div>
      <div class="depthColumns">
        <div class="depthLayouts">
          <h3>Compare with the 32-token run</h3>
          <div class="taskSwitch" role="group" aria-label="Output limit"><button data-arm="long">128 tokens</button><button data-arm="source">Dataset limits · replay</button></div>
          <div class="liveRow liveHead"><span>Cache</span><span>Mean F1</span><span>Tokens</span><span>At limit</span></div>
          <div id="outList"></div>
          <p class="reuseHint" id="outHint"></p>
          <h3 id="outTitle"></h3>
          <div id="outCases"></div>
          <p class="reuseHint" id="outSummary" aria-live="polite"></p>
        </div>
        <div class="depthDetail" id="outDetail" aria-live="polite"></div>
      </div>
    </section>
    <section class="panel depthGuide">
      <h2>What changes across all 18 questions?</h2>
      <p>We kept the other 12 questions unchanged because every answer finished before 32 tokens. These reconstructed means combine those earlier scores with the six reruns. The middle column uses each dataset’s own output limit.</p>
      <div id="outAll" aria-live="polite"></div>
      <h2>Why just these six questions?</h2>
      <p>Of 108 original answers, 18 reached 32 tokens. We repeated every cache and checkpoint on all six affected questions, including controls that had already finished. The same 36 inputs ran again with a 128-token ceiling. The first 32 tokens or the entire shorter answer had to match before comparison.</p>
      <p>Uniform stores K4/V2 throughout. Split uses K4/V2 for the first half of the layers and K3/V2 for the rest. F1 measures normalized word overlap on a 0–100 scale. Extra words can lower the score even if they are accurate. Interpret the selected sample separately from the full 18-question pilot.</p>
      <div class="links">${out(repo+'EXTENDED.md','Findings and protocol')}${out(repo+'runs/vl4-extended.jsonl','4B data')}${out(repo+'runs/vl8-extended.jsonl','8B data')}${out('https://github.com/THUDM/LongBench/blob/2e00731f8d0bff23dc4325161044d0ed8af94c1e/LongBench/config/dataset2maxlen.json','LongBench settings')}${link('qa','All 18 questions →')}</div>
    </section></div>`
  const limit=r=>arm==='source'?r.source_limit:128
  function inspect(r){
    chosen=r.index
    all('[data-out-case]').forEach(b=>b.setAttribute('aria-pressed',+b.dataset.outCase===chosen))
    const response=r[arm+'_response'], first=r.short_response
    const continuation=response.startsWith(first)?safe(first)+'<mark>'+safe(response.slice(first.length))+'</mark>':safe(response)
    const added=r[arm+'_tokens']-r.short_tokens
    $('#outDetail').innerHTML=`<div class="eyebrow">${label(mode)} · ${name(r)} · ${count(r.prefix)} prefix tokens</div>
      <h3>${safe(r.query)}</h3><p><b>Reference</b> · ${[...new Set(r.target)].map(x=>safe(x)).join(' / ')}</p>
      <article><b>32 limit · ${points(r.short_score)} F1</b><p>${safe(first)}</p><small>${r.short_tokens} tokens · ${r.short_stop==='cap'?'At limit':'Finished'}</small></article>
      <article><b>${limit(r)} limit${arm==='source'?' · Replay':''} · ${points(r[arm+'_score'])} F1</b><p>${continuation}</p><small>${r[arm+'_tokens']} tokens · ${r[arm+'_tokens']===limit(r)?'At limit':'Finished'}</small></article>
      <aside>${added?`${added} extra tokens · F1 ${delta(change(r))}`:'Same answer tokens'} · ${link('qa?model='+model+'&case='+chosen,'Original comparison →')}</aside>`
    sync('extended',{model,mode,case:String(chosen),limit:arm})
  }
  function display(){
    all('[data-output-model]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.outputModel===model))
    all('[data-arm]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.arm===arm))
    $('#outList').innerHTML=modes.map(k=>{
      const a=group(k), mean=s=>points(sum(a,s+'_score')/a.length)
      return `<button class="liveRow" data-out-mode="${k}" aria-pressed="${mode===k}"><b>${label(k)}</b><span>${mean('short')} → ${mean(arm)}</span><span>${sum(a,'short_tokens')} → ${sum(a,arm+'_tokens')}</span><span>${a.filter(r=>r.short_stop==='cap').length} → ${a.filter(r=>r[arm+'_tokens']===limit(r)).length}</span></button>`
    }).join('')
    $('#outHint').textContent=arm==='long'?'Measured runs. Tokens are totals across six questions. At limit counts answers that used every available token.':'Replay of token prefixes using 128 for Qasper, 64 for MultiFieldQA and 32 for 2Wiki. No extra timing run.'
    $('#outAll').innerHTML=modes.map(k=>{
      const old=window.ATLAS.qa.filter(r=>r.model===model&&r.mode===k), repeats=group(k)
      const total=sum(old,'score'), kept=total-sum(repeats,'short_score')
      const scores=[total,kept+sum(repeats,'source_score'),kept+sum(repeats,'long_score')]
      return `<article><b>${model.slice(-1)}B · ${label(k)}</b><div>${scores.map((v,i)=>`<span>${['32','Dataset','128'][i]}<strong>${(v*100/old.length).toFixed(2)}</strong></span>`).join('')}</div></article>`
    }).join('')
    const a=group(mode)
    $('#outTitle').textContent=label(mode)+' · F1 change by question'
    $('#outCases').innerHTML=a.map(r=>{
      const x=change(r)
      return `<button data-out-case="${r.index}" aria-pressed="false"><b>${name(r)}</b><span><i class="${x<0?'loss':'gain'}" style="width:${Math.abs(x)*50}%;${x<0?'right':'left'}:50%"></i></span><strong>${delta(x)}</strong></button>`
    }).join('')
    $('#outSummary').textContent=`${a.filter(r=>change(r)>0).length} higher · ${a.filter(r=>!change(r)).length} tied · ${a.filter(r=>change(r)<0).length} lower. Bars span −100 to +100 points. Select a row to see the extra text highlighted.`
    all('[data-out-case]').forEach((b,i)=>b.onclick=()=>{
      inspect(a[i])
      if(matchMedia('(max-width:800px)').matches) $('#outDetail').scrollIntoView({block:'start'})
    })
    all('[data-out-mode]').forEach(b=>b.onclick=()=>{
      mode=b.dataset.outMode
      display()
      $('#outList [aria-pressed=true]').focus({preventScroll:true})
    })
    inspect(a.find(r=>r.index===chosen))
  }
  all('[data-output-model]').forEach(b=>b.onclick=()=>{model=b.dataset.outputModel;display()})
  all('[data-arm]').forEach(b=>b.onclick=()=>{arm=b.dataset.arm;display()})
  display()
}
