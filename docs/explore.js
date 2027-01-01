'use strict'

// Project evidence and a checkpoint suggestion answer two separate questions.
const {paths, targets, githubCount}=window.ATLAS
const techniques=window.ATLAS.entries.filter(e=>e.kind==='Technique')
const projectSets={
  'Popular':['vLLM','SGLang','llama.cpp','MLX-LM','Transformers','TensorRT-LLM'],
  'Mac':['MLX-LM','MLX Swift LM','MLX-VLM','oMLX','VeloxQuant-MLX','Basalt','Metal'],
  'Research':['PyTorch','Transformers','Cold Compress','KVpress','Triton','G-KV','Tangram (vLLM fork)'],
  'Libraries':['KVpress','KVCache-Factory','Transformers','VeloxQuant-MLX','FlashAttention','OpenVINO']
}
const levels={
  'Upstream':['Native','native','The project ships a path for this technique. Check the build, hardware and scope.'],
  'Model support':['Model','model','A compatible model class or operator exists. The checkpoint determines the architecture.'],
  'Library':['Library','library','The named library provides the method through its own API.'],
  'External integration':['External','external','Requires a separate fork, overlay, plugin or integration.'],
  'Adaptation':['Adapted','adapted','An implementation changes part of the original method. Check what differs.'],
  'Research code':['Research','research','Experiment code or a reference runtime. Production integration remains unverified.'],
  'Reported experiment':['Reported','reported','The authors describe an experiment involving this project. We could not verify public code for this pairing or upstream support.'],
  'Related feature':['Related','related','A related component or variant exists. This does not establish the full method.'],
  'Unmerged proposal':['Unmerged','unmerged','The cited proposal did not merge. Other work may exist.'],
  'Port candidate':['Port idea','port','A possible experiment based on a documented hook. Compatibility and implementation remain unverified.'],
  'Unknown':['—','unknown','No reviewed evidence for this pairing. Support remains unknown.']
}
const projectNames=Object.keys(levels)
const levelOf=state=>projectNames.indexOf(state)
const implemented=state=>levelOf(state)>=0 && levelOf(state)<levelOf('Research code')
const hasImplementation=state=>implemented(state)||state==='Research code'
const pathFor=(e,p)=>paths[e.id]?.[p]
const pathsFor=e=>Object.entries(paths[e.id]||{}).sort((a,b)=>levelOf(a[1].status)-levelOf(b[1].status)||a[0].localeCompare(b[0]))
const routed=e=>pathsFor(e).some(([,r])=>hasImplementation(r.status))
const techniqueIds=new Set(techniques.map(e=>e.id))
const techOptions=()=>[...techniques].sort((a,b)=>a.name.localeCompare(b.name)).map(e=>[e.id,e.name])
const projects=()=>sorted(Object.values(paths).flatMap(Object.keys))
const kitURL=(e,engine='')=>'test/'+e.id+(engine?'?'+new URLSearchParams({engine}):'')
const compareURL=e=>'compare?a='+e.id
const techniqueSearch=e=>norm([e.name,e.id,e.family,e.seen,e.who,e.arxiv,e.tool,e.how,e.route,e.engines.flat().join(' '),models[e.pick].repo,models[e.alt]?.repo,...(targets[e.id]||[]).map(t=>t.repo)].join(' '))
const pathTag=state=>`<span class="level ${levels[state][1]}" title="${safe(levels[state][2])}">${levels[state][0]}</span>`
const projectTag=(e,p,r)=>`<a class="pairTag" href="#${safe(kitURL(e,p))}">${safe(p)} ${pathTag(r.status)}</a>`

function explorerNav(active){
  return `<div class="exploreNav" role="navigation" aria-label="Implementation tools">${[
    ['engines','Inference matrix'],['compare','Compare'],['test','Test plans'],['gaps','Source gaps'],['directory','All projects']
  ].map(([k,name])=>`<a ${active===k?'aria-current="page"':''} href="#${k}">${name}</a>`).join('')}</div>`
}

function levelGuide(){
  return `<details class="levelGuide"><summary>What do the labels mean?</summary>
  <div>${projectNames.map(name=>`<div>${pathTag(name)}<p>${levels[name][2]}</p></div>`).join('')}</div>
  <p>A project can expose more than one path. Each cell summarizes the cited one. An engine implementation and an available Mac checkpoint do not guarantee the combination runs. Links reviewed 1 January 2027 UTC.</p></details>`
}

