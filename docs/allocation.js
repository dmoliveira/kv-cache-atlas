'use strict'

// Every comparison is paired on the document, question, model and grading rule.
function allocationResults(q){
  const {rows,checks,codecs,modes}=window.ATLAS.allocation
  const letters='ABCDEFGH', documents=[0,1,2], bits=[2,3,4]
  const codec=(k,v)=>Object.keys(codecs).find(m=>codecs[m][0]===k&&codecs[m][1]===v)
  const names={full:'Full BF16',a4:'Affine 4-bit',pool:'Mean',reserve:'Per question',tile:'16-token blocks'}
  function name(m){
    if(codecs[m])return 'TurboQuant '+codecs[m].join('/')
    if(names[m])return names[m]
    const [s,d]=m.split('-')
    return names[s]+' · '+100/d+'%'
  }
  const asks=documents.flatMap(i=>[...letters].map((_,j)=>[i,j]))
  const table=new Map(rows.map(r=>[[r.model,r.mode,r.index,r.asked].join('/'),r]))
  let model=q.get('model')==='vl8'?'vl8':'vl4'
  let mode=modes.includes(q.get('mode'))?q.get('mode'):'tq42'
  let budget=mode.split('-')[1]||(q.get('budget')==='16'?'16':'4')
  let index=validIndex(documents,q.get('index'),0), asked=validIndex(letters,q.get('asked'),4)
  let strict=q.get('grade')==='strict'
  const reference=m=>m.startsWith('pool-')?'full':m.includes('-')?'pool-'+m.split('-')[1]:
    ({tq42:'tq3',tq3:'tq42',tq24:'tq42',tq34:'tq43',tq43:'tq34',tq32:'tq23',tq23:'tq32',full:'tq42'})[m]||'full'
  let base=modes.includes(q.get('base'))&&q.get('base')!==mode?q.get('base'):reference(mode)
  const at=(m,i=index,j=asked)=>table.get([model,m,i,j].join('/'))
  const group=m=>asks.map(([i,j])=>at(m,i,j))
  const pass=r=>strict?r.score:r.numeric_score
  const hits=rs=>rs.reduce((s,r)=>s+pass(r),0)
  const score=rs=>hits(rs)+'/'+rs.length
  const pct=(x,n=2)=>Number((100*x).toFixed(n))+'%'
  const perHead=m=>at(m).cache_bytes/(at(m).kept*window.ATLAS.reuse.heads)
  const toggles=(key,title,choices)=>`<div><span>${title}</span><div class="taskSwitch" role="group" aria-label="${title}">
    ${choices.map(([v,t])=>`<button type="button" data-${key}="${v}">${t}</button>`).join('')}</div></div>`
  const choices=modes.map(m=>[m,name(m)])
  const repo='https://github.com/dmoliveira/kv-cache-atlas/blob/v1.9.0/checks/reuse'
  const bar=(n,d)=>`<span class="allocMeter"><i aria-hidden="true"><i style="width:${pct(n/d)}"></i></i>${n}/${d}</span>`
  main.innerHTML=`<div class="wrap page resultsPage reusePage allocationPage">
    ${resultHeader('reuse','Test how keys, values and nearby tokens compete for space on the same 24 prompts.','allocation','CSV · '+rows.length+' answers')}
    ${reuseTabs('allocation')}
    <section class="panel reuseBoard allocationBoard">
      <div class="taskHero">
        <div><div class="eyebrow">Apple M5 Pro · 64 GiB · MLX-VLM</div>
          <h2>Where should the bits go?</h2>
          <p>Qwen3-VL · 4-bit weights · Text only · Three documents × eight questions</p></div>
        <div class="reuseControls">
          ${toggles('size','Model',[['vl4','4B'],['vl8','8B']])}
          ${toggles('rule','First number',[['numeric','Numeric'],['strict','Strict']])}
        </div>
      </div>
      <div class="allocSplit">
        <div>
          <h3>TurboQuant accuracy</h3>
          <p class="reuseHint">Select a bit pair. Each cell shows correct answers and storage per position in one KV head.</p>
          <div class="bitGrid"><span>K ↓ V →</span>${bits.map(v=>`<strong>V${v}</strong>`).join('')}
          ${[4,3,2].map(k=>`<strong>K${k}</strong>${bits.map(v=>`<button type="button" data-mode="${codec(k,v)}" class="bitCell${k+v===6?' six':''}"></button>`).join('')}`).join('')}</div>
          <p class="allocKey"><i></i> Same 100 B budget <span>K = keys · V = values</span></p>
        </div>
        <div>
          <h3>Three ways to spend 100 bytes</h3>
          <p class="reuseHint">Each keeps every position at 19.53% of BF16 storage. The gray strip accounts for two 16-bit norms.</p>
          <div class="allocBars">${['tq42','tq3','tq24'].map(m=>{
            const [k,v]=codecs[m]
            return `<button type="button" class="bytePair" data-mode="${m}"><span class="allocStack">
              <b style="width:${16*k}%">K · ${16*k} B</b><b style="width:${16*v}%">V · ${16*v} B</b><i></i></span><strong></strong></button>`
          }).join('')}</div>
          <div id="allocControls">${['full','a4'].map(m=>`<button type="button" data-mode="${m}"></button>`).join('')}</div>
        </div>
      </div>
      <div id="allocSummary" aria-live="polite"></div>
    </section>
    <section class="panel reuseAll allocSelection">
      <div class="allocTop"><h3>Which positions should stay?</h3>${toggles('keep','Retain',[['4','25%'],['16','6.25%']])}</div>
      <p class="reuseHint">All three selectors keep the same number of BF16 positions per head. Only A–D guide the ranking. E–H ask for other facts.</p>
      <div class="slotGrid"><div><b>Selection rule</b><b>A–D · Seen</b><b>E–H · Held out</b><b>Total</b></div>
        ${['pool','reserve','tile'].map(s=>`<button type="button" data-slot="${s}"></button>`).join('')}
      </div>
      <p class="reuseHint">Mean averages the four attention windows. Per question gives each question a share of the highest ranks. Blocks use the best token in each group of 16 to keep its neighbors too.</p>
      <div class="links"><a href="#allocation?model=vl8&amp;mode=tile-16&amp;base=pool-16&amp;index=2&amp;asked=1" id="allocLost">Inspect an 8B answer lost despite keeping more copies of the digits →</a></div>
      <details class="spanDetail">
        <summary>Would randomly ordered blocks keep the same digits?</summary>
        <p class="reuseHint">Average number of layer–head pairs, out of 288, keeping all seven digits together. Shuffled gives the exact expectation for randomly ordered positions or blocks at the same budget, including the protected ends. No answers were generated for the shuffled control.</p>
        <div id="spanTable"></div>
      </details>
    </section>
    <section class="panel reuseAll allocMatch">
      <div class="allocTop"><h3>Inspect the same request twice</h3><span id="allocStamp"></span></div>
      <div class="allocSelect">${select('allocBase','Baseline',choices)}${select('allocMode','Selected policy',choices)}</div>
      <div id="allocMovement" aria-live="polite"></div>
      <div class="allocMatrix"><span>Ask</span>${[...letters].map(l=>`<b>${l}</b>`).join('')}
        ${documents.map(i=>`<b>Doc ${i+1}</b>${[...letters].map((l,j)=>`<button type="button" data-doc="${i}" data-ask="${j}" aria-controls="allocRead"></button>`).join('')}`).join('')}
      </div>
      <div id="allocCost"></div>
      <div id="allocRead" aria-live="polite"></div>
      <div class="links"><a id="allocSeed" href="#seeds?panel=lookups"></a></div>
    </section>
    <section class="panel reuseAll allocDiag">
      <div class="allocTop"><h3>How much does attention change?</h3>${select('allocCodec','Bit pair',choices.filter(([m])=>codecs[m]))}</div>
      <p class="reuseHint">The same query and cache states come from a BF16 run. Quantize only keys, only values, or both. Compare the attention output with BF16 before the output projection.</p>
      <div id="allocErrors"></div>
      <p class="reuseHint">Median relative L2 error over 24 fixed inputs per pair, from questions A and E on each document in layers 0, 11, 23 and 35. The last comparison isolates the difference between two ways of computing attention on the same quantized states. A one-token replay cannot measure error accumulated during generation.</p>
      <div class="links"><a download href="data/attention.csv">Download ${checks.length} checks ↓</a><a download href="data/allocation-pairs.csv">Paired costs and scores ↓</a></div>
    </section>
    <section class="panel reuseGuide">
      <h3>What these results cover</h3>
      <p>Each checkpoint answered 24 distinct seven-digit lookups under 17 policies. Numbers in the grid count correct first answers. Numeric accepts valid comma separators. Strict requires consecutive digits. A correct response can still reach the 32-token cap. Check the raw text before relying on a hit.</p>
      <p>These are three synthetic RULER documents, one quantizer seed and two closely related models. All measurements use the text decoder. The prefix share excludes weights, temporary memory and generated tokens. Timings include competing work on this Mac. The 816 generations include 120 control reruns from the earlier 840-answer study.</p>
      <div class="links">${out(repo+'/BUDGET.md','Reproduce the runs')} ${out(repo+'/ALLOCATION.md','Full tables')} ${out(repo.replace('/blob/','/tree/')+'/runs','Raw token IDs')} ${link('model/vl4','4B checkpoint →')} ${link('model/vl8','8B checkpoint →')} ${link('entry/tq','TurboQuant research →')}</div>
    </section>
  </div>`
  function read(){
    const a=at(base),b=at(mode)
    for(const button of all('.allocMatrix button')){
      button.setAttribute('aria-pressed',+button.dataset.doc===index && +button.dataset.ask===asked)
    }
    const shuffle=r=>r.complete===null?'':`<div class="reuseHint">Shuffled expectation · ${r.shuffle_expected_heads<0.01?'&lt;0.01':r.shuffle_expected_heads.toFixed(2)}/288${r.mode.startsWith('tile')?(r.straddles_block?' · Two blocks':' · One block'):''}</div>`
    const card=(r,label)=>`<article><div class="reuseLocation"><b>${label} · ${name(r.mode)}</b>
      <span class="reuseGrade ${pass(r)?'hit':'miss'}">${pass(r)?'Correct':'Miss'}</span></div>
      <div class="reuseNumbers"><div>Reference<strong>${r.target}</strong></div><div>First number<strong>${safe(strict?r.response.match(/\d+/)?.[0]||'—':r.numeric_answer||'—')}</strong></div></div>
      <div class="reuseHint">${count(r.kept)} positions per head · ${(r.cache_bytes/2**20).toFixed(1)} MiB prefix · ${pct(r.prefix_ratio)} of BF16</div>
      <div class="reuseHint">${r.complete===null?'No questions used in advance':(r.used_for_selection?'Known':'Held out')+' · '+r.complete+'/288 layer–head pairs kept all seven digits'}</div>
      ${shuffle(r)}
      <div class="reuseRaw"><b>Model output</b><span>${r.tokens.length} tokens · ${r.stop==='cap'?'at limit':'end token'}</span><code>${safe(r.response||'No output')}</code></div>
      ${r.response&&!r.response.trim()?'<small>Whitespace only</small>':''}</article>`
    $('#allocRead').innerHTML=`<p><strong>Document ${index+1} · ${letters[asked]} · ${safe(b.key)}</strong> <span>Answer starts at token ${count(b.span[0]+1)} of ${count(b.prefix)}</span></p>
      <div>${card(a,'Baseline')}${card(b,'Selected')}</div>`
    const split=['tq4','tq42','tq3','tq24'].includes(mode)?mode:'tq42'
    $('#allocSeed').href=`#seeds?panel=lookups&model=${model}&mode=${split}&index=${index}&asked=${asked}${strict?'&grade=strict':''}`
    $('#allocSeed').textContent=`Check this question at three seeds with ${name(split)} →`
    sync('allocation',{model,mode,base,budget,index:String(index),asked:String(asked),grade:strict?'strict':''})
    const params=`?model=${model}&budget=${budget}&index=${index}${asked<4?'&asked='+asked:''}`
    all('.guideTabs a')[0].href='#reuse'+params
    all('.guideTabs a')[1].href='#guides'+params
  }
  function compare(){
    const rs=group(mode),prev=group(base)
    const tokens=xs=>xs.reduce((n,r)=>n+r.tokens.length,0)
    const no=xs=>xs.filter(r=>!/\d/.test(r.response)).length
    const cap=xs=>xs.filter(r=>r.stop==='cap').length
    $('#allocCost').innerHTML=`<span>Generated tokens <b>${tokens(prev)} → ${tokens(rs)}</b></span><span>No digits <b>${no(prev)} → ${no(rs)}</b></span><span>At limit <b>${cap(prev)} → ${cap(rs)}</b></span><span>Turns <b>24 → 24</b></span>`
    let gains=0,losses=0
    all('.allocMatrix button').forEach((button,i)=>{
      const x=pass(prev[i]),y=pass(rs[i])
      gains+=Number(y>x)
      losses+=Number(y<x)
      button.textContent=y>x?'+':y<x?'−':y?'✓':'×'
      button.className=y>x?'gain':y<x?'loss':y?'bothHit':'bothMiss'
      button.setAttribute('aria-label',`Document ${rs[i].index+1}, ${rs[i].question_id}, ${y>x?'gained':y<x?'lost':y?'both correct':'both missed'}`)
    })
    $('#allocMovement').innerHTML=`<b>${score(prev)} → ${score(rs)}</b><span>+ ${gains} gained</span><span>− ${losses} lost</span><span>✓ ${hits(rs)-gains} both correct</span><span>× ${rs.length-hits(rs)-losses} both missed</span>`
    $('#allocStamp').textContent=`${model==='vl8'?'8B':'4B'} · ${strict?'Strict':'Numeric'}`
    $('#allocMode').value=mode
    $('#allocBase').value=base
    read()
  }
  function errors(){
    const m=$('#allocCodec').value
    const data=checks.filter(r=>r.model===model && r.mode===m)
    function median(f){
      const vals=data.map(r=>r[f]).sort((a,b)=>a-b)
      return (vals[11]+vals[12])/2
    }
    const labels=[['key_only','Keys only'],['value_only','Values only'],['both','Both unpacked'],['decode_vs_full','Native decode']]
    const max=Math.max(1,...labels.map(([f])=>median(f)))
    $('#allocErrors').innerHTML=`<div>${labels.map(([f,label])=>`<div><b>${label}</b><i><i style="width:${pct(median(f)/max)}"></i></i><span>${pct(median(f))}</span></div>`).join('')}</div>
      <aside><span>Native vs unpacked</span><strong>${pct(median('decode_vs_unpacked'),3)}</strong><small>Median · ${pct(Math.max(...data.map(r=>r.decode_vs_unpacked)),3)} max</small></aside>`
  }
  function spanTable(){
    const value=n=>n>0&&n<0.01?'&lt;0.01':n.toFixed(2)
    const average=(rs,f)=>rs.reduce((a,r)=>a+r[f],0)/rs.length
    $('#spanTable').innerHTML=[true,false].map(known=>`<div>
      <b>${known?'Known · A–D':'Held out · E–H'}</b>
      <div><span>Rule</span><span>Observed</span><span>Shuffled</span></div>
      ${['pool','reserve','tile'].map(s=>{
        const rs=group(s+'-'+budget).filter(r=>r.used_for_selection===known)
        return `<div><span>${names[s]}</span><b>${value(average(rs,'complete'))}</b><span>${value(average(rs,'shuffle_expected_heads'))}</span></div>`
      }).join('')}</div>`).join('')
  }
  function render(){
    for(const [key,val] of [['size',model],['keep',budget],['rule',strict?'strict':'numeric']]){
      all(`.allocationPage [data-${key}]`).forEach(b=>b.setAttribute('aria-pressed',b.dataset[key]===val))
    }
    for(const b of all('.allocationBoard [data-mode]')){
      const m=b.dataset.mode,rs=group(m),value=score(rs)
      b.setAttribute('aria-pressed',m===mode)
      b.setAttribute('aria-label',name(m)+', '+value+' correct, '+perHead(m)+' bytes per position per head')
      if(b.classList.contains('bitCell')){
        b.innerHTML=`<b>${value}</b><small>${perHead(m)} B</small>`
        b.dataset.grade=hits(rs)===rs.length?'all':hits(rs)===0?'none':'some'
      }else if(b.classList.contains('bytePair'))b.querySelector('strong').textContent=value
      else b.innerHTML=`<span>${name(m)}</span><strong>${value}</strong><small>${pct(rs[0].prefix_ratio,3)} of BF16</small>`
    }
    for(const b of all('.slotGrid button')){
      const s=b.dataset.slot,m=s+'-'+budget,rs=group(m)
      b.setAttribute('aria-pressed',m===mode)
      b.innerHTML=`<b>${names[s]}</b>${[true,false].map(known=>bar(hits(rs.filter(r=>r.used_for_selection===known)),12)).join('')}<strong>${score(rs)}</strong>`
    }
    spanTable()
    const rs=group(mode)
    const storage=m=>documents.reduce((n,i)=>n+at(m,i,0).cache_bytes,0)
    $('#allocSummary').innerHTML=`<strong>${name(mode)}</strong><span>${score(rs)} correct</span><span>${pct(storage(mode)/storage('full'))} of BF16</span><span>${rs.filter(r=>!/\d/.test(r.response)).length} without digits</span><span>${rs.filter(r=>r.stop==='cap').length} at limit</span><button type="button">Read answers ↓</button>`
    $('#allocSummary button').onclick=()=>{$('#allocMode').focus({preventScroll:true});$('.allocMatch').scrollIntoView({block:'start'})}
    $('#allocCodec').value=codecs[mode]?mode:'tq42'
    errors()
    compare()
  }
  function choose(m,automatic){
    if(automatic)base=reference(m)
    else if(m===base)base=mode
    mode=m
    if(m.includes('-'))budget=m.split('-')[1]
    render()
  }
  all('.allocationBoard [data-size]').forEach(b=>b.onclick=()=>{model=b.dataset.size;render()})
  all('.allocationBoard [data-rule]').forEach(b=>b.onclick=()=>{strict=b.dataset.rule==='strict';render()})
  all('.allocationBoard [data-mode]').forEach(b=>b.onclick=()=>choose(b.dataset.mode,true))
  all('.slotGrid button').forEach(b=>b.onclick=()=>choose(b.dataset.slot+'-'+budget,true))
  all('.allocSelection [data-keep]').forEach(b=>b.onclick=()=>{
    budget=b.dataset.keep
    choose((mode.includes('-')?mode.split('-')[0]:'tile')+'-'+budget,true)
  })
  all('.allocMatrix button').forEach(b=>b.onclick=()=>{index=+b.dataset.doc;asked=+b.dataset.ask;read()})
  $('#allocMode').onchange=e=>choose(e.target.value,false)
  $('#allocBase').onchange=e=>{
    if(e.target.value===mode){const next=base;base=mode;choose(next,false)}
    else{base=e.target.value;compare()}
  }
  $('#allocLost').onclick=e=>{
    if(e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return
    e.preventDefault()
    index=2
    asked=1
    model='vl8'
    strict=false
    choose('tile-16',true)
    $('#allocSummary button').click()
  }
  $('#allocCodec').onchange=e=>choose(e.target.value,true)
  render()
}
