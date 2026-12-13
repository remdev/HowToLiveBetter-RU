// Run with Playwright and its Chromium installation available to Node.
const { chromium } = require('playwright');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const assert = require('node:assert/strict');

(async () => {
  const browser = await chromium.launch({headless:true, executablePath:process.env.CHROMIUM_PATH});
  try {
    const page = await browser.newPage({viewport:{width:1280,height:900}});
    const file = pathToFileURL(path.resolve(__dirname, '../downloads/index.html')).href;
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(file);
    const total = await page.locator('details').count();
    assert.equal(await page.locator('main section').count(), 35);
    await page.locator('input[type=search]').fill('заёмщик');
    assert.ok(await page.locator('details:visible').count() > 0);
    await page.locator('input[type=search]').fill('05.4');
    assert.equal(await page.locator('details:visible').count(), 1);
    await page.locator('summary:visible').click();
    assert.ok(await page.locator('details[open] .body').isVisible());
    await page.locator('#grade').selectOption('C');
    assert.ok(await page.locator('#empty').isVisible());
    await page.locator('#reset').click();
    await page.locator('#chapter').selectOption('13');
    assert.equal(await page.locator('section:visible').count(),1);
    await page.locator('#toggle').click();
    await page.locator('#check input').first().check();
    await page.locator('#check input').last().check();
    await page.locator('#apply').click();
    assert.equal(await page.locator('details:visible').count(),2);
    await page.locator('#reset').click();
    assert.equal(await page.locator('details:visible').count(),total);
    await page.goto(file+'#c-14.4');
    await page.waitForSelector('details[id="c-14.4"][open]');
    await page.goto(new URL('selfcheck.html', file).href);
    await page.waitForSelector('#check:visible');
    await page.goto(file);
    await page.reload();
    for (const width of [1280,390,320]) {
      await page.setViewportSize({width,height:900});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth), 'overflow '+width);
      if (process.env.PREVIEW_DIR) {
        await page.screenshot({path:path.join(process.env.PREVIEW_DIR,'guide-'+width+'.png')});
      }
    }
    await page.setViewportSize({width:1280,height:900});
    assert.deepEqual(errors,[]);
    await page.pdf({path:path.resolve(__dirname,'../downloads/guide.pdf'),format:'A4',
                    printBackground:true,preferCSSPageSize:true,outline:true});
    console.log('Checked reader and printed',total,'cards');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
