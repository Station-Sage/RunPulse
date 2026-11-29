// 터치 대상 검사(AUD-6aa0c3, WCAG 2.5.8) — 24px 미만이면서 중심 지름 24px 원이 다른 대상과 겹치는 것을 위반으로 센다.
// 문장 속 링크(주변에 글이 있는 inline)는 기준의 예외. 위반이 있으면 종료코드 1.
// 사용: BASE=http://127.0.0.1:18099 [ROUTES=/today,/library] node tap_targets.mjs  (합성 DB 서버는 serve_synth.py)
import { chromium } from 'playwright';
const BASE = process.env.BASE || 'http://127.0.0.1:18099';
const day = new Date().toLocaleDateString('sv-SE');
const ROUTES = process.env.ROUTES?.split(',') ?? [
  '/today', '/today/race', '/today/race/races', '/today/race/calendar', '/library', '/library/activities', '/library/100',
  '/library/100/streams', '/library/100/laps', '/library/100/providers', '/library/metrics', '/library/metrics/utrs',
  '/library/providers', '/library/balance', `/library/story/${day.slice(0, 7)}`, `/library/wellness/${day}`,
  '/library/milestones', '/library/shoes', '/coach', '/coach/1', '/coach/plan', '/coach/plan/1', `/coach/plan/1/session/${day}`,
  '/coach/plan/new', '/coach/plan/replan', '/data', '/data/sources', '/data/import', '/settings', '/auth/login', '/welcome', '/landing',
];
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, locale: 'ko-KR' });
const page = await ctx.newPage();
let bad = 0;
let small = 0;
for (const r of ROUTES) {
  await page.goto(`${BASE}/v2${r}`, { waitUntil: 'networkidle', timeout: 15000 }).catch((e) => console.log('nav', r, e.message.split('\n')[0]));
  await page.waitForTimeout(1200);
  const found = await page.evaluate(() => {
    const rs = [...document.querySelectorAll('button, a[href], [role=button], summary')]
      .map((e) => [e, e.getBoundingClientRect()]).filter(([, q]) => q.width > 1 && q.height > 1);
    return rs.filter(([, q]) => q.height < 23.5 || q.width < 23.5).map(([e, q]) => {
      const inText = getComputedStyle(e).display === 'inline'
        && [...e.parentElement.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim().length > 1);
      const cx = q.x + q.width / 2;
      const cy = q.y + q.height / 2;
      const crowded = rs.some(([o, p]) => o !== e && !o.contains(e) && !e.contains(o)
        && Math.hypot(Math.max(p.x - cx, 0, cx - p.right), Math.max(p.y - cy, 0, cy - p.bottom)) < 12);
      return { violation: crowded && !inText, w: Math.round(q.width), h: Math.round(q.height), text: (e.innerText || e.getAttribute('aria-label') || '').trim().slice(0, 30) };
    });
  });
  small += found.length;
  for (const f of found) {
    if (f.violation) bad++;
    console.log(f.violation ? 'FAIL' : 'small', r, `${f.w}x${f.h}`, JSON.stringify(f.text));
  }
}
console.log(`routes ${ROUTES.length} · under24 ${small} · violations ${bad}`);
await b.close();
process.exit(bad ? 1 : 0);
