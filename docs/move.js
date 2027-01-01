'use strict'

function moveResults(q){
  const rows=window.ATLAS.move
  const modes=['full','tq42','first-92'], labels=['BF16 · 512 B','Uniform · 100 B','Split · 92 B']
  const thirds=['First','Middle','Last'], facts=Array.from({length:9},(_,k)=>k)
  const id=r=>(r.index-3)*3+r.asked
  const cells=new Map(rows.map(r=>[[r.mode,id(r),r.third].join('/'),r]))
  const row=(m,k,t)=>cells.get([m,k,t].join('/'))
  let fact=validIndex(facts,q.get('fact'),0)
  let mode=modes.includes(q.get('mode'))?q.get('mode'):'first-92'
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.14.0/checks/reuse/'
  const mark=r=>r.finished_hit?['done','✓','Correct and finished']:r.numeric_score?['cut','…','Correct at limit']:['wrong','×','Miss']
  const symbol=r=>`<span class="mvMark ${mark(r)[0]}" title="${mark(r)[2]}" aria-label="${mark(r)[2]}">${mark(r)[1]}</span>`
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Move the same nine facts across three documents and compare the answers at each position.','move','CSV · 81 answers')}
    ${reuseTabs('move')}
    <section class="panel reuseBoard mvBoard">
      <div class="taskHero"><div><div class="eyebrow">Qwen3-VL 8B · M5 Pro · 64 GiB</div>
        <h2>Does the answer travel with the fact?</h2>
        <p>Each column tests the same nine questions. Select a cache to see every answer.</p></div></div>
      <div class="depthColumns">
        <div class="depthLayouts">
          <h3>Correct answers that finished</h3>
          <div class="mvSummary mvHead"><span>Cache</span>${thirds.map(t=>`<span>${t}</span>`).join('')}</div>
          ${modes.map((m,i)=>`<button type="button" class="mvSummary" data-cache-mode="${m}"><b>${labels[i]}</b>${thirds.map((_,t)=>{
            const n=facts.filter(k=>row(m,k,t).finished_hit).length
            return `<span>${n}/9<i style="--pct:${n/9*100}%"></i></span>`
          }).join('')}</button>`).join('')}
          <p class="reuseHint" id="mvScore" aria-live="polite"></p>
          <div class="mvSummary mvHead"><span>Document · Key</span>${thirds.map(t=>`<span>${t}</span>`).join('')}</div>
          <div id="mvKeys"></div>
          <p class="reuseHint">✓ Correct and finished · … Correct at the cap · × Miss</p>
        </div>
        <div class="depthDetail"><h3>One key in three places</h3><div id="mvDetail" aria-live="polite"></div></div>
      </div>
    </section>
    <section class="panel depthGuide"><h2>How to read the comparison</h2>
      <p>Each document keeps its original words and token counts. Three complete facts trade places near 15%, 50% and 85% of the prefix. The other facts stay put. Each lookup starts from a fresh copy of the cache.</p>
      <p>Uniform uses four-bit keys throughout. Split uses four bits in the first 18 layers and three in the last 18. Both use two-bit values and TurboQuant seed 0. Bytes refer to one KV head at one position, averaged across layers.</p>
      <p>The first number determines correctness. A finished hit also needs a stop before 32 output tokens. The nine questions share three documents. Moving three facts together can change which neighbors compete for attention.</p>
      <div class="links">${out(repo+'MOVE.md','Results and protocol')}${out(repo+'runs/vl8-move.jsonl','Raw observations')}${link('depth?model=vl8&budget=92&grade=finished','Earlier position breakdown →')}</div>
    </section></div>`
  function inspect(){
    all('[data-fact]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.fact===fact)))
    const first=row(mode,fact,0)
    $('#mvDetail').innerHTML=`<p>Doc ${first.index+1} · ${safe(first.key)}<br>Expected <b>${first.target}</b></p>`+thirds.map((name,t)=>{
      const r=row(mode,fact,t), pct=100*r.target_token/r.prefix
      return `<article>${symbol(r)} <b>${name} third · ${pct.toFixed(1)}%</b>
        <div class="mvTrack" style="--pct:${pct}%"></div>
        <small>Token ${count(r.target_token+1)} of ${count(r.prefix)} · ${r.shift?'Moved':'Original'}</small>
        <code>${safe(r.response)||'∅'}</code>
        <small>${r.output_tokens} output tokens · ${r.stop==='cap'?'Limit reached':'Stopped'}</small>
      </article>`
    }).join('')
    sync('move',{mode,fact:String(fact)})
  }
  function display(){
    all('[data-cache-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.cacheMode===mode)))
    const set=rows.filter(r=>r.mode===mode)
    $('#mvScore').textContent=`${set.filter(r=>r.numeric_score).length}/27 correct · ${set.filter(r=>r.finished_hit).length}/27 correct and finished · ${set.reduce((s,r)=>s+r.output_tokens,0)} output tokens`
    $('#mvKeys').innerHTML=facts.map(k=>`<button type="button" class="mvSummary" data-fact="${k}"><b>${row(mode,k,0).index+1} · ${safe(row(mode,k,0).key)}</b>${thirds.map((_,t)=>symbol(row(mode,k,t))).join('')}</button>`).join('')
    all('[data-fact]').forEach(b=>b.onclick=()=>{
      fact=+b.dataset.fact
      inspect()
      if(innerWidth<=960) $('.mvBoard .depthDetail').scrollIntoView({block:'start'})
    })
    inspect()
  }
  all('[data-cache-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.cacheMode;display()})
  display()
}
