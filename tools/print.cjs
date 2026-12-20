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
    const chapters = require('node:fs').readdirSync(path.resolve(__dirname,'../book')).filter(name=>name.endsWith('.md'));
    assert.equal(await page.locator('main section').count(), chapters.length);
    await page.locator('#chapter').selectOption('39');
    await page.locator('input[type=search]').fill('ИИС-3');
    assert.ok(await page.locator('details[id="c-39.5"]').isVisible());
    await page.locator('#reset').click();
    await page.goto(file+'#today');
    await page.waitForSelector('#today:visible');
    const seen=new Set();
    for (const [topic,count] of [['04',6],['03',7],['22',6]]) {
      await page.locator('[data-topic="'+topic+'"]').click();
      const choices=page.locator('#choices button');
      assert.equal(await choices.count(),count);
      for (const button of await choices.all()) {
        await button.click();
        const id=await button.getAttribute('data-card');
        assert.ok(id.startsWith(topic+'.'));
        seen.add(id);
        assert.equal(await page.locator('#step .body').innerHTML(),
                     await page.locator('details[id="c-'+id+'"] .body').innerHTML());
        assert.equal(await page.locator('#choices [aria-pressed=true]').count(),1);
      }
    }
    assert.equal(seen.size,19);
    assert.equal(await page.locator('#check input:checked').count(),0);
    await page.locator('#step .perma').click();
    await page.waitForSelector('details[id="c-22.10"][open]');
    await page.locator('#reset').click();
    await page.goto(file+'#waste');
    assert.ok(await page.locator('#today').isHidden());
    const waste=async()=> (await page.locator('#waste output').innerText()).replace(/\s/g,'');
    const trip=async(from,to)=>{
      await page.locator('#waste-start').fill(from);
      await page.locator('#waste-end').fill(to);
    };
    assert.match(await waste(),/160₽.*дней—8.*8из31.*09\.02\.2027/);
    await trip('2027-01-01','2027-01-07');
    assert.match(await waste(),/днейотсутствия—5.*шесть/);
    await trip('2027-01-28','2027-02-04');
    assert.match(await waste(),/126,43₽.*дней—6.*3из31.*3из28/);
    await trip('2027-05-31','2027-09-01');
    await page.locator('#waste-away').fill('3');
    assert.match(await waste(),/2790₽.*дней—92.*01\.10\.2027/);
    await page.locator('#waste-fee').fill('930,50');
    assert.match(await waste(),/2791,5₽/);
    await page.locator('#waste-away').fill('4');
    assert.match(await waste(),/Проверьтечисложильцов/);
    await page.locator('#waste-fee').fill('');
    assert.match(await waste(),/Укажитеплату/);
    await trip('2027-02-02','2027-02-01');
    assert.match(await waste(),/Выберитедаты/);
    await page.goto(file+'#leave');
    assert.ok(await page.locator('#waste').isHidden());
    const leave=async()=> (await page.locator('#leave').innerText()).replace(/\s/g,'');
    assert.deepEqual(await page.evaluate(()=>workdays2027),[15,19,22,22,19,21,22,22,22,21,20,22]);
    assert.match(await leave(),/30\.10–07\.11.*9днейподряд.*отпуска—3.*12287₽.*-5713₽.*отпуска—6.*24573₽.*\+6573₽.*Бдастна12287₽.*Асохранит3дняотпуска/);
    const annualPlan = await page.evaluate(()=>{
      const ranges=[['02-20','02-20'],['05-04','05-07'],['06-15','06-15'],['07-05','07-18'],['08-16','08-20'],['11-01','11-03']];
      const index=day=>(Date.parse('2027-'+day)-Date.UTC(2027,0,1))/86400000;
      const trips=ranges.map(([a,b])=>leavePlan(index(a),index(b),120000,120000/29.3));
      return ['paid','missed','rest','delta'].map(key=>Math.round(trips.reduce((sum,p)=>sum+p[key],0)));
    });
    assert.deepEqual(annualPlan,[28,24,52,-22436]);
    const dates=page.locator('#leave input[type=date]');
    async function setLeave(i,from,to){
      await dates.nth(i*2).fill('2027-'+from);
      await dates.nth(i*2+1).fill('2027-'+to);
    }
    await setLeave(0,'01-18','01-24');
    await setLeave(1,'07-05','07-11');
    assert.match(await leave(),/Бдастна12727₽/);
    await setLeave(0,'02-20','02-20');
    await setLeave(1,'05-04','05-07');
    assert.match(await leave(),/20\.02–23\.02.*-2220₽.*01\.05–10\.05.*-8881₽/);
    await setLeave(0,'06-30','07-01');
    await page.locator('#leave fieldset input[inputmode=decimal]').first().fill('4000,50');
    assert.match(await leave(),/8001₽.*-3168₽/);
    await setLeave(0,'11-04','11-07');
    assert.match(await leave(),/хотябыодинрабочийдень/);
    await setLeave(0,'11-07','11-01');
    assert.match(await leave(),/Выберитедаты/);
    await page.locator('#salary-month').fill('');
    assert.match(await leave(),/Укажитеположительныйоклад/);
    assert.equal(await page.locator('#leave .breakdown').first().textContent(),'');
    await page.locator('#loan-toggle').click();
    assert.ok(await page.locator('#leave').isHidden());
    const loan = async () => (await page.locator('#loan').innerText()).replace(/\s/g,'');
    assert.match(await loan(), /19616₽.*206191₽.*87123₽.*27мес.*119069₽.*41238₽.*36мес.*164953₽.*15693₽.*3923₽/);
    await page.locator('#prepayment').fill('50 000');
    assert.match(await loan(), /47999₽.*32мес.*20619₽/);
    await page.locator('#prepayment').fill('100000');
    await page.locator('#loan-rate').fill('18,5');
    assert.match(await loan(), /63080₽.*28мес.*31053₽/);
    await page.locator('#loan-rate').fill('0');
    assert.match(await loan(), /0₽экономии.*29мес.*0₽экономии.*36мес/);
    await page.locator('#loan-months').fill('1');
    assert.match(await loan(), /Одинплатёж—400000₽/);
    await page.locator('#loan-months').fill('0');
    assert.match(await loan(), /Введитесрок/);
    await page.locator('#loan-months').fill('36');
    await page.locator('#loan-rate').fill('24');
    await page.locator('#prepayment').fill('500000');
    assert.match(await loan(), /полномпогашении.*206191₽/);
    await page.locator('#prepayment').fill('500001');
    assert.match(await loan(), /Укажитеположительный/);
    assert.ok(await page.locator('#loan .comparison').isHidden());
    await page.locator('#prepayment').fill('0');
    assert.match(await loan(), /Введитевзнос/);
    await page.locator('#care-toggle').click();
    assert.ok(await page.locator('#loan').isHidden());
    const care = async () => (await page.locator('#care output').innerText()).replace(/\s/g,'');
    assert.match(await care(), /47908₽.*152308₽.*23954₽.*128354₽.*отец,усемьина23954₽/);
    await page.locator('#dad-net').fill('52 200');
    assert.match(await care(), /100108₽.*мать,усемьина28246₽/);
    await page.locator('#dad-net').fill('104400');
    for (const id of ['dad24','dad25','mom24','mom25']){
      await page.locator('#'+id).fill('3000000');
    }
    assert.match(await care(), /82908₽.*Бюджетсемьиодинаков/);
    await page.locator('#mom24').fill('0');
    await page.locator('#mom25').fill('0');
    assert.match(await care(), /Матери—10837₽/);
    await page.locator('#dad25').fill('');
    assert.match(await care(), /Заполните/);
    await page.locator('#tax-toggle').click();
    assert.ok(await page.locator('#care').isHidden());
    const result = async () => (await page.locator('#tax output').innerText()).replace(/\s/g,'');
    assert.match(await result(), /2600₽.*20000₽.*30000₽/);
    await page.locator('#tax-kind').selectOption('400000');
    assert.ok(await page.locator('#savings-note').isVisible());
    await page.locator('#salary').fill('2 000 000');
    await page.locator('#spent').fill('300000');
    await page.locator('#payment').fill('200000');
    assert.match(await result(), /13000₽.*100000₽.*100000₽/);
    await page.locator('#tax-kind').selectOption('150000');
    await page.locator('#salary').fill('2500000');
    await page.locator('#spent').fill('0');
    await page.locator('#payment').fill('150000');
    assert.match(await result(), /21500₽/);
    for (const [base,saved] of [[0,0],[10000,1300],[6000000,27000],[21000000,30000],[51000000,33000]]){
      await page.locator('#salary').fill(String(base));
      assert.ok((await result()).includes('—'+saved+'₽.'));
    }
    await page.locator('#spent').fill('150000');
    assert.match(await result(), /—0₽/);
    await page.locator('#spent').fill('-1');
    assert.match(await result(), /Заполните/);
    await page.locator('#tax-toggle').click();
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
      await page.locator('#tax-toggle').click();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'calculator overflow '+width);
      await page.locator('#tax-kind').selectOption('400000');
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'savings overflow '+width);
      await page.locator('#tax-kind').selectOption('150000');
      if (process.env.PREVIEW_DIR && width===390) {
        await page.locator('#tax').screenshot({path:path.join(process.env.PREVIEW_DIR,'tax-390.png')});
      }
      await page.locator('#tax-toggle').click();
      await page.locator('#care-toggle').click();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'care overflow '+width);
      if (process.env.PREVIEW_DIR && width===390) {
        await page.locator('#care').screenshot({path:path.join(process.env.PREVIEW_DIR,'care-390.png')});
      }
      await page.locator('#care-toggle').click();
      await page.locator('#loan-toggle').click();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'loan overflow '+width);
      if (process.env.PREVIEW_DIR && width===390) {
        await page.locator('#loan').screenshot({path:path.join(process.env.PREVIEW_DIR,'loan-390.png')});
      }
      await page.locator('#loan-toggle').click();
      await page.locator('#leave-toggle').click();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'leave overflow '+width);
      if (process.env.PREVIEW_DIR && width===390) {
        await page.locator('#leave').screenshot({path:path.join(process.env.PREVIEW_DIR,'leave-390.png')});
      }
      await page.locator('#leave-toggle').click();
      await page.locator('#waste-toggle').click();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'waste overflow '+width);
      if (process.env.PREVIEW_DIR && width===390) {
        await page.locator('#waste').screenshot({path:path.join(process.env.PREVIEW_DIR,'waste-390.png')});
      }
      await page.locator('#waste-toggle').click();
      await page.locator('#today-toggle').click();
      await page.locator('[data-topic="03"]').click();
      await page.locator('[data-card="03.11"]').click();
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'today overflow '+width);
      if (process.env.PREVIEW_DIR) {
        await page.locator('#today').screenshot({path:path.join(process.env.PREVIEW_DIR,'today-'+width+'.png')});
      }
      await page.locator('#today-toggle').click();
      await page.evaluate(()=>window.scrollTo(0,0));
    }
    await page.setViewportSize({width:1280,height:900});
    assert.deepEqual(errors,[]);
    await page.pdf({path:path.resolve(__dirname,'../downloads/guide.pdf'),format:'A4',
                    printBackground:true,preferCSSPageSize:true,outline:true});
    console.log('Checked reader and printed',total,'cards');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
