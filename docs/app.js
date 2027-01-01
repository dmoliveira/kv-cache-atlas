'use strict'
const {entries, models, papers, groups, cache, layers, benchmarks, updated} = window.ATLAS
const byId = Object.fromEntries(entries.map(e => [e.id, e]))
const engines = {}
for (const e of entries) for (const [engine,status] of e.engines) {
  ;(engines[engine] ||= []).push({id:e.id,status})
}
const main = document.querySelector('main')
const home = main.innerHTML
const $ = selector => document.querySelector(selector)
const all = selector => [...document.querySelectorAll(selector)]
const safe = s => String(s ?? '').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const out = (href, name) => href ? `<a href="${safe(href)}" target="_blank" rel="noopener noreferrer">${safe(name)} <span aria-hidden="true">↗</span></a>` : ''
const link = (hash, name) => `<a href="#${safe(hash)}">${safe(name)}</a>`
const item = e => link('entry/'+e.id, e.name)
const pick = k => models[k] ? link('model/'+k, models[k].name) : 'No checkpoint proposed'
const timeline = (params,label) => link('timeline?'+new URLSearchParams(params), label)
const norm = t => String(t).normalize('NFKD').toLowerCase().replace(/[^a-z0-9]+/g,'')
const match = (s,q) => q.trim().split(/\s+/).every(word => s.includes(norm(word)))
const sorted = values => [...new Set(values)].sort((a,b)=>a.localeCompare(b))
const count = n => Number(n).toLocaleString('en-US')
const unit = x => x == null ? '—' : x.toFixed(2)+' GiB'
const mm = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')
const when = s => s ? `${s.slice(8,10)} ${mm[+s.slice(5,7)-1]} ${s.slice(0,4)}` : ''
const badge = s => {
  const kind = ['Upstream','Mac path','Within budget','Technique'].includes(s) ? 'yes'
    : ['External integration','MLX adaptation','Model support','Library'].includes(s) ? 'maybe'
    : ['GPU / cluster','Port needed','Training / weights','Experimental CPU','Over budget','Retired'].includes(s) ? 'warn' : ''
  return `<span class="badge ${kind}">${safe(s)}</span>`
}
const title = (k,h,d,extra='') => `<div class="pageTitle"><div class="eyebrow">${k}</div><h1>${h}</h1><p>${d}</p>${extra}</div>`
const search = (hint,id='search') => `<label class="search"><svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="6.6"/><path d="m15 15 6 6"/></svg><input id="${id}" type="search" aria-label="${hint}" placeholder="${hint}" autocomplete="off"></label>`
function select(id, label, opts, first='') {
  const choices = (first ? [['',first]] : []).concat(opts.map(o=>typeof o==='string'?[o,o]:o))
  return `<label class="sel"><span>${label}</span><select id="${id}" aria-label="${label}">${choices.map(([v,n])=>`<option value="${safe(v)}">${safe(n)}</option>`).join('')}</select></label>`
}
const on = (ids,handler) => ids.forEach(id => $('#'+id).addEventListener('input',handler))
const val = id => $('#'+id).value
const caption = (s,n) => `<div class="eyebrow">${s}</div><h2>${n}</h2>`
const fold = (label,text) => `<details class="fold"><summary>${label}</summary><div>${text}</div></details>`
const number = n => String(n).padStart(3,'0')
const noMatch = '<div class="empty">No matches. Clear a filter or try a shorter search.</div>'
const reset = '<button class="button" id="reset">Reset</button>'
const stats = (hits,unit) => `<output aria-live="polite"><b>${count(hits)}</b> ${hits===1?unit.replace(/ies$/,'y').replace(/s$/,''):unit}</output>`
const toggle = (id,text) => `<label class="toggle"><input type="checkbox" id="${id}">${text}</label>`
const methodNames = ['tq','last','bits']
const listText = new Map(entries.map(e=>[e.id,norm([e.name,e.who,e.how,e.engine,e.arxiv,e.id,e.family,e.seen,e.tool,e.test,e.engines.flat().join(' '),e.links.map(p=>p[1]).join(' ')].join(' '))]))
const cards = [
  ['timeline','Browse the timeline',`Start in 2017 and follow ${entries.length} entries in KV cache research.`],
  ['engines','Explore the inference matrix','Check native support, model requirements, forks, adaptations and potential ports.'],
  ['models','Choose a model','Match a research question with a checkpoint and estimate a realistic memory budget.'],
  ['papers','Search the literature','Search titles and authors across the broader paper index.'],
  ['lab','Calculate cache size','Explore how context length, precision and concurrency change the memory cost.'],
  ['test','Plan a technique test','Open pinned models, check implementation evidence and pick a first experiment for your Mac.']
]
function homePage() {
  main.innerHTML = home+`<section class="wrap divider"><div class="heading"><div>${caption('Research activity','Where the field has grown')}</div>${timeline({kind:'Technique'},'View all techniques →')}</div>
  <div class="history"><div><h3>${entries.filter(e=>e.kind==='Technique').length} techniques, <br>one timeline.</h3><p>Follow the move from reusing past attention states to sharing, pruning and encoding them. Select a year to see the records behind each bar.</p>
  <div class="keys"><span>Techniques</span><span>Other milestones</span></div></div><div class="histogram">
  ${Array.from({length:10},(_,i)=>{
    const y=i+2017, data=entries.filter(e=>e.date.startsWith(y)), n=data.filter(e=>e.kind==='Technique').length
    return `<a ${data.length?'href="#timeline?year='+y+'"':''} aria-label="${y}, ${n} techniques in ${data.length} entries" title="${y} · ${n} techniques and ${data.length-n} other entries"><b>${data.length}</b><div style="height:${data.length*1.87}px"><i style="height:${n*1.87}px"></i></div><span>${y}</span></a>`
  }).join('')}</div></div><p class="muted">Bars count selected entries in this guide. Research coverage varies by year.</p></section>
  <section class="wrap divider"><div class="heading"><div>${caption('Explore','Find your starting point')}</div></div><div class="trio">
  ${cards.map(([id,name,blurb],i)=>`<a class="tile" href="#${id}"><div class="row split"><span class="label">0${i+1}</span><span>↗</span></div><h3>${name}</h3><p>${blurb}</p></a>`).join('')}</div></section>`
}
// Hash parameters make the filtered views shareable, including in an offline copy.
function sync(route,filters){
  const q=new URLSearchParams(Object.entries(filters).filter(([,v])=>v))
  history.replaceState(null,'','#'+route+(q.size?'?'+q:''))
}
function restore(query,ids) {
  for(const id of ids) {
    const v=query.get(id),el=$('#'+id)
    if(v===null)continue
    if(el.type==='checkbox')el.checked=v==='1'
    else if(!el.options||[...el.options].some(o=>o.value===v))el.value=v
  }
}
function filterValues(ids) {
  return Object.fromEntries(ids.map(id=>[id,$('#'+id).type==='checkbox'?($('#'+id).checked?'1':''):val(id)]))
}
function pagination(hitCount,page,per=20){
  const total=Math.ceil(hitCount/per)
  return total<2?'':`<div class="pager"><button class="button" data-page="${page-1}" ${page===1?'disabled':''}>← Previous</button><span>${page} / ${total}</span><button class="button" data-page="${page+1}" ${page>=total?'disabled':''}>Next →</button></div>`
}
function renderList(list, draw, page, update, per=20){
  page=Math.max(1, Math.min(Number.isInteger(page)?page:1, Math.ceil(list.length/per)))
  $('#results').innerHTML=(list.length?`<div class="listing">${list.slice((page-1)*per,page*per).map(draw).join('')}</div>`:noMatch)+pagination(list.length,page,per)
  all('[data-page]').forEach(b=>b.onclick=()=>{update(+b.dataset.page);$('#resultbar').scrollIntoView({block:'start'})})
  return page
}
function runFilters(route,query,ids,getHits,row,description,per=20) {
  function update(page=1){
    const hits=getHits()
    $('#resultbar').innerHTML=stats(hits.length,description)+'<span>'+count(Math.min(per,hits.length))+' per page</span>'
    const current=renderList(hits,row,page,update,per)
    sync(route,{...filterValues(ids),page:current>1?current:''})
  }
  restore(query,ids)
  on(ids,()=>update())
  $('#reset').onclick=()=>{ids.forEach(id=>{const el=$('#'+id);if(el.options)el.selectedIndex=0;else if(el.type==='checkbox')el.checked=false;else el.value=''});update()}
  update(+query.get('page')||1)
}
const results='<div class="bar" id="resultbar"></div><div id="results"></div>'
function timelineView(q){
  const opts=sorted(entries.map(e=>e.family)), engineNames=sorted(Object.keys(engines))
  const picks=Object.entries(models).filter(([k])=>entries.some(e=>e.pick===k)).map(([k,v])=>[k,v.name])
  main.innerHTML=`<div class="wrap page">
   ${title('01 / Timeline','A history of the KV cache','Trace 235 techniques and 73 milestones. Each record shows what changed, what the authors measured and where the method was implemented.')}
   <div class="pills">${timeline({essential:1},'24 essential reads')}${timeline({family:'Quantization'},'Quantization')}${timeline({family:'Token selection'},'Token selection')}${timeline({family:'Layer sharing'},'Layer sharing')}${link('compare','Compare any techniques ↗')}${link('engines','Inference matrix ↗')}</div>
   <div class="filters panel">
    <div class="fields">${search('Search entries, authors, models or paper IDs')}${select('kind','Entry type',sorted(entries.map(e=>e.kind)),'All entries')}${select('family','Family',opts,'All families')}${select('year','Year',sorted(entries.map(e=>e.date.slice(0,4))),'All years')}</div>
    <div class="fields second">${select('engine','Engine or library',engineNames,'All engines')}${select('status','Implementation',sorted(entries.flatMap(e=>[e.status,...e.engines.map(p=>p[1])])),'Any evidence')}${select('route','Mac route',sorted(entries.map(e=>e.route)),'All routes')}${select('model','Proposed first model',picks,'All test choices')}</div>
    <div class="quick">${toggle('essential','Essential reads')}${toggle('reverse','Newest first')}${reset}</div>
   </div>${results}</div>`
  const inputs=['search','kind','family','year','engine','status','route','model','essential','reverse']
  const selectedStatus=e=>val('engine')?e.engines.find(x=>x[0]===val('engine'))?.[1]:e.status
  function hits(){
    const f=filterValues(inputs)
    const exact=entries.some(e=>e.arxiv && e.arxiv===f.search.trim())
    const selected=entries.filter(e=>(!exact||e.arxiv===f.search.trim())&&(!f.kind||e.kind===f.kind)&&(!f.family||e.family===f.family)&&e.date.startsWith(f.year)
      &&(!f.engine||e.engines.some(x=>x[0]===f.engine))&&(!f.status||selectedStatus(e)===f.status)
      &&(!f.model||e.pick===f.model)&&(!f.route||e.route===f.route)&&(!f.essential||e.essential)&&match(listText.get(e.id),f.search))
    return f.reverse?selected.reverse():selected
  }
  const row=e=>`<a class="entry" href="#entry/${e.id}"><div class="date"><time>${when(e.date)}</time><small>${safe(e.event)}</small></div><div class="synopsis"><small>${safe(e.family)} · ${safe(e.kind)}</small><h3>${safe(e.name)}</h3><p>${safe(e.how)}</p></div><div>${badge(selectedStatus(e))}<small>${safe(val('engine')||e.engines.slice(0,2).map(x=>x[0]).join(' · '))}</small></div><b class="arrow">→</b></a>`
  runFilters('timeline',q,inputs,hits,row,'matched entries')
}
function detail(e) {
  if(!e)return missing()
  const block=(name,v)=>`<div class="detail"><h3>${name}</h3><p>${safe(v)}</p></div>`
  main.innerHTML=`<article class="wrap page"><div class="crumb">${link('timeline','Timeline')} / ${number(e.n)} · ${safe(e.kind)}</div>
  ${title(safe(e.family)+' &nbsp; / &nbsp; '+when(e.date)+' · '+safe(e.event),safe(e.name),safe(e.who))}
  ${e.kind==='Technique'?`<div class="pills">${link(kitURL(e),'Test plan & models →')}${link(compareURL(e),'Compare techniques →')}${link('engines?'+new URLSearchParams({search:e.name}),'Inference matrix →')}</div>`:''}
  ${benchmarkLinks(e)}
  <div class="layout"><div>
  <section class="panel chapter">${block('How it works',e.how)}${block('What the authors report',e.claim)}${block('Impact and limits',e.impact)}${block('What followed',e.follow)}</section>
  <section class="panel chapter"><h2>Implementation</h2><div class="listLinks">${e.engines.map(([name,status])=>`<div>${e.kind==='Technique'?link(kitURL(e,name),name+' →'):timeline({engine:name,status},name)} ${badge(status)}</div>`).join('')}</div><p>${safe(e.engine)}</p></section>
  <section class="panel chapter"><h2>Models &amp; experiments</h2>
  <dl>${[['Source models',safe(e.seen)],['Mac feasibility',badge(e.route)],['First choice',pick(e.pick)+' · '+safe(e.role)],['Second comparison',e.alt?pick(e.alt)+(e.altNote?' · '+safe(e.altNote):''):'No second choice selected'],['Implementation or dependency',safe(e.tool)],['Test or limitation',safe(e.test)]].map(([a,b])=>`<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl>
  ${out(e.requirement,'Route evidence')}</section>
  </div><aside><section class="panel chapter"><h3>Primary sources</h3><div class="references">${e.links.map(([l,u])=>out(u,l)).join('')}</div></section>
  ${e.related.length?`<section class="panel chapter"><h3>Related work</h3><div class="references">${e.related.map(k=>item(byId[k])).join('')}</div></section>`:''}
  <div class="pills">${methodNames.includes(e.id)?link('lab?case='+e.id,'Estimate cache size →'):timeline({family:e.family},'All in this family →')}</div></aside></div>
  <div class="bar end"><span>${e.n>1?link('entry/'+entries[e.n-2].id,'← Previous entry'):''}</span>${timeline({},'All entries')}<span>${e.n<entries.length?link('entry/'+entries[e.n].id,'Next entry →'):''}</span></div></article>`
}
function engineView(){
  const choices=Object.keys(engines).sort((a,b)=>engines[b].length-engines[a].length)
  const categories=[...projectNames.slice(0,-1),'Retired']
  main.innerHTML=`<div class="wrap page explore">${title('02 / Code','Engines & libraries','495 records across 60 projects, including milestones and proposals. Select a status for the underlying timeline records.')}${explorerNav('directory')}
  <div class="bar">${search('Find an engine or library')}<a href="data/engines.csv" download>Download engine map ↓</a></div><div id="engineGrid" class="trio"></div></div>`
  const draw=()=>$('#engineGrid').innerHTML=choices.filter(k=>match(norm(k),val('search'))).map(name=>{
    const list=engines[name]
    return `<article class="panel engine"><h3>${timeline({engine:name},name+' ↗')}</h3>${projects().includes(name)?link("engines?"+new URLSearchParams({engine:name}),"Inspect technique paths →"):""}<div class="listLinks">${categories.map(status=>{
      const n=list.filter(e=>e.status===status).length
      return n?`<a class="evidence" href="#timeline?${new URLSearchParams({engine:name,status})}">${badge(status)}<b>${n} →</b></a>`:''
    }).join('')}</div></article>`
  }).join('')||noMatch
  $('#search').oninput=draw;draw()
}
function paperView(q){
  main.innerHTML=`<div class="wrap page">${title('04 / Bibliography','Research papers','Search 1,192 records, including 273 with a detailed timeline entry. The broader index also includes title matches and reading-list leads. Inclusion is not an evaluation of quality.')}
  <div class="filters panel"><div class="fields short">${search('Title, author, ID or repository')}${select('year','Year',sorted(papers.map(p=>p[0].slice(0,4))),'All years')}${select('selection','Selection',sorted(papers.map(p=>p[5])),'All records')}</div>
  <div class="quick">${toggle('detailed','With timeline entry')}${toggle('withCode','With GitHub links')}${toggle('old','Oldest first')}${reset}</div></div>${results}</div>`
  const hits=()=>{
    const list=papers.filter(p=>p[0].startsWith(val('year'))&&(!val('selection')||p[5]===val('selection'))&&(!$('#detailed').checked||p[6])&&(!$('#withCode').checked||p[9].length)&&match(norm([p[1],p[2],p[3],p[7],...p[9],byId[p[6]]?.name].join(' ')),val('search')))
    list.sort((a,b)=>b[0].localeCompare(a[0]))
    return $('#old').checked?list.reverse():list
  }
  const evidence=urls=>{
    if(!urls.length)return ''
    const links=urls.map(url=>{
      const parts=new URL(url).pathname.split('/').slice(1)
      const repo=parts.slice(0,2).join('/')
      const detail=parts.length>2?' · '+parts[2]+' '+parts.at(-1).slice(0,48):''
      return out(url,repo+detail)
    })
    if(links.length===1)return `<div class="links paperCode">GitHub · ${links[0]}</div>`
    return `<details class="paperCode"><summary>GitHub · ${links.length} links</summary><div class="links">${links.join('')}</div></details>`
  }
  const draw=([d,id,t,w,url,why,key,aliases,source,urls])=>`<article class="paper"><div class="date">${when(d)}<small>${safe(source)} · ${safe(id)}</small></div><div><h3>${out(url,t)}</h3><p>${safe(w)}</p><div class="row">${key?link('entry/'+key,'Read timeline entry →'):badge(why)}</div>${evidence(urls)}</div></article>`
  runFilters('papers',q,['search','year','selection','detailed','withCode','old'],hits,draw,'papers')
}

const contexts=[2,4,8,16,32,64,128,256]
const sizes=contexts.map(n=>[String(n),n+'K tokens'])
const pickCounts=k=>entries.filter(e=>e.pick===k&&e.kind==='Technique').length
function modelView(q) {
  main.innerHTML=`<div class="wrap page">${title('03 / Checkpoints','Models & memory','Compare 86 checkpoint records against a memory budget. Totals include the selected weight files and the estimated 16-bit KV cache for one sequence. Activations, workspace and recurrent state cost extra.')}
  <div class="pills">${link('test','Find a model by technique →')}${link('seeds','Test three seeds →')}${link('tasks','RULER & LongBench →')}${link('long','8K–64K tests →')}${link('mac','1K–4K lookups →')}${link('checkpoints','Pinned reference files →')}${link('sources','Study families →')}${link('lab','Open the memory lab →')}${link('about','How estimates work')}</div>
  <div class="filters panel"><div class="fields">${search('Model, architecture or repository')}${select('ctx','Total context',sizes)}${select('budget','Budget',['8','12','16','24','32','40','48','64','96','128'].map(n=>[n,n+' GiB']))}${select('order','Order',['Suggested','Lowest total','Most techniques','Hub update'])}</div>
  <div class="quick">${toggle('fits','Fits this budget by estimate')}${toggle('primary','Proposed for a technique')}${reset}</div></div>
  <div class="bar key"><div class="keys"><span>Weight files</span><span>16-bit KV</span></div><span>1K = 1,024 positions, including generated output</span></div>${results}</div>`
  const ids=['search','ctx','budget','order','fits','primary']
  const calc=m=>{
    const n=+val('ctx'),kv=m.kv[contexts.indexOf(n)],limited=m.cap&&n*1024>m.cap
    return {kv,total:kv==null||m.weight==null?null:m.weight+kv,limited}
  }
  function hits(){
    const list=Object.entries(models).map(([k,m])=>({k,...m,...calc(m),n:pickCounts(k)})).filter(m=>
      match(norm([m.repo,m.name,m.layout,m.note].join(' ')),val('search'))&&(!$('#fits').checked||m.total!=null&&m.total<=+val('budget'))&&(!$('#primary').checked||m.n))
    if(val('order')==='Lowest total')list.sort((a,b)=>(a.total??Infinity)-(b.total??Infinity))
    if(val('order')==='Most techniques')list.sort((a,b)=>b.n-a.n)
    if(val('order')==='Hub update')list.sort((a,b)=>b.updated.localeCompare(a.updated))
    return list
  }
  const row=m=>{
    const budget=+val('budget')
    const signal=m.limited?'Beyond context':m.total==null?m.flag:m.total>budget?'Over budget':m.flag==='Estimate'?'Within budget':m.flag
    const bar=m.total==null?'':`<div class="meter"><i style="width:${m.weight/budget*100}%"></i><i style="width:${m.kv/budget*100}%"></i></div>`
    return `<a class="modelRow" href="#model/${m.k}"><div><h3>${safe(m.name)}</h3><small>${safe(m.layout)}</small></div><div><b>${unit(m.weight)}</b><small>Weights</small></div><div><b>${unit(m.kv)}</b><small>KV at ${val('ctx')}K</small></div><div><b>${unit(m.total)}</b>${bar}${badge(signal)}</div><span class="arrow">→</span></a>`
  }
  if(!q.has('ctx'))q.set('ctx','16')
  if(!q.has('budget'))q.set('budget','40')
  runFilters('models',q,ids,hits,row,'models')
  $('#reset').onclick=()=>renderModelsDefault()
}
function renderModelsDefault(){modelView(new URLSearchParams())}
function modelInfo(k) {
  const m=models[k]
  if(!m)return missing()
  const picks=entries.filter(e=>e.pick===k)
  const others=entries.filter(e=>e.alt===k)
  main.innerHTML=`<div class="wrap page"><div class="crumb">${link('models','Models')} / ${safe(m.repo.split('/')[0]||'Catalog')}</div>
  ${title('Model record · '+(m.updated?'Updated '+when(m.updated):'No verified Mac release'),safe(m.name),safe(m.note))}
  <div class="layout"><section class="chapter panel"><h2>Memory by context</h2>
  ${window.ATLAS.mac.some(r=>r.model===k)?`<div class="links">${['vl4','vl8'].includes(k)?link('seeds?model='+k,'Test three seeds →')+link('allocation?model='+k,'Compare KV precision →')+link('guides?model='+k,'Compare question sets →')+link('reuse?model='+k,'Compare shared caches →')+link('visibility?model='+k,'Inspect retained tokens →')+link('tasks?model='+k,'Compare six policies on long prompts →'):''}${link('mac?model='+k,'1K–4K cache tests →')}</div>`:''}
  <p>${safe(m.layout)} · ${m.cap?count(m.cap)+' positions in configuration or test cap':'Configuration limit unverified'}</p>
  ${table(['Context','16-bit KV','Weight files + KV'],contexts.map((n,i)=>[n+'K',unit(m.kv[i]),m.kv[i]!=null&&m.weight!=null?unit(m.kv[i]+m.weight):m.cap>0&&m.cap<1024*n?'Exceeds context':'Unmodeled']))}
  <p class="muted">One sequence. This calculation omits peak prefill allocations, draft models and other runtime state.</p></section>
  <aside><div class="panel chapter"><h3>Selected weights</h3><p><b>${unit(m.weight)}</b> · ${safe(m.file||'No verified size')}</p>
  <div class="references">${out(m.hub,'Model card')}${out(m.files,'Pinned files')}${out(m.config,'Model configuration')}</div>
  <p class="muted">${safe(m.rev)}</p></div>
  <div class="pills">${picks.length?timeline({model:k},'See all '+picks.length+' first choices →'):link('sources','Source models →')}</div></aside></div>
  ${picks.length?`<h2>First choice or control</h2><p>These are proposed comparisons. Open an entry for actual implementation requirements.</p><div class="pills">${picks.map(item).join('')}</div>`:''}
  ${others.length?`<h2>Follow-up comparisons</h2><div class="pills">${others.map(item).join('')}</div>`:''}</div>`
}
function sourceView(q){
  main.innerHTML=`<section class="wrap page">${title('03 / Models in the literature','Which studies used this model?','94 overlapping groups cover 234 of the 235 technique records and 59 additional entries. Models can be study subjects, controls or simulated layouts. Open a result for the exact context.')}
  <div class="pills">${link('models','Choose a model to test →')}${link('checkpoints','Browse reference files →')}${link('timeline?route=Mac+path','Native and documented Mac paths →')}</div>
  <div class="filters panel"><div class="fields short">${search('Search model families')}${toggle('only','Techniques only')}${reset}</div></div>${results}</section>`
  function hits(){
    const list=Object.entries(groups).filter(([g])=>match(norm(g),val('search'))).map(([name,ids])=>({name,ids:ids.filter(id=>!$('#only').checked||byId[id].kind==='Technique')}))
    return list.filter(g=>g.ids.length).sort((a,b)=>b.ids.length-a.ids.length)
  }
  function draw({name,ids}) {
    const n=ids.filter(k=>byId[k].kind==='Technique').length
    return `<details class="sourceGroup"><summary><h3>${safe(name)}</h3><span>${n} techniques · ${ids.length} entries</span></summary>
    ${ids.map(k=>{const e=byId[k];return `<div class="association"><time>${when(e.date)}</time>${item(e)}<span>${safe(e.seen)}</span>${out(e.links[0][1],'Source')}</div>`}).join('')}</details>`
  }
  runFilters('sources',q,['search','only'],hits,draw,'groups')
}
function table(head,body) {
  return `<div class="scroll"><table><thead><tr>${head.map(h=>'<th>'+h+'</th>').join('')}</tr></thead><tbody>${body.map(r=>'<tr>'+r.map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`
}
const cases={
  tq:{title:'TurboQuant · 104-byte slots',system:'32 full layers · 8 KV heads · 128 dimensions',label:'Quantized slots',ref:'tqv',description:'The vLLM implementation stores each 512-byte key and value pair in a 104-byte slot for this preset. The example assumes every layer is eligible. Page padding and layers kept in high precision increase actual use.',calc:(t,b)=>[t*b*256*512,t*b*256*104,0]},
  tq8:{title:'TurboQuant · 196-byte slots',system:'32 full layers · 8 KV heads · 128 dimensions',label:'Quantized slots',ref:'tqv',description:'This vLLM preset uses a larger 196-byte slot. The calculation assumes all layers use the same preset. Compression can change quality. Compare accuracy at each setting.',calc:(t,b)=>[t*b*256*512,t*b*256*196,0]},
  last:{title:'LastKV · Qwen4 history',system:'Qwen4-Preview · completed historical chunks only',label:'Shared history',ref:'lastq',description:'Ten global layers use 20 KiB per completed historical token. Sharing the final layer reduces that part to 2 KiB. The example excludes active and boundary chunks, linear state, weights and scratch allocations.',calc:(t,b)=>[20480*t*b,2048*t*b,0]},
  bits:{title:'KVBits · Qwen3-4B',system:'Qwen3-4B · four sink tokens + 128 recent tokens',label:'Encoded history',ref:'bits',description:'Older tokens use 2 KiB each, compared with 144 KiB for BF16. The first four tokens and 128 recent tokens stay exact. A single 453,828,691-byte folded codec is shared across the batch. At short contexts it can cost more than the cache it saves.',calc:(t,b)=>[147456*t*b,(Math.min(t,132)*147456+Math.max(0,t-132)*2048)*b,453828691]}
}
const mib=b=>(b/1048576).toLocaleString('en-US',{minimumFractionDigits:1,maximumFractionDigits:1})+' MiB'
function lab(q){
  main.innerHTML=`<section class="wrap page">${title('05 / Interactive calculator','Memory lab','Change the number of tokens and simultaneous sequences to see what each method stores. These calculations isolate different parts of memory. They exclude model weights and prefill peaks.')}
  <div class="labLayout">
    <div class="panel chapter knobs">
      ${select('case','Method',Object.entries(cases).map(([k,v])=>[k,v.title]))}
      ${select('tokens','Positions per sequence',[1024,2048,4096,8192,16384,32768,65536,131072,262144].map(n=>[n,count(n)]))}
      ${select('batch','Parallel sequences',['1','2','4','8','16','32'])}
      <button class="button" id="labReset">Reset example</button>
    </div>
    <div class="labResult" id="comparison" aria-live="polite"></div>
  </div><div class="panel chapter formula" id="basis"></div>
  <div class="pills">${link('models','Include weights by model →')}${link('compare','Compare the assumptions →')}${link('checks','Inspect the synthetic checks →')}</div></section>`
  function draw(){
    const c=cases[val('case')], t=+val('tokens'), b=+val('batch')
    const [before,compressed,extra]=c.calc(t,b), total=compressed+extra, peak=Math.max(before,total)
    const meter=(n,x,y=0)=>`<div class="readbar"><div><b>${n}</b><strong>${mib(x+y)}</strong></div><div class="scale"><i style="width:${100*x/peak}%"></i><i style="width:${100*y/peak}%"></i></div></div>`
    $('#comparison').innerHTML=`<div class="eyebrow">Baseline ÷ method</div><strong class="ratio">${(before/total).toFixed(2)}×</strong>
    <p>${mib(Math.abs(before-total))} ${before>=total?'less':'more'} for ${count(t*b)} positions</p>${meter('16-bit reference',before)}${meter(c.label+(extra?' + codec':''),compressed,extra)}
    ${extra?`<p class="legend">Encoded state ${mib(compressed)} · Codec ${mib(extra)}</p>`:''}`
    $('#basis').innerHTML=`<div class="eyebrow">Accounting boundary</div><h3>${c.system}</h3><p>${c.description}</p><div class="links">${item(byId[c.ref])} ${out(byId[c.ref].links[0][1],'Evidence')}</div>`
    sync('lab',filterValues(['case','tokens','batch']))
  }
  $('#tokens').value='32768'
  restore(q,['case','tokens','batch'])
  on(['case','tokens','batch'],draw)
  $('#labReset').onclick=()=>{restore(new URLSearchParams('case=tq&tokens=32768&batch=1'),['case','tokens','batch']);draw()}
  draw()
}
function compare(){
  main.innerHTML=`<section class="wrap page">${title('Side by side','Three storage strategies','A ratio describes only the memory being counted. These three approaches operate on different cache structures and have different hardware requirements.')}
  <div class="pills"><a href="#results">TurboQuant results →</a><a href="#results?study=lastkv">LastKV results →</a><a href="#results?study=kvbits">KVBits results →</a></div>
  <div class="trio">${methodNames.map((k,i)=>{
    const e=byId[k],c=cases[k]
    return `<article class="panel compare"><div class="pic ${['green','purple','orange'][i]}"><img src="assets/${['turboquant','lastkv','kvbits'][i]}.svg" alt=""></div>
    <div class="pad"><h2>${item(e)}</h2><h4>Storage unit</h4><p>${e.how}</p><h4>Published evaluation</h4><p>${safe(e.claim)}</p><h4>Model used in the calculator</h4><p>${c.system}</p><h4>Mac test</h4><p>${pick(e.pick)} · ${safe(e.route)}</p><p>${safe(e.test)}</p>
    <div class="links">${link('lab?case='+k,'Calculate →')}${k==='tq'?link('allocation','M5 Pro bit grid →')+link('seeds','Seed sensitivity →'):''}${out(e.links[0][1],'Source')}</div></div></article>`
  }).join('')}</div><div class="hint">The LastKV calculator uses Qwen4-Preview. The smaller 8B model is a separate architecture with a third-party mirror and a tentative CPU route. ${item(byId.lastq)} · ${item(byId.lastrlx)}</div></section>`
}

const datasets=[
  ['benchmarks','Published comparisons',String(benchmarks.flatMap(b=>b.sets).reduce((n,s)=>n+s.rows.length,0)),'Matched baselines, metric pairs, model settings, caveats and primary sources.'],
  ['extended','Output limits',String(window.ATLAS.extended.length),'32 and 128 tokens on the same six questions, plus dataset-specific replay.'],
  ['qa','Document questions',String(window.ATLAS.qa.length),'One row per generated answer with references, word overlap, exact match and cache bytes.'],
  ['live','Live numeric stops',String(window.ATLAS.live.length),'One row per pair of natural and early stops, with token counts, answers and timings.'],
  ['move','Move facts',String(window.ATLAS.move.length),'Same facts in three locations, with BF16 and two TurboQuant layouts on Qwen3-VL 4B and 8B.'],
  ['depth','Layer placement',String(window.ATLAS.depth.rows.length),'Uniform controls and six layer placements at two budgets on 48 lookups per checkpoint.'],
  ['depth-pairs','Matched layer comparisons','96','Compare uniform precision, complementary layers and the extra bit. Original and new documents stay separate.'],
  ['seeds','TurboQuant seeds on six tasks',String(window.ATLAS.seeds.rows.length),'Full BF16 and four K/V splits at three seeds, with raw responses and both limits for four-value retrieval.'],
  ['seed-lookups','TurboQuant seeds on 24 questions',String(window.ATLAS.seeds.lookups.length),'Reuses archived controls and question A from the task panel. Includes strict and numeric grades and row provenance.'],
  ['seed-pairs','Seed, precision and length comparisons','142','Matched full-credit gains and losses, tokens, turns and elapsed time, separated by model and panel.'],
  ['allocation','Keys, values and positions',String(window.ATLAS.allocation.rows.length),'Nine TurboQuant bit pairs, two full-length controls and six position selections. Includes 120 repeated controls.'],
  ['attention','Attention error',String(window.ATLAS.allocation.checks.length),'Single-token replay of fixed queries from BF16 runs, broken down by layer, question and codec.'],
  ['allocation-pairs','Matched changes and cost','72','Gains, losses, uncached tokens and elapsed time for the same 24 prompts per comparison.'],
  ['guides','Known and held-out questions',String(window.ATLAS.reuse.rows.length+window.ATLAS.reuse.subsets.length),'All 16 question sets, including the original shared documents and controls. Filter by guide keys, requested question and role.'],
  ['reuse','Shared documents',String(window.ATLAS.reuse.rows.length),'Four questions per document, both selection budgets, all ordered pairs, quantized controls and first-number grades.'],
  ['visibility','Question visibility',String(window.ATLAS.visibility.rows.length),'Probe and answer timings, grades, target spans, head counts and position histograms.'],
  ['task-runs','RULER and LongBench samples',String(window.ATLAS.transfer.rows.length+window.ATLAS.transfer.retest.length),'Six cache policies on two checkpoints. Includes answers, partial credit, stop reasons, memory and timings.'],
  ['long-summary','8K–64K cache comparison',String(window.ATLAS.long.pairs.length),'Active KV, prefill, conversion, three decode trials, warm first token and paired scores.'],
  ['long-cases','Matched 1K and long answers',String(window.ATLAS.long.pairs.length*9),'Questions, reference answers, generated text, stop reasons and timings for both lengths.'],
  ['mac','M5 Pro benchmarks',String(window.ATLAS.mac.length),'Text lookups with five cache policies, timings, memory, four logits and pinned weights.'],
  ['timeline','Dated research entries',String(entries.length),'Researchers, mechanisms, reported claims, limitations and source links.'],
  ['experiments','Per-entry test matrix',String(entries.length),'Reference models, proposed checkpoints, tools and blockers.'],
  ['models','Checkpoint inventory',String(Object.keys(models).length),'Pinned revisions, file sizes and estimates for eight context lengths.'],
  ['source-models','Source models',String(Object.values(groups).flat().length),'Overlapping links between model groups and studies.'],
  ['matrix','Technique matrix',String(entries.filter(e=>e.kind==='Technique').length),'One row per technique, 49 project columns, pinned models and test plans.'],
  ['engines','Project evidence',String(entries.reduce((n,e)=>n+e.engines.length,0)),'429 project assessments for techniques, plus 66 milestone records. Includes open gaps and proposals.'],
  ['targets','Additional model links',String(Object.values(window.ATLAS.targets).flat().length),'Pinned study families, codecs, checkpoints and architecture examples across 234 techniques.'],
  ['github','GitHub links',String(githubCount),'Repositories, commits, pull requests and documentation.'],
  ['papers','Research index',count(papers.length),'Dates, authors, identifiers, discovery context and links.'],
  ['cache-checks','Synthetic cache checks','15','Single-layer buffer sizes for five modes and three geometries.'],
  ['layer-checks','Attention layer checks','5','Observed layouts with random model weights.']
]
function about(downloads=false) {
  const detail=`<div class="narrow prose"><section class="chapter panel"><h2>How to read the evidence</h2>
  <p>Each generated token can reuse keys and values computed for earlier tokens. This cache saves computation, but its size and the amount read on each step can grow with the context. The atlas separates stored bytes, memory traffic, peak memory, first-token time and decode throughput.</p>
  <h3>What makes the timeline?</h3><p>The 308 entries cover influential designs, follow-ups, counterexamples, model releases and implementation milestones. Dates use the event shown, such as an arXiv first submission, release or merge. Claims can draw on a later revision. An entry date can precede adoption by a specific engine.</p>
  <p>The paper index includes 1,184 arXiv records and three other sources. Title matches are discovery leads. The timeline has a smaller, curated set of detailed reviews. The 24 essential reads are editorial selections. Counts describe this snapshot.</p>
  <h3>Which code actually runs?</h3><p>Upstream denotes evidence in the project's own implementation. External integration covers a fork, plugin or overlay. A research repository demonstrates a separate implementation. The engine index assigns a status per project, since the same method may have different support in different engines. Check the linked revision against your runtime before planning a benchmark.</p>
  <h3>How to use the <a href="#engines">inference matrix</a></h3><p>The matrix covers techniques only. The project directory also includes dated milestones. A reviewed pairing may document a related feature, a proposal or a possible implementation approach. The implementation filter shows project, model, library, external and adaptation paths. Research prototypes have their own filter. Reported experiments need independent implementation evidence before they count as a code path. No evidence is a gap in the review. A port idea is an editorial suggestion based on a cited interface and the missing work is listed in the test plan.</p>
  <p>The <a href="#gaps">source gaps</a> view separates records without verified public code from records without a named runtime. A link can also point to a related feature or a successor. Engine and checkpoint references were reviewed on 1 January 2027 UTC. Model files use pinned revisions where available. A publicly visible model card can still require access approval. For <a href="#gaps?gap=familyonly">141 techniques</a>, the only reference links are family examples. The precise historical weights still need verification.</p>
  <h3>Study models and suggested tests</h3><p>The <a href="#checkpoints">reference files</a> link pinned revisions to their purpose. The source model index records representative families, including controls and simulated layouts. The papers or model cards determine exact versions. The original base for ${item(byId.depthweave)} was unresolved. A suggested model is a candidate for replication, adaptation or an explicitly labeled control.</p>
  <p>Of 235 techniques, eight have a documented Mac path, 31 have an MLX adaptation and one has a tentative CPU path. Eight have a local control only. The other 187 need a port, trained weights or specialized infrastructure. The 31 adaptations include 30 matches in ${out('https://github.com/rajveer43/VeloxQuant-MLX','VeloxQuant-MLX')} and one ${out('https://github.com/ml-explore/mlx-swift-lm/pull/329','Swift KVarN-inspired implementation')}. Their algorithms can differ from the papers. The <a href="#test/commvq?engine=VeloxQuant-MLX">standalone CommVQ quantizer</a> still needs cache integration.</p>
  <h3>How much memory should I plan for?</h3><p>For each ordinary attention layer, multiply <b>2 buffers × 2 bytes × KV heads × head width × retained tokens</b>. Sum across layers with unique caches. Cap local windows and calculate global heads independently. The Gemma estimates count two buffers even when an implementation can share them. The Kimi and DeepSeek estimates follow the MLX layouts in the ${link('checks','synthetic checks')}.</p>
  <p>The model table adds selected weight-file sizes to the 16-bit KV estimate. Its default 40 GiB budget leaves 24 GiB on a 64 GiB machine for the OS, apps and runtime. This is a planning assumption. Actual peaks vary with prefill, batching, temporary allocations, recurrent state and vision inputs. Unknown sizes stay unmodeled.</p>
  <p>Checkpoint selection draws on the public ${out('https://github.com/dmoliveira/local-ai-model-catalog','Mac AI Model Atlas')} and pinned Hugging Face revisions. The 86 records include alternative formats, controls and options that exceed the default budget.</p>
  <h3>How to read the <a href="#results">benchmark charts</a></h3><p>Each chart pairs two measures from one paper or project report. Each setting starts with the first row as its baseline. Select another baseline to compare any two rows in the same test. Relative changes divide the difference by the baseline. Accuracy and percentage scores use percentage points, while other scores and perplexity use absolute differences. Every bar starts at zero and runs to the largest value in its column, or 100 for percentages. The question visibility audit uses a fixed 36-cell scale. A change of setup resets the scales. Small differences can reflect rounding or trial variation.</p>
  <p>The <a href="#findings">findings index</a> also covers milestones with qualitative evidence. The <a href="#mac">M5 Pro benchmark</a> replays 20 question tokens on five cache policies after a shared prefill. It measures constrained retrieval at three depths. The <a href="#long">8K–64K sweep</a> uses one Llama GGUF on llama.cpp and MLX. It times fixed token replays separately from greedy generation and pairs each task with a 1K control. The separate <a href="#measurements">layer checks</a> use synthetic tensors. They cannot establish speed or quality on a pretrained model.</p>
  <p>The <a href="#depth">layer placement experiment</a> assigns four bits to keys in 18 out of 36 layers. It chooses a layout on three documents and tests the choice on three others. The 1,536 generations include 192 fresh repeats of earlier controls. The timing fields record a busy Mac and cannot support speed comparisons.</p>
  <p>The <a href="#seeds">three-seed experiment</a> asks how often a change to the quantizer signs changes an answer. Its 804 generations cover two checkpoints, with 468 answers on six tasks and 336 additional lookups. The <a href="#seeds?panel=lookups">24-question panel</a> reuses 240 archived answers and 48 of the task answers. The panels overlap on three questions per model. Keep their scores separate.</p>
  <p>The <a href="#allocation">bit allocation experiment</a> crosses 2–4 bits for keys and values on 24 prompts per model. It also tests individual positions and 16-token blocks using four known and four held-out questions per document. The 816 generations include 120 checks against earlier outputs. Separate replays compare attention outputs on fixed inputs. These checks share documents and cover one quantizer seed.</p>
  <p>The <a href="#guides">question sets experiment</a> adds all six pairs and four triples, with every possible requested key. It scores questions used in the ranking separately from held-out questions. Its storage comparison counts one shared prefix or the sum of four dedicated prefixes. Both require advance knowledge of all four requests.</p>
  <p>The <a href="#reuse">shared-document experiment</a> ranks the same document using each of four questions and serves each question from every retained cache. It also tests one pool of four known questions, a document-only rule and two 4-bit encodings. Each answer starts from a clean branch. No earlier answer becomes part of its context.</p>
  <p>The <a href="#visibility">question visibility experiment</a> runs three observation windows at two retention budgets. Compare answers to the same question and inspect which token positions survived. Each selection starts with the full document in memory.</p>
  <p>The <a href="#tasks">task comparison</a> samples four RULER tasks and two from LongBench. Each uses three examples on each checkpoint. Separate full credit from partial credit and 32-token caps. Changing the cache after a shared prefill measures retained state and answer behavior. It leaves the original prefill cost in place.</p>
  <h3>How to compare fairly</h3><p>Fix the model revision, weights, tokenizer, engine, prompt, output budget and sampling. Measure a full-cache run first. Test at 4K, 16K and 32K where supported. Pair early, middle and late retrieval with reasoning and multi-turn workloads. Warm up, then repeat measurements. Report answer quality alongside actual cache bytes, peak memory, latency and generation rate.</p>
  </section></div>`
  main.innerHTML=`<div class="wrap page">${title('06 / Project',downloads?'Download the data':'About the atlas','Research through 31 December 2026 UTC. Project links reviewed on 1 January 2027 UTC. Read the primary sources for the authors’ exact conditions and trade-offs.')}
  <div class="pills">${downloads?link('about','Methodology'):link('downloads','Downloads')}${link('results','Benchmark results')}${link('gaps','Check missing references')}${link('checks','20 synthetic checks')}${out('https://github.com/dmoliveira/kv-cache-atlas/releases','Releases')}${out('https://github.com/dmoliveira/kv-cache-atlas/issues','Report a correction')}</div>
  ${downloads?'':detail}
  <section class="downloads"><h2>Public datasets</h2><p>Download CSV files individually or get the ${out('https://github.com/dmoliveira/kv-cache-atlas/releases/tag/v1.18.0','complete release')}. All fields use UTF-8.</p>
  <div class="trio">${datasets.map(([fn,title,n,note])=>`<a class="tile" download href="data/${fn}.csv"><div class="row split"><span class="label">CSV · ${n} rows</span><span>↓</span></div><h3>${title}</h3><p>${note}</p></a>`).join('')}</div></section></div>`
}
function checks(){
  main.innerHTML=`<div class="wrap page">${title('Synthetic experiments','What the checks measure','Twenty GPU checks passed on Apple Silicon using synthetic inputs and random parameters. A pass means the output had the expected shape and finite values. No pretrained model was loaded.')}
  <div class="pills"><a href="#measurements">Explore the charts →</a><a href="#results">Published comparisons →</a></div>
  <section class="chapter panel"><h2>Cache state · 512 positions</h2><p>One layer, four appends and one attention query. The rotating case keeps only 256 positions. Its savings include evicted history.</p>
  ${table(['Shape','Method','Heads Q / KV','Width','Buffer bytes','FP16 ÷ bytes'],cache.map(r=>[safe(r[0]),safe(r[1]),r[4]+' / '+r[3],r[5],count(+r[6]),Number(r[8]).toFixed(2)+'×']))}
  <p>For the Phi-4 geometry, the TurboQuant buffer occupied 675,840 bytes, compared with 2,621,440 bytes for FP16. These figures measure cache state in this implementation. They cannot establish end-to-end speed or accuracy.</p></section>
  <section class="chapter panel"><h2>Attention modules · 256 positions</h2><p>One randomly initialized FP16 module per configuration. Each processed a causal prefill of 255 positions and a single decode step.</p>
  ${table(['Configuration','Buffer dimensions','Bytes per token per layer'],layers.map(r=>[out('https://huggingface.co/'+r[0]+'/tree/'+r[1],r[0].split('/')[1]),safe(r[6]),count(+r[5])]))}
  <p>DeepSeek-V2-Lite expanded keys and values before storage in the tested MLX build. Kimi Linear kept a latent vector and positional information. The checkpoints differ, so this comparison only describes the layout.</p>
  <p>Environment · MLX 0.32.5, MLX-LM 0.32.3.dev8+g0d4d3d04f, MLX-VLM 0.8.1, oMLX 0.8.9.</p>
  <div class="links">${out('https://github.com/dmoliveira/kv-cache-atlas/tree/main/checks','Reproduction scripts')}${link('downloads','CSV files')}</div></section></div>`
}
function missing(){main.innerHTML='<div class="wrap page"><h1>Record not found</h1><p><a href="#timeline">Browse the timeline</a></p></div>'}
function openMenu(state) {
  $('#menu').setAttribute('aria-expanded',String(state))
  $('#menu').setAttribute('aria-label',state?'Close navigation':'Open navigation')
  $('#nav').classList.toggle('open',state)
}
function route(){
  const [routeName,query='']=location.hash.slice(1).split('?')
  const [view,key]=routeName.split('/')
  const q=new URLSearchParams(query)
  const section=({entry:'timeline',techniques:'timeline',model:'models',sources:'models',checkpoints:'models',depth:'results',move:'results',extended:'results',qa:'results',live:'results',seeds:'results',allocation:'results',guides:'results',reuse:'results',visibility:'results',tasks:'results',long:'results',mac:'results',findings:'results',measurements:'results',checks:'results',downloads:'about',compare:'engines',test:'engines',matrix:'engines',gaps:'engines',directory:'engines',featured:'engines'})[view]||view
  for(const a of all('#nav a')){
    const active=a.hash==='#'+section
    a.classList.toggle('current',active)
    if(active)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')
  }
  openMenu(false)
  switch(view){
    case '':case 'home':case 'main': homePage();break
    case 'timeline':timelineView(q);break
    case 'techniques':q.set('kind','Technique');timelineView(q);break
    case 'entry':detail(byId[key]);break
    case 'seeds':seedResults(q);break
    case 'extended':extendedResults(q);break
    case 'qa':qaResults(q);break
    case 'live':liveResults(q);break
    case 'move':moveResults(q);break
    case 'depth':depthResults(q);break
    case 'allocation':allocationResults(q);break
    case 'guides':guideResults(q);break
    case 'reuse':reuseResults(q);break
    case 'visibility':visibilityResults(q);break
    case 'tasks':taskResults(q);break
    case 'long':longResults(q);break
    case 'mac':macResults(q);break
    case 'checkpoints':checkpointView(q);break
    case 'models':modelView(q);break
    case 'model':modelInfo(key);break
    case 'engines':case 'matrix':matrixView(q);break
    case 'directory':engineView();break
    case 'test':testPlan(key,q);break
    case 'gaps':gapsView(q);break
    case 'sources':sourceView(q);break
    case 'papers':paperView(q);break
    case 'compare':compareTechniques(q);break
    case 'featured':compare();break
    case 'lab':lab(q);break
    case 'results':resultsView(q);break
    case 'measurements':measurements(q);break
    case 'findings':findings(q);break
    case 'checks':checks();break
    case 'about':case 'downloads':about(view==='downloads');break
    default:missing()
  }
  document.title=main.querySelector('h1')?.innerText==='KV Cache Atlas'?'KV Cache Atlas · A field guide to inference memory':(main.querySelector('h1')?.innerText||'Explore')+' · KV Cache Atlas'
  window.scrollTo(0,0)
  if(view)main.focus({preventScroll:true})
}
$('#menu').onclick=()=>openMenu(!$('#nav').classList.contains('open'))
document.addEventListener('keydown',e=>{if(e.key==='Escape')openMenu(false)})
document.addEventListener('click',e=>{
  const a=e.target.closest('a[href^="#"]')
  if(!a)return
  if(a.classList.contains('skip')){e.preventDefault();main.focus();return}
  if(a.hash===location.hash){e.preventDefault();route()}
})
window.addEventListener('hashchange',route)
route()