function matrixView(q){
  const totals=Object.values(paths).flatMap(o=>Object.values(o))
  const sets=Object.keys(projectSets), allProjects=projects()
  main.innerHTML=`<section class="wrap page explore">
  <div class="exploreHeading"><div><h1>Inference matrix</h1><p>${techniques.length} techniques · ${allProjects.length} engines and libraries · ${totals.length} reviewed pairings</p></div>
  <a download class="button" href="data/matrix.csv">Matrix CSV ↓</a></div>
  ${explorerNav('engines')}
  <div class="matrixFilters panel" id="matrixFilters">
    <div class="fields">${search('Technique, model or project')}${select('engine','Focus on a project',allProjects,'Compare projects')}${select('evidence','Evidence',[['implemented','Implementation paths'],['explore','Port ideas & proposals'],['unmapped','No mapped path'],...projectNames.slice(0,-1)],'Any evidence')}${select('family','Technique family',sorted(techniques.map(e=>e.family)),'All families')}</div>
    <div class="quick"><button class="button matrixToggle" type="button" aria-expanded="false" aria-controls="engine evidence family mac">Filters</button><div class="preset">${sets.map(s=>`<button data-projects="${s}" type="button">${s}</button>`).join('')}</div>
      ${toggle('mac','Mac paths & adaptations')}${reset}</div>
  </div>
  <div class="matrixLegend"><div>${['Upstream','Model support','External integration','Adaptation','Port candidate'].map(pathTag).join('')}<span>— Unknown</span></div>${levelGuide()}</div>
  <div id="resultbar" class="bar"></div>
  <div id="matrix"></div>
  <p class="matrixFoot">Select a cell for evidence and requirements. “Port idea” means the required code still needs investigation. A dash means the atlas has no verified answer. <a href="data/engines.csv" download>Download project evidence ↓</a> · ${link('gaps','Review the gaps →')}</p>
  </section>`
  let preset=sets.includes(q.get('view'))?q.get('view'):sets[0]
  const ids=['search','engine','evidence','family','mac']
  restore(q,ids)
  function toggleFilters(open){
    $('.matrixFilters').classList.toggle('expanded',open)
    $('.matrixToggle').setAttribute('aria-expanded',String(open))
    $('.matrixToggle').textContent=open?'Hide filters':'Filters'
  }
  $('.matrixToggle').onclick=()=>toggleFilters(!$('.matrixFilters').classList.contains('expanded'))
  toggleFilters(ids.slice(1).some(id=>q.get(id)))
  const saved=new Map(techniques.map(e=>[e.id,techniqueSearch(e)]))
  const spotlight=['tq','last','bits','snap','tailkeep','kivi','kvquant','stream','h2o','paged','radix','gqa','mla','quest','dsa','cam','rkv','lazy','jolt','slim','melt','pageevict']
  const order=e=>spotlight.includes(e.id)?spotlight.indexOf(e.id):1000-e.n
  function draw(page=1){
    const f=filterValues(ids)
    const cols=f.engine?[f.engine]:projectSets[preset]
    const accepts=state=>f.evidence==='implemented'?implemented(state):f.evidence==='explore'?['Port candidate','Unmerged proposal'].includes(state):state===f.evidence
    const mac=['Mac path','MLX adaptation','Experimental CPU']
    let list=techniques.filter(e=>{
      if(!match(saved.get(e.id),f.search)||f.family&&e.family!==f.family||f.mac&&!mac.includes(e.route))return false
      const states=cols.map(p=>pathFor(e,p)?.status)
      if(f.evidence==='unmapped')return states.every(s=>!s)
      if(f.evidence)return states.some(accepts)
      return !f.engine||states[0]
    })
    list.sort((a,b)=>{
      if(f.engine)return levelOf(pathFor(a,f.engine)?.status)-levelOf(pathFor(b,f.engine)?.status)||order(a)-order(b)
      const visible=e=>cols.some(p=>pathFor(e,p))
      return Number(visible(b))-Number(visible(a))||order(a)-order(b)
    })
    const per=16
    page=Math.min(Number.isInteger(page)&&page>0?page:1,Math.max(1,Math.ceil(list.length/per)))
    all('[data-projects]').forEach(b=>b.setAttribute('aria-pressed',String(!f.engine&&b.dataset.projects===preset)))
    $('#resultbar').innerHTML=stats(list.length,'techniques')+`<span>${f.engine?'Selected project · '+safe(f.engine):'Evidence filters match the visible columns. Mac plans are separate.'}</span>`
    const cell=(e,p)=>{
      const r=pathFor(e,p)
      const s=r?.status||'Unknown'
      const badgeLink=`<a class="cellLink" aria-label="${safe(e.name+' in '+p+' · '+s)}" href="#${safe(kitURL(e,p))}">${pathTag(s)}</a>`
      return `<td data-label="${safe(p)}">${badgeLink}</td>${f.engine?`<td class="evidenceText">${r?safe(r.note)+' '+out(r.source,'Source'):'No reviewed evidence for this pair. Check other projects for a test route.'}</td>`:''}`
    }
    $('#matrix').innerHTML=list.length?`<div class="panel tableWrap"><table class="engineMatrix ${f.engine?'singleProject':''}" aria-label="Technique support by project"><thead><tr><th scope="col">Technique</th>
      ${cols.map(p=>`<th scope="col"><button data-focus="${safe(p)}" title="Focus on ${safe(p)}">${safe(p)}</button></th>`).join('')}${f.engine?'<th scope="col">Where to test</th>':''}<th scope="col">Mac test plan</th>
      </tr></thead><tbody>${list.slice((page-1)*per,page*per).map(e=>`<tr><th scope="row"><a href="#test/${e.id}">${safe(e.name)}</a><small>${safe(e.family)}</small></th>
      ${cols.map(p=>cell(e,p)).join('')}<td class="matrixTest"><a href="#${safe(kitURL(e,f.engine))}">${safe(e.route)} →</a><small>${safe(models[e.pick].name)}</small></td></tr>`).join('')}</tbody></table></div>${pagination(list.length,page,per)}`:noMatch
    all('[data-focus]').forEach(b=>b.onclick=()=>{$('#engine').value=b.dataset.focus;draw()})
    all('[data-page]').forEach(b=>b.onclick=()=>{draw(+b.dataset.page);$('#resultbar').scrollIntoView({block:'start'})})
    sync('engines',{...f,view:preset===sets[0]?'':preset,page:page>1?page:''})
  }
  all('[data-projects]').forEach(b=>b.onclick=()=>{preset=b.dataset.projects;$('#engine').value='';draw()})
  on(ids,()=>draw())
  $('#reset').onclick=()=>matrixView(new URLSearchParams())
  draw(+q.get('page'))
}

