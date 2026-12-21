// Self-check: loads index.html with an in-memory stand-in for Claude's db and sample,
// checks the progression rules and set logging, and saves screenshots.
// Run: node app/check.cjs [screenshot-dir]
const { chromium } = require('playwright');
const assert = require('assert');
const path = require('path');
const fs = require('fs');

const out = process.argv[2] || '.';
const plan = JSON.parse(fs.readFileSync(path.join(__dirname, 'plan.json'), 'utf8'));
const lifts = {
  bench: { w: 60, log: [{ d: '2026-12-07', w: 60, r: [13, 11, 10] }] },
  incline_db: { w: 20, log: [{ d: '2026-12-07', w: 20, r: [7, 6, 6] }] },
  machine_ohp: { w: 40, log: [{ d: '2026-12-07', w: 40, r: [10, 9] }] },
  oh_tri: { w: 20, log: [{ d: '2026-12-07', w: 20, r: [16, 14] }] }, // stack moves in 5 kg plates
  cable_lat: { w: 10, log: ['2026-11-30', '2026-12-03', '2026-12-07'].map(d => ({ d, w: 5, r: [15, 14] })) },
};
// Sample month for the calendar: Tue 1 Dec to Sat 12 Dec, Wednesday 9th missed.
const sessions = {};
[['01', '2', 14, 4], ['02', '3', 14, 3], ['03', '4', 14, 4], ['04', '5', 10, 2], ['05', '6', 14, 3], ['07', '1', 14, 4], ['08', '2', 14, 3], ['10', '4', 6, 1], ['11', '5', 14, 4], ['12', '6', 14, 3]]
  .forEach(([d, day, done, lv]) => {
    const ids = plan.days[day].ex.map(e => e.id), sets = {}; let left = done;
    for (const e of plan.days[day].ex) { const n = Math.min(e.sets, left); if (n) sets[e.id] = Array.from({ length: n }, () => ({ w: 20, r: 10, t: 0 })); left -= n; }
    sessions['2026-12-' + d] = { day, name: plan.days[day].name, start: 0, sets, beat: Object.fromEntries(ids.map((id, i) => [id, lv === 4 || i < 2])), planned: 14, nEx: 6, watch: { kcal: 380, hr: 131 }, min: 54 };
  });

function mock(seed) {
  const store = new Map(Object.entries(seed)), subs = new Set();
  const snap = p => ({ id: p.split('/').pop(), exists: store.has(p), data: () => store.get(p), metadata: { fromCache: false, hasPendingWrites: false } });
  const ops = { '==': (x, y) => x === y, '>=': (x, y) => x >= y, '<=': (x, y) => x <= y };
  const docs = (c, f) => [...store.keys()].filter(k => k.startsWith(c + '/') && k.split('/').length === c.split('/').length + 1).map(snap).filter(d => !f || ops[f[1]](d.data()[f[0]], f[2]));
  const sub = fire => { subs.add(fire); setTimeout(fire, 5); return () => subs.delete(fire); };
  const changed = () => setTimeout(() => subs.forEach(f => f()), 5);
  const doc = p => ({ id: p.split('/').pop(), path: p, get: async () => snap(p), set: async d => { store.set(p, JSON.parse(JSON.stringify(d))); changed(); }, delete: async () => { store.delete(p); changed(); }, onSnapshot: cb => sub(() => cb(snap(p))) });
  const col = (c, f) => ({ where: (a, op, b) => col(c, [a, op, b]), get: async () => { const d = docs(c, f); return { docs: d, size: d.length, empty: !d.length }; }, doc: (id = Math.random().toString(36).slice(2)) => doc(c + '/' + id), onSnapshot: cb => sub(() => { const d = docs(c, f); cb({ docs: d, size: d.length, empty: !d.length, metadata: { fromCache: false } }); }) });
  const sample = Object.assign(async () => ({ text: '' }), {
    json: async (prompt, o) => { window.__prompt = prompt; window.__nimg = [o.images].flat().length; return { name: 'Chicken rice bowl', items: [{ food: 'rice', grams: 220, kcal: 285 }, { food: 'grilled chicken', grams: 150, kcal: 250 }], kcal: 640, protein: 48, carbs: 72, fat: 16, confidence: 'medium', note: 'Cooking oil is the biggest guess.', known: [{ name: 'Slim milk', per: '200 ml', kcal: 90, protein: 7, carbs: 10, fat: 2 }] }; },
    limits: async () => ({ images: { maxCount: 4, mediaTypes: ['image/jpeg', 'image/png'] } }),
  });
  window.__store = store;
  window.claude = { use: async n => n === 'db' ? { doc, collection: c => col(c) } : n === 'sample' ? sample : null };
}

