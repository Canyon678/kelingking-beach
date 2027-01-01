// Local PNG review at native size, laptop and narrow layouts. No network requests.
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const {pathToFileURL} = require('node:url');
const path = require('node:path');
const fs = require('node:fs');
async function run() {
  const tag = process.argv[2] || 'Review';
  assert(/^[A-Za-z0-9]+$/.test(tag));
  const dir = path.resolve('Cache/Stage07',tag);
  fs.mkdirSync(dir);
  const browser = await chromium.launch({channel:'chrome',headless:true});
  try {
    const tab = await browser.newPage({viewport:{width:1440,height:960}});
    const errors = [];
    tab.on('pageerror',e=>errors.push(e.message));
    tab.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())});
    await tab.goto(pathToFileURL(path.resolve('Previews/Stage07/index.html')).href);
    const ready = i => tab.waitForFunction(i=>{
      const b = document.querySelectorAll('nav button')[i];
      const im = document.getElementById('sample');
      return b.getAttribute('aria-pressed')==='true' && im.naturalWidth===1920 &&
        im.naturalHeight===1080 && im.src.endsWith(b.dataset.img) &&
        document.getElementById('original').href===im.src;
    },i,{timeout:9000});
    const capture = name=>tab.screenshot({path:path.join(dir,name+'.jpg'),fullPage:true,quality:92});
    await ready(2);
    await capture('desktop');
    for (let i=0;i<4;i++) {
      await tab.locator('nav button').nth(i).click();
      await ready(i);
      await tab.setViewportSize({width:2048,height:1390});
      await tab.locator('#sample').screenshot({path:path.join(dir,i+'.jpg'),quality:94});
    }
    await tab.keyboard.press('ArrowRight');
    await ready(0);
    await tab.keyboard.press('ArrowLeft');
    await ready(3);
    await tab.setViewportSize({width:390,height:780});
    for (const k of ['1','4','2','3','1']) await tab.keyboard.press(k);
    await ready(0);
    assert(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await capture('mobile');
    assert.deepEqual(errors,[]);
    console.log(browser.version(),'4 PNGs, original links, keyboard, rapid selection and mobile width passed');
  } finally { await browser.close(); }
}
run().catch(e=>{console.error(e);process.exitCode=1});
