// Run against docs/ by default, or set ATLAS_URL to test a deployed build.
const assert = require('node:assert/strict')
const { chromium } = require('playwright')
const { pathToFileURL } = require('node:url')
const path = require('node:path')
const home = process.env.ATLAS_URL || pathToFileURL(path.resolve(__dirname,'../docs/index.html')).href

async function verify(browser,width){
  const page = await browser.newPage({viewport:{width,height:920}})
  const errors=[]
  page.on('pageerror',err=>errors.push(err.message))
  page.on('response',r=>{if(r.status()>=400)errors.push(r.url()+' '+r.status())})
  page.setDefaultTimeout(6000)
  await page.goto(home,{waitUntil:'load',timeout:45000})
  await page.evaluate(()=>document.fonts.ready)
  const text=s=>page.locator(s).first().innerText()
  const count=s=>page.locator(s).count()
  async function check(){
    const [w,d]=await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth])
    assert(d<=w, page.url()+' overflow at '+width+': '+d)
    assert.deepEqual(errors,[])
  }
  const go=async(hash,selector)=>{
    await page.goto(home+'#'+hash,{waitUntil:'load',timeout:25000})
    await page.locator(selector).first().waitFor()
    await check()
  }
  await page.waitForSelector('.histogram')
  await check()
  assert.equal(await count('.card'),3)
  assert.equal(await count('.counters a'),4)
  assert.equal(await page.evaluate(()=>[...document.images].every(i=>i.complete&&i.naturalWidth>0)),true)
  if(width<=900) {
    await page.click('#menu')
    assert(await page.locator('#nav').isVisible())
  }
  await page.click('#nav [href="#timeline"]')
  await page.waitForSelector('.entry')
  assert.match(await text('output'),/256/)
  await check()
  await page.selectOption('#kind','Technique')
  assert.match(await text('output'),/188/)
  await page.selectOption('#route','MLX adaptation')
  assert.match(await text('output'),/31/)
  await page.click('#reset')
  await page.selectOption('#engine','vLLM')
  assert.match(await text('output'),/38/)
  await page.selectOption('#status','Upstream')
  assert.match(await text('output'),/15/)
  await page.click('#reset')
  await page.fill('#search','2612.40502')
  assert.equal(await count('.entry'),1)
  await page.click('.entry')
  await page.waitForSelector('.layout')
  assert.match(await text('h1'),/KVBits/)
  await check()
  await page.goBack()
  await page.waitForSelector('#search')
  assert.equal(await page.locator('#search').inputValue(),'2612.40502')
  await page.click('#reset')
  await page.click('[data-page="2"]')
  assert.match(page.url(),/page=2/)
  for(const k of ['last','lastq','tq','bits']){
    await go('entry/'+k,'article .references')
    assert.match(await text('h1'),/LastKV|TurboQuant|KVBits/)
    assert(await count('.references a[href^="https:"]')>=2)
  }
  await go('compare','.compare')
  await go('engines','.engine')
  assert.equal(await count('.engine'),44)
  await page.fill('#search','vllm')
  await page.click('.engine h3 a[href*="vLLM"]')
  await page.waitForSelector('#engine')
  assert.equal(await page.locator('#engine').inputValue(),'vLLM')
  await go('models','.modelRow')
  assert.match(await text('output'),/85/)
  await page.selectOption('#ctx','32')
  await page.fill('#search','Llama-3.1-8B-Instruct-4bit')
  assert.match(await text('.modelRow'),/8\.21 GiB/)
  await page.click('.modelRow')
  await page.waitForSelector('table')
  await check()
  await go('sources','.sourceGroup')
  await page.fill('#search','Llama 3.1')
  await page.check('#only')
  await page.locator('summary').first().click()
  assert.equal(await count('details[open] .association'),60)
  await check()
  await go('papers','.paper')
  assert.match(await text('output'),/1,184/)
  await page.fill('#search','2612.40502')
  assert.equal(await count('.paper'),1)
  assert.equal(await count('.paper a[href="#entry/bits"]'),1)
  await page.fill('#search','LastKV')
  assert(await count('.paper')>0)
  await go('lab','#comparison')
  assert.match(await text('#comparison'),/832\.0 MiB/)
  await page.selectOption('#case','last')
  assert.match(await text('#comparison'),/64\.0 MiB/)
  await page.selectOption('#case','bits')
  assert.match(await text('#comparison'),/515\.1 MiB/)
  await page.selectOption('#tokens','1024')
  assert.match(await text('#comparison'),/more/)
  await page.selectOption('#batch','8')
  assert.match(await text('#comparison'),/less/)
  await page.click('#labReset')
  assert.match(await text('#comparison'),/4\.92/)
  await go('about','.downloads')
  await go('downloads','.downloads')
  assert.equal(await count('a[download]'),9)
  await go('checks','table')
  assert.equal(await count('tbody tr'),20)
  if(!process.env.ATLAS_URL && [320,1350].includes(width)){
    const issues=await page.evaluate(()=>{
      const faults=[]
      for(const e of window.ATLAS.entries){
        detail(e)
        if(document.documentElement.scrollWidth>innerWidth || !document.querySelector('.references a') || main.innerText.includes('undefined'))faults.push(e.id)
      }
      for(const k in window.ATLAS.models){
        modelInfo(k)
        if(document.documentElement.scrollWidth>innerWidth || !document.querySelector('table'))faults.push(k)
      }
      return faults
    })
    assert.deepEqual(issues,[])
  }
  await check()
  await page.close()
  console.log(width+'px passed')
}
async function main(){
  const browser=await chromium.launch()
  try{
    for(const width of [1350,390,900,320])await verify(browser,width)
  }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
