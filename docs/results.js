'use strict'

// A comparison always stays inside a single source, metric pair and setting.
function resultHeader(active, description, download, downloadLabel) {
  const nav = [
    ['results','Published',benchmarks.length,'M4 20V10m8 10V4m8 16v-6'],
    ['reuse','Reuse',window.ATLAS.reuse.rows.length+window.ATLAS.reuse.subsets.length+window.ATLAS.allocation.rows.length+window.ATLAS.depth.rows.length+window.ATLAS.move.length+2*window.ATLAS.live.length+window.ATLAS.qa.length+window.ATLAS.extended.length,'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'],
    ['visibility','Probes',window.ATLAS.visibility.rows.length,'M2 12q10-16 20 0-10 16-20 0ZM9 12a3 3 0 1 0 6 0 3 3 0 1 0-6 0'],
    ['tasks','Tasks',window.ATLAS.transfer.rows.length+window.ATLAS.transfer.retest.length+window.ATLAS.seeds.rows.length+window.ATLAS.seeds.lookups.filter(r=>r.origin==='lookup').length,'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z'],
    ['long','8K–64K',window.ATLAS.long.pairs.length,'M3 3v18h18M6 15l5-6 4 3 6-8'],
    ['mac','1K–4K',window.ATLAS.mac.length,'M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3'],
    ['measurements','Layers',cache.length+layers.length,'M2 5h20v12H2zM8 21h8m-4-4v4'],
    ['findings','Findings',entries.length,'M4 6h16M4 12h16M4 18h16']
  ]
  return `<div class="resultIntro">
    <div><h1>Benchmark results</h1><p>${description}</p></div>
    <a class="button csvDownload" download href="data/${download}.csv">${downloadLabel} ↓</a>
  </div>
  <div class="subnav" role="navigation" aria-label="Result views">
    ${nav.map(([id,name,total,path])=>`<a href="#${id}" ${active===id?'aria-current="page"':''}>
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${path}"/></svg>
      ${name}<span>${total}</span></a>`).join('')}
  </div>`
}

function relatedStudies(e) {
  const linked={
    kvtuner:['allotrope'],mikv:['allotrope'],cam:['asymmerge'],h2o:['asymmerge'],pmkvq:['multialloc'],kvmix:['multialloc'],
    zip:['contrast','taskpress','kvsquared'],scbench:['contrast'],epic:['daric','darictools'],blend:['daric','darictools','ordercheck'],duo:['baton'],
    ruler:['visibility','taskpress','spark','a2ats','fastkv','laq','lookaheadkv','grkv','dropkv'],
    longbench:['repurpose','reskv','recalkv','compresskv','grkv'],
    knorm:['faithfulness'],bits:['bitsdetail'],tq:['tqmrcr','defect','ratequant'],snap:['contrast','bitsdetail','visibility','reskv','spark','dropkv','compresskv'],keydiff:['visibility','kvsquared','quill','quillada'],adakv:['visibility','reskv'],expected:['visibility'],tova:['visibility','quill'],think:['spark'],kivi:['faithfulness','lexico','defect','asymbits','asymshort','kvmix','pmkvq','pmkvqspeed','allotrope'],oscar:['nova'],qfilter:['fasprojection'],laq:['lore']
  }
  return benchmarks.filter(b=>linked[e.id]?.includes(b.id)||b.entry===e.id || (e.id==='last' && b.entry==='lastq') || (e.id==='tq' && b.entry==='tqv'))
}
function localTaskLink(id) {
  if(['asymbits','kvmix','ratequant','multialloc','kvtuner'].includes(id))return link('depth','Fixed layer experiment →')
  if(['kvsquared','spill','fas','quill','kvp','defect'].includes(id))return link('guides','M5 Pro question sets →')
  if(['contrast','zip','ordercheck','repurpose','tangram'].includes(id))return link('reuse','M5 Pro question pairs →')
  if(['visibility','snap','taskpress','reskv','proofkv'].includes(id))return link('visibility','M5 Pro selection maps →')
  const choice={longbench:'task=passage_retrieval_en',ruler:'task=niah_single_1',tq:'mode=tq4',knorm:'mode=norm',stream:'mode=sink',window:'mode=recent'}
  return choice[id]?link('tasks?'+choice[id],'M5 Pro task samples →'):''
}
function benchmarkLinks(e,withSamples=true) {
  const sample=withSamples?localTaskLink(e.id):''
  const related=relatedStudies(e)
  return (related.length||sample) ? `<div class="links benchmarkLinks">${sample}${e.id==='tq'?link('depth','Layer placement →')+link('seeds','Compare three seeds →')+link('allocation','K/V bit grid →')+link('long?mode=tq4','64K on M5 Pro →')+link('mac','1K–4K lookups →'):''}${related.map(s=>link('results?study='+s.id,s.name+' →')).join('')}</div>` : ''
}

