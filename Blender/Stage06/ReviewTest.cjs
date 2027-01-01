// From project root, using installed Playwright and Chrome. Only the local review page.
const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const { pathToFileURL } = require('node:url')
const fs = require('node:fs')
const path = require('node:path')
async function test() {
  const tag=process.argv[2]||'Chrome'
  assert(/^[A-Za-z0-9]+$/.test(tag))
  const dir=path.resolve('Cache/Stage06',tag)
  fs.mkdirSync(dir)
  const entry=path.resolve(process.argv[3]||'Previews/Stage06/index.html')
  const browser=await chromium.launch({channel:process.argv[4]||'chrome',headless:true})
  try {
    const p=await browser.newPage({viewport:{width:1440,height:900},reducedMotion:'reduce'})
    const errors=[]
    p.on('pageerror',e=>errors.push(e.message))
    await p.goto(pathToFileURL(entry).href)
    await p.waitForFunction(()=>document.querySelector('#reel').readyState>=2&&document.querySelector('#notice').hidden)
    const click=sel=>p.locator(sel).click()
    const waitFrame=async n=>p.waitForFunction(n=>!document.querySelector('#reel').seeking&&
        +document.querySelector('#frame').textContent===n&&
        Math.floor(document.querySelector('#reel').currentTime*24)===n-1,n,{timeout:6000})
    const capture=name=>p.screenshot({path:path.join(dir,name+'.jpg'),quality:93,fullPage:true})
    const state=async()=>p.evaluate(()=>['selectA','selectB'].map(id=>Number(document.getElementById(id).value)))
    const spec=await p.locator('#reel').evaluate(v=>[v.videoWidth,v.videoHeight,v.duration,v.loop,v.paused])
    assert.deepEqual(spec,[3840,432,8,true,true])
    if(!process.argv[3]) {
      const clips=await p.locator('#strip a').evaluateAll(as=>as.map(a=>a.getAttribute('href')))
      assert.equal(clips.length,5)
      for(const src of clips)assert(fs.statSync(path.resolve(path.dirname(entry),src)).size>0)
    }
    await capture('pair')
    assert.deepEqual(await state(),[1,3])
    await click('#swapBtn')
    assert.deepEqual(await state(),[3,1])
    await click('button[data-mode=wipe]')
    await p.selectOption('#selectA','2')
    await p.selectOption('#selectB','4')
    const divide=p.locator('#curtain')
    const box=await divide.boundingBox()
    await p.mouse.move(box.x+box.width/2,box.y+box.height/2)
    await p.mouse.down()
    await p.mouse.move(box.x+box.width*.42,box.y+box.height/2,{steps:7})
    await p.mouse.up()
    assert(Math.abs((+await divide.inputValue())-42)<1)
    await capture('wipe')
    await click('#grayBtn')
    assert.equal(await p.locator('#left canvas').evaluate(c=>getComputedStyle(c).filter),'grayscale(1)')
    await click('#grayBtn')
    for(let i=1;i<=5;i++){
      await p.keyboard.press(String(i))
      assert.equal((await state())[0],i-1)
      assert.equal(await p.locator('#viewer').getAttribute('data-mode'),'single')
    }
    await click('#strip>div:nth-child(2) .choices .A')
    await click('#strip>div:nth-child(4) .choices .B')
    assert.deepEqual(await state(),[1,3])
    assert.equal(await p.locator('.choices button[aria-pressed=true]').count(),2)
    assert.equal(await p.locator('#viewer').getAttribute('data-mode'),'pair')
    await click('#back');await waitFrame(192)
    await click('#forward');await waitFrame(1)
    const scrub=p.locator('#scrub')
    for(const k of [54,155,72,3,189,61])await scrub.fill(String(k))
    await waitFrame(62)
    await p.keyboard.press('ArrowRight');await waitFrame(63)
    await p.keyboard.press('ArrowLeft');await waitFrame(62)
    await p.selectOption('#speed','.5')
    assert.equal(await p.locator('#reel').evaluate(v=>v.playbackRate),.5)
    await p.selectOption('#speed','1')
    await click('#repeat')
    await scrub.fill('188');await waitFrame(189)
    await click('#toggle')
    await p.waitForFunction(()=>document.getElementById('reel').ended)
    await click('#repeat')
    await scrub.fill('0');await waitFrame(1)
    if(await p.locator('#fullBtn').isVisible()){
      await click('#fullBtn')
      await p.waitForFunction(()=>!!document.fullscreenElement)
      await click('#fullBtn')
      await p.waitForFunction(()=>!document.fullscreenElement)
    }
    await p.setViewportSize({width:390,height:844})
    assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
    await capture('mobile')
    await p.setViewportSize({width:1440,height:900})
    assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
    const playback=await p.evaluate(async()=>{
      const v=document.getElementById('reel')
      const prev=v.getVideoPlaybackQuality()
      const t0=performance.now()
      let last=-1, wraps=0, maxgap=0, recent=0, seen=new Set(),count=0
      const boundary=[]
      return new Promise((resolve,reject)=>{
        const timeout=setTimeout(()=>reject(new Error('Playback timeout')),42000)
        function tick(now,info){
          const index=Math.round(info.mediaTime*24)
          const gap=now-recent
          if(recent)maxgap=Math.max(maxgap,gap)
          if(index<last){
            wraps++
            boundary.push([last,index,Math.round(gap)])
          }
          seen.add(index)
          count++
          recent=now
          last=index
          if(wraps===3){
            clearTimeout(timeout)
            v.pause()
            const q=v.getVideoPlaybackQuality()
            resolve({elapsed:(performance.now()-t0)/1000,wraps,unique:seen.size,count,boundary,
                 frames:q.totalVideoFrames-prev.totalVideoFrames,dropped:q.droppedVideoFrames-prev.droppedVideoFrames,maxgap})
          }else v.requestVideoFrameCallback(tick)
        }
        v.requestVideoFrameCallback(tick)
        v.play().catch(reject)
      })
    })
    const report={browser:browser.version(),spec,playback,errors}
    fs.writeFileSync(path.join(dir,'report.json'),JSON.stringify(report,null,2))
    console.log(report)
    assert.equal(playback.wraps,3)
    assert.deepEqual(errors,[])
  } finally { await browser.close() }
}
test().catch(e=>{console.error(e);process.exitCode=1})