// The initial Mac budget leaves space for the runtime and other applications.
function modelCost(key,ctx,budget){
  const m=models[key], kv=m.kv[contexts.indexOf(ctx)]
  const total=kv==null||m.weight==null?null:m.weight+kv
  const cap=m.cap&&ctx*1024>m.cap
  const verdict=cap?'Beyond context':total==null?'Size unknown':total>budget?'Over budget':'Within budget'
  return {m,kv,total,verdict}
}
function planModel(key,role,ctx,budget,extra=false){
  const {m,kv,total,verdict}=modelCost(key,ctx,budget)
  const flag=m.flag!=='Estimate'&&m.flag!==verdict?badge(m.flag):''
  return `<div class="planModel">
    <div class="row split"><span class="label">${safe(role)}</span>${verdict==='Within budget'?'<span class="badge maybe">Fits estimate</span>':badge(verdict)}</div>
    <h3>${pick(key)}</h3>
    <div class="modelBytes">${total===null?'Unmodeled':unit(total)}<span> at ${ctx}K</span></div>
    ${total!==null?`<div class="meter" aria-hidden="true"><i style="width:${100*m.weight/Math.max(total,budget)}%"></i><i style="width:${100*kv/Math.max(total,budget)}%"></i></div>`:''}
    <p>Weights ${unit(m.weight)} · 16-bit KV ${unit(kv)}</p>
    ${extra?`<p>${safe(m.note)}</p>`:''}
    <div class="links">${out(m.files,'Pinned files')}${out(m.hub,'Model card')}${flag}</div>
  </div>`
}
function budgetControls(){
  return `<div class="budgetPick">${select('ctx','Context',sizes)}${select('budget','Budget',[24,32,40,48,64].map(n=>[n,n+' GiB']))}</div>`
}
function restoreBudget(q){
  $('#ctx').value='16'
  $('#budget').value='40'
  restore(q,['ctx','budget'])
}
function budgetHint(){
  return `<p class="contextHint">Estimates include weights and one 16-bit cache. Allow extra memory for prefill, runtime state and macOS. The 40 GiB default leaves 24 GiB on a 64 GiB Mac. ${link('about','Method →')}</p>`
}
function assetLinks(e){
  const repo=e.github.find(u=>/^https:\/\/github\.com\/[^/]+\/[^/]+\/?$/.test(u))||e.github[0]
  return `<div class="links">${out(e.primary,'Primary source')}${repo&&repo!==e.primary?out(repo,e.status==='Paper only'?'Related GitHub link':'GitHub'):''}${itemRecord(e)}</div>`
}
function itemRecord(e){return link('entry/'+e.id,'Full record →')}
function focusedPath(e,project,r){
  return `<div class="proof">
    <div class="row">${link('engines?'+new URLSearchParams({engine:project}),project)}${pathTag(r?.status||'Unknown')}</div>
    <p>${r?safe(r.note):'No reviewed path for this combination. A model that loads in this runtime provides no evidence that the method is present.'}</p>
    ${r?`<div class="links">${out(r.source,'Evidence')}${out(r.extra,'Second source')}<small>Reviewed ${when(r.reviewed)}</small></div>`:''}
  </div>`
}
function testPlan(key,q){
  if(key&&!techniqueIds.has(key))return missing()
  const e=byId[key||'tq']
  const pairs=pathsFor(e)
  const project=q.has('engine')?projects().find(p=>p===q.get('engine')):null
  const active=project?pathFor(e,project):null
  const others=pairs.filter(([p])=>p!==project)
  const positive=others.filter(([,r])=>hasImplementation(r.status))
  const gaps=others.filter(([,r])=>!hasImplementation(r.status))
  const assets=targets[e.id]||[]
  const planTitle=`<div class="exploreHeading"><div><h1>Test plans</h1><p>Choose a technique to check the code, model requirements and first experiment.</p></div>${select('technique','Technique',techOptions())}</div>`
  const pathList=(data,label)=>data.length?`<h3 class="pathTitle">${label}</h3>${data.map(([p,r])=>focusedPath(e,p,r)).join('')}`:''
  main.innerHTML=`<div class="wrap page explore">
    ${planTitle}${explorerNav('test')}
    <section class="planHeadline">
      <div><div class="label">${safe(e.family)} · ${when(e.date)}</div><h2>${safe(e.name)}</h2><p>${safe(e.how)}</p></div>
      <a class="button" href="#${compareURL(e)}">Compare with another →</a>
    </section>
    ${project?`<section class="panel focusEvidence ${!active||!hasImplementation(active.status)?'unconfirmed':''}"><div class="label">Selected project</div>${focusedPath(e,project,active)}</section>`:''}
    <div class="planGrid"><div>
      <section class="panel planPanel">
        <div class="row split"><h2>Mac experiment</h2>${badge(e.route)}</div>
        ${localTaskLink(e.id)?'<div class="links">'+localTaskLink(e.id)+'</div>':''}
        <h3>${safe(e.tool)}</h3><p>${safe(e.test)}</p>
        ${e.requirement?`<div class="links">${out(e.requirement,'Check the requirements')}</div>`:''}
        <div class="capacity">
          <div class="row split"><h3>Candidate checkpoints</h3>${budgetControls()}</div>
          <div id="planCosts" aria-live="polite"></div>${budgetHint()}
        </div>
      </section>
      <section class="panel planPanel">
        <h2>Study models and reference files</h2><p>${safe(e.seen)}</p>
        ${assets.length?`<p>A family match can differ from the exact checkpoint used in the study. Check access, variant and runtime requirements.</p>
        ${assets.map(t=>`<div class="target"><div class="row split">${badge(t.role)}${t.access==='Gated'?badge('Gated'):''}</div><h3>${out(t.files,t.repo)}</h3><p>${safe(t.note)} ${out(t.source,'Evidence')}</p></div>`).join('')}`:'<p>The exact study checkpoint has no separate file link in this guide. Check the source before substituting a local model.</p>'}
        ${assetLinks(e)}<div class="links">${assets.length?link('checkpoints?tech='+e.id,'Which studies share these models? →'):link('gaps?gap=files','See missing references →')}</div>
      </section>
    </div><div>
      <section class="panel planPanel">
        <h2>Where to test</h2>
        ${!routed(e)?`<p>No named implementation is mapped here. ${safe(e.engine)}</p>${assetLinks(e)}`:''}
        ${pathList(positive,project?'Other project paths':'Implementation evidence')}
        ${pathList(gaps,'Related work and open gaps')}
        ${pairs.length===1&&project===pairs[0][0]?'<p>The selected project is the only reviewed path in this guide.</p>':''}
        <div class="links">${link('engines?'+new URLSearchParams({search:e.name}),'Open matrix →')}</div>
      </section>
      <section class="panel planPanel">
        <h2>What to measure</h2><p>Run the baseline first. Keep the checkpoint, tokenizer, prompts and generation settings fixed. Record task quality, peak memory, stored KV bytes, time to first token and decode rate.</p>
        <h3>Reported outcome</h3><p>${safe(e.claim)}</p><h3>Limitations</h3><p>${safe(e.impact)}</p>
        ${benchmarkLinks(e,false)}${assetLinks(e)}
      </section>
    </div></div>
    ${levelGuide()}
  </div>`
  $('#technique').value=e.id
  $('#technique').onchange=()=>{location.hash='test/'+val('technique')+'?'+new URLSearchParams({ctx:val('ctx'),budget:val('budget')})}
  function update(){
    const ctx=+val('ctx'),budget=+val('budget')
    $('#planCosts').innerHTML=planModel(e.pick,e.role,ctx,budget,true)+(e.alt?planModel(e.alt,'Follow-up or contrast',ctx,budget,true)+(e.altNote?`<p>${safe(e.altNote)}</p>`:''):'<p>No second checkpoint selected for this experiment.</p>')
    sync('test/'+e.id,{engine:project,ctx:ctx===16?'':ctx,budget:budget===40?'':budget})
  }
  restoreBudget(q)
  on(['ctx','budget'],update)
  update()
}

