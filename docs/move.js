'use strict'

function moveResults(q){
  const rows=window.ATLAS.move
  const models=['vl4','vl8']
  let model=q.get('model')==='vl4'?'vl4':'vl8'
  const modes=['full','tq42','first-92'], labels=['BF16 · 512 B','Uniform · 100 B','Split · 92 B']
  const thirds=['First','Middle','Last'], facts=Array.from({length:9},(_,k)=>k)
  const id=r=>(r.index-3)*3+r.asked
  const cells=new Map(rows.map(r=>[[r.model,r.mode,id(r),r.third].join('/'),r]))
  const row=(m,k,t,size=model)=>cells.get([size,m,k,t].join('/'))
  let fact=validIndex(facts,q.get('fact'),2)
  let mode=modes.includes(q.get('mode'))?q.get('mode'):'first-92'
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.16.0/checks/reuse/'
  const mark=r=>r.finished_hit?['done','✓','Correct and finished']:r.numeric_score?['cut','…','Correct at limit']:['wrong','×','Miss']
  const symbol=r=>`<span class="mvMark ${mark(r)[0]}" title="${mark(r)[2]}" aria-label="${mark(r)[2]}">${mark(r)[1]}</span>`
  main.innerHTML=`<div class="wrap page resultsPage reusePage">
    ${resultHeader('reuse','Move the same nine facts across three documents and compare the answers at each position.','move','CSV · 162 answers')}
    ${reuseTabs('move')}
    <section class="panel reuseBoard mvBoard">
      <div class="taskHero"><div><div class="eyebrow">Qwen3-VL 4B and 8B · M5 Pro · 64 GiB</div>
        <h2>Does the answer travel with the fact?</h2>
        <p>Each column tests the same nine questions. Select a model and cache to see every answer.</p></div></div>
      <div class="depthColumns">
        <div class="depthLayouts">
          <div class="depthTop"><h3>Correct answers that finished</h3>
            <div><div class="taskSwitch" role="group" aria-label="Qwen3-VL model">
              <button type="button" data-mv-model="vl4">4B</button>
              <button type="button" data-mv-model="vl8">8B</button>
            </div></div></div>
          <div class="mvSummary mvHead"><span>Cache</span>${thirds.map(t=>`<span>${t}</span>`).join('')}</div>
          ${modes.map((m,i)=>`<button type="button" class="mvSummary" data-cache-mode="${m}"><b>${labels[i]}</b></button>`).join('')}
          <p class="reuseHint" id="mvScore" aria-live="polite"></p>
          <div class="mvSummary mvHead"><span>Document · Key</span>${thirds.map(t=>`<span>${t}</span>`).join('')}</div>
          <div id="mvKeys"></div>
          <p class="reuseHint">✓ Correct and finished · … Correct at the cap · × Miss</p>
        </div>
        <div class="depthDetail"><h3>One key in three places</h3><div id="mvDetail" aria-live="polite"></div></div>
      </div>
    </section>
    <section class="panel depthUniform mvReplay">
      <div class="eyebrow">Token replay · simulated stop</div>
      <h2>How soon could a caller read the number?</h2>
      <p class="reuseHint">Replay stops at the closing bold marker around a seven-digit number at the start of the response. Unmatched answers keep their full cost. The dark bar shows the fraction of output tokens retained. ${link("live","Compare with live stops →")}</p>
      <div id="mvCost"></div>
      <h3>When a complete number is wrong</h3>
      <p class="reuseHint">The earlier layer study covers 16 cache layouts. Choose a group to check how often the first complete field matched the target.</p>
      <div id="mvFilter"></div><div id="mvStress" aria-live="polite"></div>
      <div class="links"><a href="data/depth.csv" download>Earlier 1,536 answers ↓</a>${out(repo+'field_stop.py','Replay rule')}</div>
    </section>
    <section class="panel depthGuide"><h2>How to read the comparison</h2>
      <p>Each document keeps its original words and token counts. Three complete facts trade places near 15%, 50% and 85% of the prefix. The other facts stay put. Each lookup starts from a fresh copy of the cache.</p>
      <p>Uniform uses four-bit keys throughout. Split uses four bits in the first 18 layers and three in the last 18. Both use two-bit values and TurboQuant seed 0. Bytes refer to one KV head at one position, averaged across layers.</p>
      <p>The first number determines correctness. A finished hit also needs a stop before 32 output tokens. The nine questions share three documents. Moving three facts together can change which neighbors compete for attention.</p>
      <div class="links">${out(repo+'MOVE.md','Results and protocol')}${out(repo+'runs/vl4-move.jsonl','4B log')}${out(repo+'runs/vl8-move.jsonl','8B log')}${link('depth?model=vl4&budget=92&grade=finished','4B layer results →')}${link('depth?model=vl8&budget=92&grade=finished','8B layer results →')}</div>
    </section></div>`
  function inspect(){
    all('[data-fact]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.fact===fact)))
    const first=row(mode,fact,0)
    $('#mvDetail').innerHTML=`<p>${model.slice(-1)}B · Doc ${first.index+1} · ${safe(first.key)}<br>Expected <b>${first.target}</b></p>`+thirds.map((name,t)=>{
      const r=row(mode,fact,t), pct=100*r.target_token/r.prefix
      return `<article>${symbol(r)} <b>${name} third · ${pct.toFixed(1)}%</b>
        <div class="mvTrack" style="--pct:${pct}%"></div>
        <small>Token ${count(r.target_token+1)} of ${count(r.prefix)} · ${r.shift?'Moved':'Original'}</small>
        <code>${safe(r.response)||'∅'}</code>
        <small>${r.output_tokens} output tokens · ${r.stop==='cap'?'Limit reached':'Stopped'} · ${r.field_value?'Field closed at '+r.replay_tokens:'No closed field'}</small>
      </article>`
    }).join('')
    sync('move',{mode,fact:String(fact),model,study:filter.value})
  }
  const layouts=window.ATLAS.depth.modes
  $('#mvFilter').innerHTML=select('mvStudy','Earlier cache layout',Object.entries(layouts).map(([k,v])=>[k,v.name+' · '+v.size+' B']),'All layouts')
  const filter=$('#mvStudy')
  if(Object.hasOwn(layouts,q.get('study')))filter.value=q.get('study')
  filter.onchange=()=>{replay();inspect()}
  function replay(){
    const sum=(rs,key)=>rs.reduce((s,r)=>s+r[key],0)
    $('#mvCost').innerHTML=models.map(size=>{
      const rs=rows.filter(r=>r.model===size&&r.mode===mode)
      const observed=sum(rs,'output_tokens'), kept=sum(rs,'replay_tokens')
      return `<div><b>${size.slice(-1)}B · ${labels[modes.indexOf(mode)]}</b>
        <strong>${observed} → ${kept} tokens</strong>
        <div class="mvBar" style="--pct:${kept/observed*100}%"></div>
        ${sum(rs,'field_correct')}/27 correct fields · ${observed-kept} tokens after the field</div>`
    }).join('')
    const depth=window.ATLAS.depth.rows.filter(r=>!filter.value||r.mode===filter.value)
    $('#mvStress').innerHTML=models.map(size=>{
      const rs=depth.filter(r=>r.model===size), hits=sum(rs,'field_correct'), closed=rs.filter(r=>r.field_value)
      const wrong=closed.find(r=>!r.field_correct)
      let example=''
      if(wrong){
        const budget=wrong.mode.endsWith('-92')?92:84
        const which=wrong.mode.includes('-')?'mode':'base'
        const route=`depth?model=${size}&budget=${budget}&${which}=${wrong.mode}&split=${wrong.index<3?'original':'new'}&doc=${wrong.index%3}&asked=${wrong.asked}`
        example=link(route,`Read ${wrong.field_value} instead of ${wrong.target} →`)
      }
      return `<div><b>${size.slice(-1)}B · ${rs.length} outputs</b><p>${hits} correct · ${closed.length-hits} wrong · ${rs.length-closed.length} unmatched</p>${example}</div>`
    }).join('')
  }
  function display(){
    all('[data-mv-model]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mvModel===model)))
    all('[data-cache-mode]').forEach(b=>{
      const m=b.dataset.cacheMode
      b.innerHTML=`<b>${labels[modes.indexOf(m)]}</b>`+thirds.map((_,t)=>{
        const n=facts.filter(k=>row(m,k,t).finished_hit).length
        return `<span>${n}/9<i style="--pct:${n/9*100}%"></i></span>`
      }).join('')
    })
    replay()
    all('[data-cache-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.cacheMode===mode)))
    const set=rows.filter(r=>r.mode===mode&&r.model===model)
    $('#mvScore').textContent=`${set.filter(r=>r.numeric_score).length}/27 correct · ${set.filter(r=>r.finished_hit).length}/27 correct and finished · ${set.reduce((s,r)=>s+r.output_tokens,0)} output tokens`
    $('#mvKeys').innerHTML=facts.map(k=>`<button type="button" class="mvSummary" data-fact="${k}"><b>${row(mode,k,0).index+1} · ${safe(row(mode,k,0).key)}</b>${thirds.map((_,t)=>symbol(row(mode,k,t))).join('')}</button>`).join('')
    all('[data-fact]').forEach(b=>b.onclick=()=>{
      fact=+b.dataset.fact
      inspect()
      if(innerWidth<=960) $('.mvBoard .depthDetail').scrollIntoView({block:'start'})
    })
    inspect()
  }
  all('[data-mv-model]').forEach(b=>b.onclick=()=>{model=b.dataset.mvModel;display()})
  all('[data-cache-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.cacheMode;display()})
  display()
}