// Keep the precision used in the source, including trailing zeroes.
function reading(raw, unit) {
  const value=String(raw).replace(/^\d+/,n=>count(+n))
  return value+(['PPL','points','agents','reported','sequences',''].includes(unit)?'':unit==='%'?'%':' '+unit)
}

function differenceFrom(unit,reference,value){
  const difference=+value-reference
  const relative=!['%','PPL','points','cells'].includes(unit)
  const decimals=relative?1:Math.max(...[reference,value].map(v=>String(v).split('.')[1]?.length||0))
  if(relative&&+reference===0)return {raw:null,text:'N/A',relative}
  const raw=relative?difference/reference*100:difference
  const magnitude=Number(Math.abs(raw).toFixed(decimals))
  const suffix=relative?'%':unit==='%'?' pp':unit==='points'?' pts':unit==='cells'?' cells':''
  const sign=!magnitude?'':raw<0?'−':'+'
  return {raw,text:sign+magnitude+suffix,relative}
}
function change([label,unit], reference, value) {
  const {text,relative}=differenceFrom(unit,reference,value)
  const details=text==='N/A'?'Relative change from zero is undefined':relative?'relative change':unit==='%'?'percentage points':unit==='points'?'score difference':unit==='cells'?'change in cells won':'perplexity difference'
  return `<div class="delta"><span>${safe(label)}</span><strong>${text}</strong>
    <small>${safe(reading(reference,unit==='%'?'%':''))} → ${safe(reading(value,unit))}</small>
    <span class="srOnly">${details}</span></div>`
}

function headerUnit(unit){
  return ['KB/token','KiB/token','tokens','tok/s','points','bits','sequences','cells'].includes(unit)
}
function metricHead([label,unit,preferred]){
  return `<span>${safe(label)}<small>${preferred==='higher'?'↑ Higher':'↓ Lower'} is better${headerUnit(unit)?' · '+safe(unit):''}</small></span>`
}
function track(value, upper, label, digits=0) {
  return `<span class="reading"><span class="track" aria-hidden="true"><i style="width:${100*value/upper}%"></i></span><b style="min-width:${digits}ch">${safe(label)}</b></span>`
}
function validIndex(values,input,fallback,first=0) {
  const idx=Number(input)
  return input!==null && input!=='' && Number.isInteger(idx) && idx>=first && idx<values.length?idx:fallback
}

// A zero-centered plot shows how the second metric changes in each matched pair.
function acrossSettings(study,setting,variant,base) {
  if(study.sets.length<2)return ''
  const [measure,unit,preference]=study.right
  const pairs=study.sets.flatMap(({name,rows},i)=>{
    const row=rows.find(r=>r[0]===variant)
    const reference=rows.find(r=>r[0]===base)
    if(!row||!reference)return []
    const change=differenceFrom(unit,reference[2],row[2])
    return change.raw===null?[]:[{name,i,...change}]
  })
  if(pairs.length<2)return ''
  const extent=Math.max(...pairs.map(p=>Math.abs(p.raw)))||1
  return `<section class="panel settingSummary">
    <h3>${safe(measure)} across settings</h3>
    <p>${safe(variant)} vs. ${safe(base)} within each setting. The center line is zero change. ${preference==='lower'?'Lower':'Higher'} is better.</p>
    ${pairs.map(p=>`<button type="button" data-setting="${p.i}" ${p.i===setting?'aria-current="true"':''}>
      <span>${safe(p.name)}</span><span class="changeAxis" aria-hidden="true"><i style="width:${Math.abs(p.raw)*50/extent}%;${p.raw<0?'right':'left'}:50%"></i></span>
      <span>${p.text}</span></button>`).join('')}
    <p>Select a row to open its test setup and raw values.</p>
  </section>`
}

