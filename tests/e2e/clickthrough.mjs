// Headless-Chrome click-through of the demo path (mock mode). Needs Node 18+ and Google Chrome.
// Start the app first: DATA_MODE=mock with a fresh database, then: node tests/e2e/clickthrough.mjs <output-folder>
// Set CHROME=<path to chrome> if Chrome is not in the default Windows location.
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';

const OUT = process.argv[2];
mkdirSync(OUT, { recursive: true });
const chrome = spawn(process.env.CHROME || 'C:/Program Files/Google/Chrome/Application/chrome.exe', ['--headless=new', '--disable-gpu', '--remote-debugging-port=9333', '--window-size=1440,1000', `--user-data-dir=${OUT}/profile`, 'about:blank'], { stdio: 'ignore' });
const sleep = ms => new Promise(r => setTimeout(r, ms));
let ws, id = 0; const pending = new Map(); const consoleErrors = []; const offHost = new Set();
async function connect() {
  for (let i = 0; i < 40; i++) { try { const r = await fetch('http://127.0.0.1:9333/json'); const t = (await r.json()).find(x => x.type === 'page'); if (t) return t.webSocketDebuggerUrl; } catch {} await sleep(250); }
  throw new Error('no chrome');
}
const send = (method, params = {}) => new Promise((res, rej) => { const i = ++id; pending.set(i, { res, rej }); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expr) => { const r = await send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw new Error(r.exceptionDetails.text + ' ' + (r.exceptionDetails.exception?.description || '')); return r.result.value; };
const shot = async (name) => { const r = await send('Page.captureScreenshot', { format: 'png' }); writeFileSync(`${OUT}/${name}.png`, Buffer.from(r.data, 'base64')); };
const results = [];
const check = (name, ok, detail = '') => { results.push(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? '  · ' + detail : ''}`); };
const clickText = (sel, text) => ev(`(()=>{const el=[...document.querySelectorAll(${JSON.stringify(sel)})].find(e=>e.textContent.includes(${JSON.stringify(text)}));if(!el)return false;el.click();return true;})()`);
const text = () => ev('document.body.innerText');

try {
  ws = new WebSocket(await connect());
  await new Promise(r => ws.onopen = r);
  ws.onmessage = m => { const d = JSON.parse(m.data); if (d.id && pending.has(d.id)) { pending.get(d.id).res(d.result || {}); pending.delete(d.id); }
    if (d.method === 'Runtime.exceptionThrown') consoleErrors.push(d.params.exceptionDetails.text + ' ' + (d.params.exceptionDetails.exception?.description || ''));
    if (d.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(d.params.type)) consoleErrors.push(d.params.args.map(a => a.value || a.description).join(' '));
    if (d.method === 'Network.requestWillBeSent') { const u = new URL(d.params.request.url); if (!['127.0.0.1', 'localhost'].includes(u.hostname) && u.protocol.startsWith('http')) offHost.add(u.host); } };
  await send('Runtime.enable'); await send('Page.enable'); await send('Network.enable');
  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/overview' }); await sleep(2500);
  await ev(`localStorage.setItem('dpr.reviewer','Demo Officer')`);
  await send('Page.reload'); await sleep(2500);
  check('overview renders', (await text()).includes('Top issues to resolve'));
  await shot('01_overview');

  await clickText('nav button', 'Submission'); await sleep(600);
  check('submission: 14 files', (await text()).includes('File inventory · 14 files'));
  await clickText('button', 'Confirm scope'); await sleep(800);
  check('scope confirmed', (await text()).includes('Scope confirmed by Demo Officer'));
  await clickText('button', '+ Add to clarification register'); await sleep(800);
  await shot('02_submission');

  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/obs/OBS-101' }); await sleep(2500);
  check('detail OBS-101', (await text()).includes('Span arrangement differs'));
  const imgs = await ev(`[...document.querySelectorAll('.thumb img')].filter(i=>i.complete&&i.naturalWidth>0).length`);
  check('evidence images loaded', imgs >= 3, imgs + ' images');
  await ev(`document.querySelector('.thumb').parentElement.click()`); await sleep(600);
  check('lightbox opens', await ev(`!!document.querySelector('[role=dialog]')`));
  await shot('03_lightbox');
  await ev(`document.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}));window.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape'}))`); await sleep(400);
  check('lightbox closes on Esc', !(await ev(`!!document.querySelector('[role=dialog]')`)));
  await clickText('button', 'Edit request'); await sleep(300);
  await ev(`(()=>{const t=document.querySelector('textarea');t.value='Please confirm the governing span (edited by officer).';t.dispatchEvent(new Event('input'));})()`);
  await clickText('button', 'Save request'); await sleep(900);
  check('request edit saved', (await text()).includes('Edited by officer'));
  await clickText('button', 'Accept and add to register'); await sleep(900);
  check('accepted', (await text()).includes('Accepted'));
  await shot('04_detail_accepted');
  await send('Page.reload'); await sleep(2500);
  const t2 = await text();
  check('state survives reload', t2.includes('Accepted · added to register · Demo Officer') && t2.includes('Request edited'));

  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/obs/OBS-102' }); await sleep(1800);
  await clickText('button', 'Dismiss with reason'); await sleep(300);
  await ev(`(()=>{const i=document.getElementById('dismiss-reason');i.value='Count includes 2 culverts under service road; agreed with consultant';i.dispatchEvent(new Event('input'));})()`);
  await clickText('button', 'Confirm dismiss'); await sleep(900);
  check('dismissed with reason', (await text()).includes('Dismissed (“Count includes'));

  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/explorer' }); await sleep(1500);
  await clickText('button', 'Existing (≈)'); await sleep(400);
  const ex = await text();
  check('existing chainage mode', ex.includes('interpolated between 4 anchors') && ex.includes('Existing Ch ≈ km'));
  await shot('05_explorer_existing');

  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/match' }); await sleep(1500);
  await clickText('button', '✓ Same asset'); await sleep(1000);
  check('match same → OBS-121 raised', (await text()).includes('OBS-121 raised'));
  await shot('06_match');
  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/queue' }); await sleep(1200);
  check('queue shows officer-confirmed obs', (await text()).includes('from officer-confirmed match M-01'));
  await ev(`window.dispatchEvent(new KeyboardEvent('keydown',{key:'j'}))`); await sleep(200);
  await shot('07_queue');

  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/revisions' }); await sleep(1200);
  await clickText('button', 'Close (officer)'); await sleep(900);
  check('revision closed', (await text()).includes('✓ Closed by Demo Officer'));

  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/register' }); await sleep(1200);
  const rg = await text();
  check('register has OBS-101 + DL item', rg.includes('OBS-101') && rg.includes('DL-0'));
  check('register shows edited origin', rg.includes('[Edited by officer]'));
  await shot('08_register');
  const x = await ev(`fetch('/api/export/xlsx?reviewer=Demo%20Officer').then(r=>r.status+' '+r.headers.get('content-type'))`);
  check('xlsx export', x.startsWith('200 application/vnd.openxml'), x);

  await send('Page.navigate', { url: 'http://127.0.0.1:8000/#/overview' }); await sleep(1500);
  await clickText('header button', 'Run analysis'); await sleep(1500);
  check('running state shown', (await text()).includes('Analysing'));
  await shot('09_running');
  await sleep(9000);
  check('run completes', (await text()).includes('✓ Complete ·'));

  check('no console errors', consoleErrors.length === 0, consoleErrors.slice(0, 3).join(' | '));
  check('no requests to external hosts', offHost.size === 0, [...offHost].join(', '));
} catch (e) { results.push('ERROR ' + e.message); }
finally { console.log(results.join('\n')); try { ws.close(); } catch {} chrome.kill(); process.exit(0); }
