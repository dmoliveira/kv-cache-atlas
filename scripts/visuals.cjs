// Render the project banner, memory lab, matrix and results preview using only bundled assets.
const { chromium } = require('playwright')
const { pathToFileURL } = require('node:url')
const path = require('node:path')

async function main(){
  const docs = path.resolve(__dirname, '../docs')
  const local = pathToFileURL(path.join(docs, 'index.html')).href
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage({viewport:{width:1600,height:580}})
    await page.goto(local)
    await page.evaluate(() => {
      const intro = document.querySelector('.intro')
      intro.querySelector('p').textContent = 'A field guide to how language models store, compress and reuse context.'
      intro.querySelector('.kicker').textContent='OPEN RESEARCH INDEX     /     2017 – 2026'
      intro.querySelector('.actions').replaceWith(document.querySelector('.counters'))
    })
    await page.addStyleTag({content:[
      'header,footer,.feature,.divider{display:none}',
      '.wrap{width:100%;max-width:none}.hero,.heroes{height:580px}',
      '.intro{padding:0 0 0 92px}.hero h1{font-size:104px;line-height:1.14;margin:19px 0 18px}',
      '.intro p{font-size:28px;max-width:700px;line-height:1.48;text-wrap:pretty}',
      '.graphic{width:740px;right:1.6%}.graphic img{width:100%}',
      '.kicker{font-size:18px;white-space:pre;letter-spacing:.12em}',
      '.counters{margin:43px 0 0;padding:24px 0 0;width:690px}',
      '.counters a{display:flex;flex-direction:column;gap:4px;align-items:start;padding-left:25px;font-size:16px;flex:auto}',
      '.counters a:first-child{padding-left:0}.counters strong{font-size:33px}'
    ].join('\n')})
    await page.evaluate(()=>document.fonts.ready)
    await page.screenshot({path:path.join(docs,'assets/banner.png')})
    await page.setViewportSize({width:1360,height:860})
    await page.goto(local+'#lab?case=bits&tokens=32768&batch=1')
    await page.reload()
    await page.waitForSelector('#comparison')
    await page.evaluate(()=>document.fonts.ready)
    await page.screenshot({path:path.resolve(__dirname,'../research/memory-lab.png')})
    await page.setViewportSize({width:1350,height:1150})
    await page.goto(local+'#results')
    await page.waitForSelector('#deltas')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.studyLayout').screenshot({path:path.resolve(__dirname,'../research/results.png')})
    await page.goto(local+'#qa')
    await page.waitForSelector('#qaDetail article')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.qaBoard').screenshot({path:path.resolve(__dirname,'../research/qa.png')})
    await page.goto(local+'#extended')
    await page.waitForSelector('#outDetail article')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.outputBoard').screenshot({path:path.resolve(__dirname,'../research/extended.png')})
    await page.goto(local+'#live')
    await page.waitForSelector('#liveDetail article')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.liveBoard').screenshot({path:path.resolve(__dirname,'../research/live.png')})
    await page.goto(local+'#move?mode=tq42&fact=2&model=vl4')
    await page.waitForSelector('#mvDetail article')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.mvBoard').screenshot({path:path.resolve(__dirname,'../research/move.png')})
    await page.goto(local+'#depth')
    await page.waitForSelector('.depthRow[aria-pressed=true]')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.depthBoard').screenshot({path:path.resolve(__dirname,'../research/depth.png')})
    await page.goto(local+'#seeds')
    await page.waitForSelector('.seedRow[aria-pressed=true]')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.seedBoard').screenshot({path:path.resolve(__dirname,'../research/seeds.png')})
    await page.goto(local+'#allocation')
    await page.waitForSelector('.bitGrid')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.allocationBoard').screenshot({path:path.resolve(__dirname,'../research/allocation.png')})
    await page.goto(local+'#guides')
    await page.waitForSelector('.guideGrid')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.guideBoard').screenshot({path:path.resolve(__dirname,'../research/guides.png')})
    await page.goto(local+'#reuse')
    await page.waitForSelector('.reuseMatrix')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.reuseBoard').screenshot({path:path.resolve(__dirname,'../research/reuse.png')})
    await page.goto(local+'#visibility?model=vl8&ref=other')
    await page.waitForSelector('.probeMap')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.visibilityBoard').screenshot({path:path.resolve(__dirname,'../research/selection.png')})
    await page.goto(local+'#tasks')
    await page.waitForSelector('.taskMatrix')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.taskPanel').screenshot({path:path.resolve(__dirname,'../research/task-comparison.png')})
    await page.goto(local+'#mac')
    await page.waitForSelector('.macMethod')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.macDashboard').screenshot({path:path.resolve(__dirname,'../research/mac-benchmarks.png')})
    await page.goto(local+'#long')
    await page.waitForSelector('.lcRow')
    await page.evaluate(()=>document.fonts.ready)
    await page.locator('.longDashboard').screenshot({path:path.resolve(__dirname,'../research/long-context.png')})
    await page.goto(local+'#engines')
    await page.waitForSelector('.engineMatrix')
    await page.evaluate(()=>document.fonts.ready)
    const clip=await page.evaluate(()=>{
      const area=document.querySelector('.explore').getBoundingClientRect()
      const last=document.querySelector('.engineMatrix tbody tr:nth-child(8)').getBoundingClientRect()
      return {x:area.left-10,y:area.top+20,width:area.width+20,height:last.bottom-area.top-20}
    })
    await page.screenshot({path:path.resolve(__dirname,'../research/inference-matrix.png'),clip})
  } finally {await browser.close()}
}
main().catch(error=>{console.error(error);process.exitCode=1})