function resultsView(q) {
  const scenarios=benchmarks.flatMap(b=>b.sets)
  const total=scenarios.reduce((n,s)=>n+s.rows.length,0)
  const options=benchmarks.map(b=>[b.id,b.name])
  let study=benchmarks.find(b=>b.id===q.get('study')) || benchmarks[0]
  let setting=validIndex(study.sets,q.get('set'),0)
  const start=study.sets[setting].rows
  let baseline=validIndex(start,q.get('base'),0)
  let variant=validIndex(start,q.get('variant'),start.length-1)
  if(variant===baseline)variant=baseline===start.length-1?0:start.length-1
  main.innerHTML=`<div class="wrap page resultsPage">
    ${resultHeader('results','Explore '+scenarios.length+' published test settings. Choose any two rows from the same test.','benchmarks','Download CSV · '+total+' rows')}
    <div class="studyLayout">
      <aside class="studyPicker" aria-label="Published comparisons">
        ${search('Method, model or test','studySearch')}
        <span id="studyCount" role="status"></span>
        ${select('study','Comparison',options)}
        <div class="studyList panel">${benchmarks.map((b,i)=>`<button type="button" data-study="${b.id}" aria-controls="studyView">
          <span class="ordinal">${String(i+1).padStart(2,'0')}</span><span>${safe(b.name)}<small>${safe(b.focus)}</small></span></button>`).join('')}</div>
      </aside>
      <div id="studyView"></div>
    </div></div>`

  function filterStudies(){
    const terms=val('studySearch').trim().split(/\s+/).map(norm)
    const hits=benchmarks.filter((b,i)=>{
      const text=norm([b.name,b.id,b.focus,b.left[0],b.right[0],byId[b.entry].name,
        ...b.sets.flatMap(s=>[s.model,s.name,s.conditions,...s.rows.map(row=>row[0])])].join(' '))
      const match=terms.every(term=>text.includes(term))
      $('[data-study="'+b.id+'"]').hidden=!match
      $('#study').options[i].hidden=!match
      $('#study').options[i].disabled=!match
      return match
    })
    $('#studyCount').textContent=hits.length?hits.length+' of '+benchmarks.length+' comparisons':'No matches. Try another model or task.'
    $('#studyView').hidden=$('.studyList').hidden=$('#study').closest('label').hidden=!hits.length
    if(hits.length&&!hits.includes(study))choose(hits[0].id)
    $('.studyList').scrollTop=0
  }
  function choose(id) {
    if(study.id===id)return
    study=benchmarks.find(b=>b.id===id)
    setting=baseline=0
    variant=study.sets[0].rows.length-1
    render()
  }
  function changeSetting(index) {
    const previous=study.sets[setting].rows
    const choices=study.sets[index].rows
    const find=i=>choices.findIndex(row=>row[0]===previous[i][0])
    const next=find(variant)
    baseline=Math.max(0,find(baseline))
    variant=next>=0&&next!==baseline?next:baseline===choices.length-1?0:choices.length-1
    setting=index
    render()
    $('#setting').focus({preventScroll:true})
  }
  function update(){
    const {rows}=study.sets[setting]
    const [base,x0,y0]=rows[baseline], [name,x,y]=rows[variant]
    $('#deltas').innerHTML=`<div class="versus"><span>Selected</span><strong>${safe(name)}</strong><small>vs. ${safe(base)}</small></div>
      ${change(study.left,x0,x)}${change(study.right,y0,y)}`
    all('[data-variant]').forEach(el=>el.setAttribute('aria-pressed',String(+el.dataset.variant===variant)))
    $('#across').innerHTML=acrossSettings(study,setting,name,base)
    all('[data-setting]').forEach(el=>el.onclick=()=>{
      changeSetting(+el.dataset.setting)
      $('#studyView').scrollIntoView({block:'start'})
    })
    sync('results',{study:study.id===benchmarks[0].id?'':study.id,set:setting,base:baseline,variant:variant===rows.length-1?'':String(variant)})
  }
  function render(){
    $('#study').value=study.id
    all('[data-study]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.study===study.id)))
    const s=study.sets[setting]
    const instrument=study.sets.length>1
    const label=({lastscale:'Length',spark:'Selector',taskpress:'Eviction',tailkeep:'Visual eviction',proofkv:'Length',peak:'Context',decode:'Hardware',speed:'Workload',fastkv:'Context',laq:'Budget',recalkv:'Compression',compresskv:'KV slots',foresightkv:'Length',grkv:'Selector'})[study.id]||'Model'
    const subtext=s.model===s.name && instrument ? study.focus : s.model
    const metrics=[study.left,study.right]
    const extent=metrics.map(([,unit],i)=>unit==='%'?100:unit==='cells'?36:Math.max(...s.rows.map(row=>+row[i+1])))
    const columns=metrics.map(([,unit],i)=>{
      const labels=s.rows.map(row=>reading(row[i+1],headerUnit(unit)?'':unit))
      return {labels,width:Math.max(...labels.map(value=>value.length))}
    })
    const config=instrument ? select('setting',label,study.sets.map((s,i)=>[i,s.name])):''
    const doc=byId[study.entry]
    const extraSources=study.id==='recache'?out(study.source[1].split('#')[0]+'#S6.T4','Unseen tools · Table 4'):
      ['multialloc','pmkvq','kvmix','ratequant','asymbits','asymmerge','allotrope'].includes(doc.id)?({
        multialloc:link('results?study=multialloc&set='+setting+'&base=2','Use PM-KVQ as baseline →'),
        pmkvq:link(study.id==='pmkvq'?'results?study=pmkvqspeed&base=1':'results?study=pmkvq&base=1',study.id==='pmkvq'?'See batch throughput →':'See math accuracy →'),
        kvmix:link('results?study=kvmix&base=2','Compare with random placement →'),
        ratequant:link('test/ratequant?engine=VeloxQuant-MLX','MLX adaptation →'),
        asymbits:link('compare?a=asymbits&b=asymmerge&c=none','Separate the two AsymKV papers →'),
        asymmerge:link('compare?a=asymbits&b=asymmerge&c=none','Separate the two AsymKV papers →'),
        allotrope:link('test/allotrope?engine=vLLM','Check vLLM evidence →')
      })[doc.id]:
      study.id==='kvboost'?doc.links.filter(([name])=>name==='Benchmark caveat').map(([name,url])=>out(url,name)).join(''):
      ['kvsquared','fas','quill','defect','spill'].includes(doc.id)?link('guides','M5 Pro question sets →'):
      ['tq','tqv'].includes(doc.id)?link('seeds','M5 Pro seed comparison →')+link('allocation','M5 Pro bit grid →'):
      study.id==='contrast'?link('reuse','M5 Pro question pairs →'):
      study.id==='bitsdetail'?doc.links.filter(([label])=>label.startsWith(s.model+' · ')).map(([label,url])=>out(url,label.slice(s.model.length+3)+' JSON')).join(' '):
      study.id==='lastscale'?doc.links.filter(([label])=>label==='Serving benchmark').map(([label,url])=>out(url,label)).join(' '):''
    $('#studyView').innerHTML=`<section class="panel plot" aria-labelledby="studyTitle">
      <div class="plotTop">
        <div class="chartTitle"><div><h2 id="studyTitle">${safe(study.name)}</h2><p>${safe(subtext)}</p></div>
        ${config||`<span class="reportRef">${out(study.source[1],study.source[0])}</span>`}</div>
        <div id="deltas" aria-live="polite" aria-atomic="true"></div>
      </div>
      <div class="chartBody">
        <div class="baselinePicker">
          ${select('chartBaseline','Baseline',s.rows.map(([name],i)=>[i,name]))}
          <button type="button" id="flipPair" aria-label="Swap the baseline and selected configuration"><span aria-hidden="true">⇄</span> Swap</button>
        </div>
        <div class="chartGrid chartHead"><span>Configuration<small>Select a row</small></span>${metrics.map(metricHead).join('')}</div>
        ${s.rows.map(([name,...values],index)=>{
          const bars=values.map((v,i)=>track(+v,extent[i],columns[i].labels[index],columns[i].width)).join('')
          const text=values.map((v,i)=>metrics[i][0]+' '+reading(v,metrics[i][1])).join(', ')
          return index===baseline ? `<div class="chartGrid chartRow reference"><span class="method">${safe(name)}<small>Baseline</small></span>${bars}</div>`
          : `<button class="chartGrid chartRow" type="button" data-variant="${index}" aria-controls="deltas" aria-label="Compare ${safe(name)} with ${safe(s.rows[baseline][0])}, ${safe(text)}"><span class="method">${safe(name)}</span>${bars}</button>`
        }).join('')}
        <p class="scaleNote">Each scale starts at zero. ${study.right[1]==='cells'?'Each bar spans 36 possible wins.':study.right[1]==='%'?'The difference between two percentages is in percentage points (pp).':study.right[1]==='points'?'Scores change in points.':study.right[1]==='PPL'?'PPL is perplexity.':'Changes are relative to the baseline.'}</p>
      </div>
      <div class="plotNotes">
        <p class="findingNote"><strong>What to notice</strong> ${safe(s.note)}</p>
        <p><strong>Test setup</strong> ${safe(s.conditions)}</p>
        <div class="links">${out(study.source[1],study.source[0])} ${extraSources} ${link('entry/'+doc.id,'Timeline entry →')} ${['asymbits','kvmix','ratequant','multialloc','tq','tqv'].includes(doc.id)?link('depth','Fixed layer experiment →'):''} ${study.id==='grkv'?out(study.source[1].split('#')[0]+'#A6.T14','RULER table'):''} ${doc.id==='tqeval'||doc.id==='tqv'?link('visibility?budget=4&ref=tq4','Mac comparison →'):''} ${doc.id==='ordercheck'?link('test/blend','CacheBlend test plan →'):doc.id==='visibility'?link('visibility','Mac selection maps →'):doc.id==='faith'?link('tasks','Mac task samples →'):link(kitURL(byId[({tqeval:'tq',bitssnap:'bits',tqv:'tq',lastq:'last',peaktest:'tq'})[doc.id]||doc.id]),'Test plan →')} ${link('findings?search='+encodeURIComponent(doc.name.split(' · ')[0].split(' in ')[0]),'Related findings →')}<button type="button" class="copyResult">Copy link</button></div>
      </div>
    </section><div id="across"></div>`
    $('.copyResult').onclick=async event=>{
      const target=event.currentTarget
      const url='https://dmoliveira.github.io/kv-cache-atlas/'+location.hash
      try{
        await navigator.clipboard.writeText(url)
        target.textContent='Link copied'
        setTimeout(()=>{target.textContent='Copy link'},2000)
      }catch{
        const field=document.createElement('input')
        field.type='text'
        field.readOnly=true
        field.value=url
        field.setAttribute('aria-label','Link to this comparison')
        target.replaceWith(field)
        field.select()
      }
    }
    if(instrument){
      $('#setting').value=String(setting)
      $('#setting').onchange=()=>changeSetting(Number(val('setting')))
    }
    function setBaseline(index,control){
      if(variant===index)variant=baseline
      baseline=index
      render()
      $(control).focus({preventScroll:true})
    }
    $('#chartBaseline').value=String(baseline)
    $('#chartBaseline').onchange=()=>setBaseline(Number(val('chartBaseline')),'#chartBaseline')
    $('#flipPair').onclick=()=>setBaseline(variant,'#flipPair')
    all('[data-variant]').forEach(el=>el.onclick=()=>{variant=+el.dataset.variant;update()})
    update()
  }
  all('[data-study]').forEach(el=>el.onclick=()=>choose(el.dataset.study))
  $('#study').onchange=()=>choose(val('study'))
  $('#studySearch').oninput=filterStudies
  filterStudies()
  render()
  const chosen=$('[data-study="'+study.id+'"]')
  $('.studyList').scrollTop=Math.max(0,chosen.offsetTop-$('.studyList').offsetTop-60)
}

function measurements(q) {
  const shapes=[...new Set(cache.map(r=>r[0]))]
  main.innerHTML=`<div class="wrap page resultsPage">
    ${resultHeader('measurements','Single-layer MLX tests on Apple Silicon with synthetic inputs and random weights.','cache-checks','Cache CSV')}
    <div class="measurementGrid">
      <section class="panel plot">
        <div class="plotTop">
          <div class="chartTitle"><div><h2>Cache buffers</h2><p>512 input positions · one layer</p></div><span class="testCount">${cache.length} checks</span></div>
          ${select('shape','Attention geometry',shapes)}
        </div>
        <div id="cachePlot" aria-live="polite"></div>
        <div class="plotNotes"><p><strong>What changed</strong> The affine and TurboQuant buffers keep all 512 positions. The rotating cache evicts half the history. Its buffer covers 256 positions.</p>
        <div class="links">${link('checks','Raw measurements →')} ${out('https://github.com/dmoliveira/kv-cache-atlas/tree/main/checks','Reproduction scripts')}</div></div>
      </section>
      <section class="panel plot">
        <div class="plotTop">
          <div class="chartTitle"><div><h2>Attention layouts</h2><p>256 positions · one FP16 layer</p></div><span class="testCount">${layers.length} checks</span></div>
          <p class="testIntro">Each randomly initialized module processed a 255-token prompt and one decode step. The bars show bytes per token in this layer.</p>
        </div>
        <div class="macRows layouts">
        ${layers.map(r=>`<div><div class="row split">${out('https://huggingface.co/'+r[0]+'/tree/'+r[1],r[0].split('/')[1].replace(/-4bit(-mlx)?$/,''))}</div>${track(+r[5],Math.max(...layers.map(row=>+row[5])),count(r[5])+' B/token',14)}</div>`).join('')}
        </div>
        <div class="plotNotes"><p><strong>What changed</strong> DeepSeek-V2-Lite stored expanded keys and values. Kimi Linear kept a latent vector and positional data. Each checkpoint has its own geometry.</p>
        <div class="links"><a download href="data/layer-checks.csv">Layout CSV ↓</a>${link('checks','Tensor dimensions →')}</div></div>
      </section>
    </div>
    <div class="hint"><strong>What passed?</strong> All ${cache.length+layers.length} checks returned finite values with the expected shapes. They measure buffer layouts only. For peak memory during inference, see the ${link('results?study=peak','separate M1 Max study')}.</div>
  </div>`
  function draw(){
    const rows=cache.filter(r=>r[0]===val('shape'))
    const base=+rows.find(r=>r[1]==='FP16')[6]
    const [,,,kv,heads,width]=rows[0]
    $('#cachePlot').innerHTML=`<div class="macRows">${rows.map(r=>`<div>
      <div class="row split"><b>${safe(r[1])}</b><span>${+r[6]===base?'Baseline':(100*(1-r[6]/base)).toFixed(1)+'% less'}</span></div>
      ${track(+r[6],base,count(r[6])+' B',11)}</div>`).join('')}</div>
      <p class="shapeNote">${heads} query heads · ${kv} KV heads · width ${width}</p>`
    sync('measurements',{shape:val('shape')===shapes[0]?'':val('shape')})
  }
  restore(q,['shape'])
  $('#shape').onchange=draw
  draw()
}

function findings(q) {
  main.innerHTML=`<div class="wrap page resultsPage">
    ${resultHeader('findings','Search reported outcomes, limitations and study models across the entire timeline.','timeline','Timeline CSV')}
    <div class="filters panel">
      <div class="fields short">${search('Search findings, authors or models')}${select('family','Family',sorted(entries.map(e=>e.family)),'All families')}${select('kind','Entry type',sorted(entries.map(e=>e.kind)),'All entries')}</div>
      <div class="quick">${toggle('oldest','Oldest first')}${toggle('charted','With comparison charts')}${reset}</div>
    </div>${results}</div>`
  const ids=['search','family','kind','oldest','charted']
  const index=new Map(entries.map(e=>[e.id,listText.get(e.id)+norm([e.claim,e.impact,e.follow].join(' '))]))
  function hits(){
    const f=filterValues(ids)
    const list=entries.filter(e=>(!f.family||e.family===f.family)&&(!f.kind||e.kind===f.kind)
      &&(!f.charted||relatedStudies(e).length)&&match(index.get(e.id),f.search))
    return f.oldest?list:list.reverse()
  }
  const row=e=>`<article class="findingRow">
    <div class="label">${when(e.date)} · ${safe(e.family)} · ${safe(e.kind)}</div>
    <h2>${item(e)}</h2>
    <div><p><b>Reported outcome</b> ${safe(e.claim)}</p><p><b>Impact and limits</b> ${safe(e.impact)}</p></div>
    <p class="tested"><b>Study models</b> ${safe(e.seen)}</p>
    <div class="links">${out(e.links[0][1],e.links[0][0])} ${link('entry/'+e.id,'Full record →')} ${benchmarkLinks(e)}</div>
  </article>`
  runFilters('findings',q,ids,hits,row,'findings',12)
}