function compareTechniques(q){
  const slots=['a','b','c'],options=techOptions()
  const presetIds=['tq','last','bits']
  const defaults=[]
  for(const slot of slots){
    const candidate=q.get(slot)
    defaults.push(slot==='c'&&candidate==='none'?'none':
      techniqueIds.has(candidate)&&!defaults.includes(candidate)?candidate:presetIds.find(id=>!defaults.includes(id)))
  }
  const samples=[
    ['Storage','tq','last','bits'],['Eviction','h2o','snap','stream'],['Low bits','tq','kivi','kvquant'],
    ['Serving','paged','radix','blend'],['Head sharing','mqa','gqa','mla']
  ]
  main.innerHTML=`<div class="wrap page explore">
    <div class="exploreHeading"><div><h1>Compare techniques</h1><p>Compare two or three approaches. Each reported outcome has its own baseline.</p></div>${budgetControls()}</div>
    ${explorerNav('compare')}
    <div class="sampleLinks">${samples.map(([name,a,b,c])=>link('compare?'+new URLSearchParams({a,b,c}),name)).join('')}${link('featured','Illustrated guide →')}</div>
    <div class="comparePick panel">${slots.map((slot,i)=>select(slot,'Technique '+(i+1),i<2?options:[['none','None'],...options])).join('')}</div>
    <div id="compareBody"></div>${budgetHint()}${levelGuide()}
  </div>`
  slots.forEach((slot,i)=>$('#'+slot).value=defaults[i])
  restoreBudget(q)
  function update(){
    const selected=slots.map(val), es=selected.filter(id=>id!=='none').map(id=>byId[id])
    const ctx=+val('ctx'), budget=+val('budget')
    for(const slot of slots)for(const option of $('#'+slot).options)option.disabled=selected.includes(option.value)&&option.value!==val(slot)
    const row=(label,render,cls='')=>`<section class="compareRow ${cls}"><h3>${label}</h3>${es.map(e=>`<div><span class="mobileName">${safe(e.name)}</span>${render(e)}</div>`).join('')}</section>`
    const projectsForRow=e=>pathsFor(e).filter(([,r])=>hasImplementation(r.status))
    const chips=(e,data)=>data.map(([p,r])=>projectTag(e,p,r)).join('')
    $('#compareBody').innerHTML=`<div class="compareGrid panel" style="--choices:${es.length}">
      ${row('Technique',e=>`<small>${safe(e.family)}</small><h2>${item(e)}</h2>${link('test/'+e.id+'?'+new URLSearchParams({ctx,budget}),'Open test plan →')}`,'compareTop')}
      ${row('How it works',e=>safe(e.how))}
      ${row('Mac route',e=>`${badge(e.route)}<p>${safe(e.tool)}</p>`)}
      ${row('First model',e=>planModel(e.pick,e.role,ctx,budget))}
      ${row('Follow-up',e=>e.alt?`${pick(e.alt)}<p>${unit(modelCost(e.alt,ctx,budget).total)} at ${ctx}K · ${out(models[e.alt].files,'Pinned files')}</p>${safe(e.altNote)}`:'No separate follow-up selected.')}
      ${row('Project paths',e=>{
        const list=projectsForRow(e)
        return list.length?`<div class="chipSet">${chips(e,list.slice(0,4))}</div>${list.length>4?link(kitURL(e),'All '+list.length+' paths →'):''}`:`<p>No mapped implementation. ${safe(e.engine)}</p>`
      })}
      ${row('Open questions',e=>{
        const rest=pathsFor(e).filter(([,r])=>!hasImplementation(r.status))
        return rest.length?`<div class="chipSet">${chips(e,rest)}</div>`:'No specific port or proposal reviewed.'
      })}
      ${row('Study models',e=>safe(e.seen))}
      ${row('Reported result',e=>safe(e.claim)+benchmarkLinks(e))}
      ${row('Limitations',e=>safe(e.impact))}
      ${row('First experiment',e=>safe(e.test))}
      ${row('References',e=>safe(e.who)+assetLinks(e))}
    </div>`
    sync('compare',{a:selected[0],b:selected[1],c:selected[2],ctx:ctx===16?'':ctx,budget:budget===40?'':budget})
    all('.sampleLinks a:not(:last-child)').forEach(a=>{
      const fields=new URLSearchParams(a.hash.split('?')[1])
      fields.set('ctx',ctx)
      fields.set('budget',budget)
      a.hash='compare?'+fields
    })
  }
  on([...slots,'ctx','budget'],update)
  update()
}
function gapsView(q){
  const gaps=[
    ['paper','Paper only',e=>e.status==='Paper only'],
    ['project','No implementation mapped',e=>!routed(e)],
    ['link','No GitHub citation',e=>!e.github.length],
    ['files','No separate reference files',e=>!targets[e.id]?.length],
    ['familyonly','Family references only',e=>targets[e.id]?.every(t=>t.role==='Study family')],
    ['reported','Reported experiment',e=>pathsFor(e).some(([,r])=>r.status==='Reported experiment')],
    ['port','Port idea or proposal',e=>pathsFor(e).some(([,r])=>['Port candidate','Unmerged proposal'].includes(r.status))]
  ]
  const counts=gaps.map(([key,label,predicate])=>[key,label+' ('+techniques.filter(predicate).length+')'])
  main.innerHTML=`<section class="wrap page explore">
    <div class="exploreHeading"><div><h1>Source gaps</h1><p>All ${techniques.length} techniques have a primary source. Find where code, engine support or study checkpoints still need evidence.</p></div>
    <a class="button" download href="data/github.csv">GitHub links ↓</a></div>
    ${explorerNav('gaps')}
    <div class="filters panel">
      <div class="fields short">${search('Search techniques, models and projects')}${select('gap','Review queue',counts)}${select('family','Family',sorted(techniques.map(e=>e.family)),'All families')}</div>
      <div class="quick"><span class="key">Queues can overlap. A GitHub citation may point to a discussion or a successor.</span>${reset}</div>
    </div>${results}</section>`
  const ids=['search','gap','family']
  function hits(){
    const f=filterValues(ids)
    const pickGap=gaps.find(([key])=>key===f.gap)[2]
    return techniques.filter(e=>pickGap(e)&&(!f.family||f.family===e.family)&&match(techniqueSearch(e),f.search)).reverse()
  }
  const draw=e=>`<article class="gapRow"><div><div class="label">${when(e.date)} · ${safe(e.family)}</div>
    <h2>${item(e)}</h2><div class="row">${gaps.filter(([, ,test])=>test(e)).map(([,name])=>badge(name)).join('')}</div>
    <p>${safe(e.engine)}</p>${assetLinks(e)}</div>
    <div>${link(kitURL(e),'Review test plan →')}${out('https://github.com/dmoliveira/kv-cache-atlas/issues/new?'+new URLSearchParams({title:'Evidence for '+e.name,body:'Entry '+e.id+'\n\nPrimary link\n\nProject and version\n\nSupported method and limitations\n'}),'Suggest evidence')}</div>
  </article>`
  runFilters('gaps',q,ids,hits,draw,'techniques',12)
}