(async () => {
  const seed = { 'plan/current': plan, 'goals/nutrition': { kcal: 2600, p: 150, c: 300, f: 75 },
    'routine/skin': { note: 'Tretinoin Mon, Wed, Fri.', am: [{ id: 'am_spf', name: 'Sunscreen', how: 'Last step.' }], pm: [{ id: 'pm_tret', name: 'Tretinoin', how: 'Pea-sized.', days: [1, 3, 5] }, { id: 'pm_sun', name: 'Sunday only', days: [0] }] } };
  for (const [k, v] of Object.entries(lifts)) seed['lifts/' + k] = v;
  // December food (goal 2600 kcal, 150 g protein; 6th not logged) and skin ticks for the consistency calendars.
  [[1, 2550, 150], [2, 2700, 140], [3, 2500, 120], [4, 1900, 90], [5, 2620, 155], [7, 3300, 160], [8, 2580, 148], [9, 2610, 138], [10, 2450, 150], [11, 2200, 100], [12, 2650, 152], [13, 2590, 145]]
    .forEach(([d, kcal, p]) => seed['meals/m' + d] = { d: '2026-12-' + String(d).padStart(2, '0'), t: '13:00', name: 'Lunch', kcal, p, c: 0, f: 0, src: 'manual' });
  Object.assign(seed, { 'pain/2026-12-10': { n: 2 }, 'pain/2026-12-11': { n: 3 }, 'pain/2026-12-12': { n: 5 }, 'pain/2026-12-13': { n: 8 }, 'skin/2026-12-07': { done: ['am_spf', 'pm_tret'] }, 'skin/2026-12-08': { done: ['am_spf'] }, 'skin/2026-12-09': { done: ['am_spf'] }, 'skin/2026-12-10': { done: [] }, 'skin/2026-12-13': { done: ['am_spf', 'pm_sun'] } });
  for (const [k, v] of Object.entries(sessions)) seed['sessions/' + k] = v;
  const browser = await chromium.launch();
  for (const scheme of ['light', 'dark']) {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, colorScheme: scheme });
    const errors = []; page.on('pageerror', e => errors.push(e.message));
    await page.clock.setFixedTime(new Date('2026-12-14T18:05:00')); // a Monday: Push A
    await page.addInitScript(mock, seed);
    await page.goto('file://' + path.join(__dirname, 'index.html'));
    await page.waitForSelector('.ex'); await page.waitForTimeout(900);
    const text = await page.textContent('#train');
    assert.match(text, /62\.5 kg/, 'bench should go up to 62.5 after 13 reps');
    assert.match(text, /Up from 60 kg: you hit 13 reps/);
    assert.match(text, /17\.5 kg each/, 'incline DB should drop to 17.5 after 7 reps');
    assert.match(text, /aim 11/, 'shoulder press should aim one rep more');
    assert.match(text, /Stuck at 15 reps for 3 sessions/, 'light raises climb to 20 reps before adding weight');
    assert.match(text, /25 kg[^]*Up from 20 kg: you hit 16 reps/, 'cable stacks go up 5 kg');
    assert.match(text, /Warm-up sets: 32\.5 × 10, 45 × 5, 52\.5 × 2/);
    assert.equal(await page.getAttribute('#ww', 'aria-valuenow'), '62.5');
    if (scheme === 'light') {
      assert.equal(await page.getAttribute('#wr', 'aria-valuenow'), '8');
      await page.focus('#wr'); await page.keyboard.press('ArrowUp');
      await page.waitForFunction(() => document.querySelector('#wr').getAttribute('aria-valuenow') === '9');
      await page.click('#logbtn');
      await page.waitForFunction(() => window.__store.get('lifts/bench')?.log.at(-1)?.d === '2026-12-14');
      const bench = await page.evaluate(() => window.__store.get('lifts/bench'));
      assert.deepEqual(bench.log.at(-1), { d: '2026-12-14', w: 62.5, r: [9] });
      assert.match(await page.textContent('#ltimer'), /Rest [23]:\d\d/);
      assert.match(await page.textContent('#train'), /62\.5 × 9/, 'logged set shows in its column');
      await page.waitForTimeout(600);
      assert.match(await page.textContent('#lwhat'), /Set 2 of 3/);
    }
    await page.screenshot({ path: path.join(out, `train-${scheme}.png`) });
    await page.click('#daybtn'); await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(out, `days-${scheme}.png`) });
    await page.click('#daylist [data-day="5"]'); await page.waitForTimeout(800);
    assert.equal(await page.textContent('#htitle'), 'Friday');
    assert.match(await page.textContent('#train'), /Close-grip lat pulldown[^]*Pull-up negatives/);
    await page.click('#daybtn'); await page.click('#daylist [data-day="6"]'); await page.waitForTimeout(800);
    assert.match(await page.textContent('#train'), /Knee rule[^]*Hip abduction machine/);
    await page.screenshot({ path: path.join(out, `legs-${scheme}.png`), fullPage: true });
    await page.click('#daybtn'); await page.click('#daylist [data-day="1"]'); await page.waitForTimeout(800);
    await page.click('a[data-v=calendar]');
    await page.waitForTimeout(900); await page.click('[data-date="2026-12-09"]');
    assert.match(await page.textContent('.detail'), /Missed Shoulders & posture/);
    await page.screenshot({ path: path.join(out, `calendar-${scheme}.png`) });
    await page.click('a[data-v=food]'); await page.waitForTimeout(1300);
    if (scheme === 'light') {
      const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64');
      // My foods: add one by hand; it goes into the estimate prompt. Then a before photo plus an after photo.
      await page.click('[data-foods]'); await page.waitForTimeout(500);
      await page.fill('#foodtxt', 'Nandini slim milk: 200 ml = 90 kcal, P 7 g'); await page.click('#foodform .primary');
      await page.waitForFunction(() => window.__store.has('foods/nandini-slim-milk'));
      assert.match(await page.textContent('#foodlist'), /Nandini slim milk/);
      await page.screenshot({ path: path.join(out, 'foods-dialog.png') });
      await page.click('#foodform [data-close]'); await page.waitForTimeout(400);
      await page.setInputFiles('#photo', [{ name: 'before.png', mimeType: 'image/png', buffer: png }]);
      await page.setInputFiles('#paft', { name: 'after.png', mimeType: 'image/png', buffer: png });
      assert.equal(await page.locator('#mph li').count(), 2);
      assert.match(await page.textContent('#mph li:nth-child(1) .tag'), /Before/);
      assert.match(await page.textContent('#mph li:nth-child(2) .tag'), /After/);
      await page.fill('[data-pd="0"]', 'Chicken curry in a steel box'); await page.fill('[data-pd="1"]', 'a quarter left');
      await page.click('#mgo');
      await page.waitForFunction(() => document.querySelector('#mkcal').value === '640');
      const ask = await page.evaluate(() => ({ p: window.__prompt, n: window.__nimg }));
      assert.equal(ask.n, 2, 'both photos are sent');
      assert.match(ask.p, /Photo 1 \(before[^]*Chicken curry in a steel box[^]*Photo 2 \(after[^]*a quarter left/);
      assert.match(ask.p, /Nandini slim milk: 200 ml = 90 kcal/, 'my foods go into the prompt');
      assert.match(await page.textContent('#mstat'), /Remembered: Slim milk/);
      await page.waitForFunction(() => window.__store.has('foods/slim-milk'));
      await page.screenshot({ path: path.join(out, 'meal-dialog.png') });
      // More photos than Claude takes per call: they go as numbered grids.
      await page.setInputFiles('#padd', [1, 2, 3, 4].map(i => ({ name: `more${i}.png`, mimeType: 'image/png', buffer: png })));
      assert.equal(await page.locator('#mph li').count(), 6);
      assert.match(await page.textContent('#pcap'), /4 pictures at a time/);
      await page.click('#mgo');
      await page.waitForFunction(() => window.__nimg === 3 && /numbered grids/.test(window.__prompt));
      await page.click('#mealform .primary');
      await page.waitForSelector('.meals li');
      assert.match(await page.textContent('#food'), /Chicken rice bowl/);
    }
    await page.screenshot({ path: path.join(out, `food-${scheme}.png`) });
    // Consistency calendar: opens with a zoom, shades days, closes with an exit animation.
    await page.click('#histbtn'); await page.waitForTimeout(900);
    assert.match(await page.textContent('#hist'), /Food consistency[^]*December 2026[^]*9\/14days kcal within 10%[^]*9\/14days protein/);
    assert.equal(await page.getAttribute('[data-hd="2026-12-06"]', 'class').then(c => /miss/.test(c)), true, 'an unlogged day is marked missed');
    await page.click('[data-hd="2026-12-03"]');
    assert.match(await page.textContent('#hist .detail'), /2,500 of 2,600 kcal, 120 of 150 g protein/);
    await page.screenshot({ path: path.join(out, `hist-food-${scheme}.png`) });
    await page.click('#hist [data-close]');
    assert.equal(await page.evaluate(() => { const d = document.querySelector('#histdlg'); return d.open && d.classList.contains('out'); }), true, 'closing animates first');
    await page.waitForTimeout(400); assert.equal(await page.evaluate(() => document.querySelector('#histdlg').open), false);
    await page.click('a[data-v=care]'); await page.waitForTimeout(900);
    const care = await page.textContent('#care');
    assert.match(care, /Tretinoin/, 'Monday shows tretinoin'); assert.doesNotMatch(care, /Sunday only/);
    if (scheme === 'light') {
      await page.click('[data-task=am_spf]');
      await page.waitForFunction(() => window.__store.get('skin/2026-12-14')?.done?.includes('am_spf'));
      assert.equal(await page.getAttribute('[data-task=am_spf]', 'aria-pressed'), 'true');
    }
    if (scheme === 'light') {
      await page.click('[data-pain="4"]');
      await page.waitForFunction(() => window.__store.get('pain/2026-12-14')?.n === 4);
      assert.equal(await page.getAttribute('[data-pain="4"]', 'aria-pressed'), 'true');
      assert.match(await page.textContent('#care'), /4 \/ 10/);
      await page.click('[data-pain="7"]');
      await page.waitForFunction(() => window.__store.get('pain/2026-12-14')?.n === 7);
      await page.click('[data-pain="7"]'); // same number again clears it
      await page.waitForFunction(() => !window.__store.has('pain/2026-12-14'));
      await page.click('[data-pain="6"]');
      await page.waitForFunction(() => window.__store.get('pain/2026-12-14')?.n === 6);
    }
    await page.screenshot({ path: path.join(out, `care-${scheme}.png`) });
    await page.click('#histbtn'); await page.waitForTimeout(900);
    await page.click('[data-hd="2026-12-09"]');
    assert.match(await page.textContent('#hist'), /Care consistency[^]*Morning 1 of 1 steps, night 0 of 1/);
    await page.screenshot({ path: path.join(out, `hist-care-${scheme}.png`) });
    await page.keyboard.press('Escape'); await page.waitForTimeout(400);
    assert.equal(await page.evaluate(() => document.querySelector('#histdlg').open), false, 'Escape closes it');
    assert.deepEqual(errors, []);
    await page.close();
  }
  await browser.close();
  console.log('All checks passed. Screenshots in', out);
})().catch(e => { console.error(e); process.exit(1); });