// A model can have a different role in each study. Filter the associations
// before grouping so a codec never inherits a base model's evidence.
function checkpointView(q){
  const items=Object.entries(targets).flatMap(([id,refs])=>refs.map(t=>({...t,e:byId[id]})))
  const repos=new Set(items.map(t=>t.repo))
  const revisions=new Set(items.map(t=>t.files))
  main.innerHTML=`<section class="wrap page explore">
    <div class="exploreHeading"><div><h1>Reference checkpoints</h1><p>${revisions.size} revisions from ${repos.size} repositories linked to ${Object.keys(targets).length} techniques. Select a technique for the source and file requirements.</p></div>
      <a class="button" download href="data/targets.csv">References CSV ↓</a></div>
    <div class="pills">${link('models','Mac memory planner →')}${link('visibility','Question visibility →')}${link('tasks','RULER & LongBench →')}${link('long','8K–64K tests →')}${link('mac','1K–4K lookups →')}${link('sources','Study families →')}${link('gaps?gap=familyonly','Family references only →')}${link('gaps?gap=files','Missing files →')}</div>
    <div class="filters panel">
      <div class="fields">${search('Search by model or technique')}${select('tech','Linked to technique',techOptions().filter(([id])=>targets[id]),'All techniques')}${select('role','File role',sorted(items.map(t=>t.role)),'All roles')}${select('access','Access',['Public','Gated'],'Any access')}</div>
      <div class="quick"><span class="key">Each result pins one revision. A technique filter also shows other studies using those exact files.</span>${reset}</div>
    </div>${results}</section>`
  const ids=['search','tech','role','access']
  function hits(){
    const f=filterValues(ids), group=new Map()
    const selected=new Set((targets[f.tech]||[]).map(t=>t.files))
    for(const t of items){
      if(f.tech&&!selected.has(t.files))continue
      if(f.access&&t.access!==f.access||f.role&&t.role!==f.role||!match(norm([t.repo,t.e.name,t.e.id,t.role,t.files.split('/').at(-1)].join(' ')),f.search))continue
      if(!group.has(t.files))group.set(t.files,[])
      group.get(t.files).push(t)
    }
    return [...group.values()].sort((a,b)=>b.length-a.length||a[0].repo.localeCompare(b[0].repo))
  }
  function draw(rows){
    const {repo,files,access}=rows[0]
    return `<article class="gapRow repoRow"><div><div class="label">${access} · ${safe(files.split("/").at(-1).slice(0,10))} · ${rows.length} ${rows.length===1?'technique':'techniques'}</div>
      <h2>${safe(repo)}</h2>
      ${sorted(rows.map(t=>t.role)).map(role=>`<div class="row">${badge(role)}${rows.filter(t=>t.role===role).map(t=>t.e.id===val('tech')?`<b>${link(kitURL(t.e),t.e.name)}</b>`:link(kitURL(t.e),t.e.name)).join('')}</div>`).join('')}
      </div><div>${out(files,'Pinned files')}${out('https://huggingface.co/'+repo,'Model card')}</div></article>`
  }
  runFilters('checkpoints',q,ids,hits,draw,'revisions',10)
}
