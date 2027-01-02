// 연구실 페이지(lab/번호): 글과 표는 HTML 에 이미 들어 있고, 여기서는 클로버·한줄평처럼 바뀌는 것만 채운다.
(function(){
  const SB = 'https://ryikaxrcgfrgaczmmgnh.supabase.co', KEY = 'sb_publishable_-WzxQGfWdMzjXDok_tBiNg_w5W11MMX'; // index.html 과 같은 공개용 키
  const $ = id => document.getElementById(id), id = Number(document.body.dataset.lab);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;' }[c]));
  // 홈에서 로그인해 둔 정보. 기한이 지났으면 로그인하지 않은 것으로 본다 (새로 받는 일은 홈 화면이 한다)
  const token = (() => { try { const s = JSON.parse(localStorage.getItem('sb-ryikaxrcgfrgaczmmgnh-auth-token')); return s && s.expires_at * 1000 > Date.now() + 5000 ? s.access_token : null; } catch(e) { return null; } })();
  const rpc = (fn, body, auth) => fetch(SB + '/rest/v1/rpc/' + fn, { method: 'POST', headers: { apikey: KEY, 'Content-Type': 'application/json', ...(auth ? { Authorization: 'Bearer ' + auth } : {}) }, body: JSON.stringify(body || {}) })
    .then(r => r.ok ? r.json() : Promise.reject(r.status));
  const clover = (n, size) => {
    const L = 'M0 0C-1-2-9-4-9-9C-9-12-5-13-3-12C-1.5-11.3 0-10 0-8.5 0-10 1.5-11.3 3-12 5-13 9-12 9-9 9-4 1-2 0 0Z';
    return `<svg width="${size}" height="${size}" viewBox="-14 -14 28 28" aria-label="클로버 ${n}잎">` + [-45,45,135,225].map((r, i) =>
      `<path d="${L}" transform="rotate(${r})" fill="${i < n ? '#16a34a' : '#e2e8f0'}" stroke="#fff" stroke-width=".8"/>`).join('') + '<circle r="1.8" fill="#14532d"/></svg>';
  };

  // 로그인한 사람에게는 로그인 버튼 대신 내 캘린더를 보여 준다
  try {
    if(localStorage.getItem('sb-ryikaxrcgfrgaczmmgnh-auth-token')) document.querySelector('.lab-nav-right').innerHTML = '<a class="btn-login" href="/dashboard">내 캘린더</a>';
  } catch(e) {}

  // 연구실 저장: 홈의 클로버 지수 화면과 같은 저장소를 쓴다
  const save = $('lab-save');
  const saved = () => { try { const a = JSON.parse(localStorage.getItem('clv_saved_labs') || '[]'); return Array.isArray(a) ? a : []; } catch(e) { return []; } };
  const paint = () => { const on = saved().includes(id); save.classList.toggle('on', on); save.setAttribute('aria-pressed', on); save.textContent = '🔖 ' + (on ? '저장했어요' : '연구실 저장'); };
  save.onclick = () => { const a = saved(), i = a.indexOf(id); if(i < 0) a.push(id); else a.splice(i, 1); try { localStorage.setItem('clv_saved_labs', JSON.stringify(a)); } catch(e) {} paint(); };
  paint();

  // 많이 인용된 논문 · 최신 논문
  document.querySelectorAll('[data-papers]').forEach(b => b.onclick = () => {
    document.querySelectorAll('[data-papers]').forEach(x => x.classList.toggle('on', x === b));
    ['top', 'new'].forEach(k => { $('lab-p-' + k).hidden = k !== b.dataset.papers; });
  });

  // 한줄평: 로그인하지 않으면 최근 2개의 앞부분만 보인다 (서버의 clover_comments_public 과 같은 기준)
  const PEEK = 2, CUT = 40;
  const comments = (list, full) => {
    if(!list.length) return '';
    const all = Math.max(list.length, Number(list[0].total) || 0);
    const show = full ? list : list.slice(0, PEEK).map(c => ({ ...c, body: [...c.body].length > CUT + 1 ? [...c.body].slice(0, CUT).join('').trim() + '…' : c.body }));
    const more = !full && (all > show.length || show.some(c => c.body.endsWith('…')));
    return '<div class="clv-cmts"><div class="clv-cmts-h">💬 한줄평</div>' + show.map(c =>
      `<div class="clv-cmt"><span>${c.voter_group ? `<span class="clv-cmt-who">${esc(c.voter_group)}</span>` : ''}“${esc(c.body)}”</span></div>`).join('') + '</div>'
      + (more ? `<div class="lab-gate"><b>한줄평 전체는 로그인하면 볼 수 있어요</b>가입은 무료예요.<br><a href="/?open=login#lab-${id}" rel="nofollow">로그인하고 전체 보기</a></div>` : '');
  };
  const vote = `<a class="lp-more" href="/?open=vote#lab-${id}" rel="nofollow">🍀 이 연구실 후기 남기기</a>`;

  // 클로버 평균은 서버가 공개 기준을 넘긴 연구실만 보내 준다
  rpc('clover_lab_detail', { p_lab: id }).then(async rows => {
    const d = rows && rows[0];
    if(!d || d.total == null){   // 페이지를 만든 뒤 공개 기준 아래로 내려갔으면 점수를 지운다
      if(document.querySelector('#lab-clv .n')){
        $('lab-clv').innerHTML = clover(2, 56) + '<b>클로버가 자라는 중이에요</b>';
        $('lab-clv-body').innerHTML = '<div class="lp-wait">지금은 공개된 후기가 없어요.</div>' + vote;
      }
      return;
    }
    const total = Number(d.total);
    $('lab-clv').innerHTML = clover(Math.round(total), 56) + `<b class="n">${total.toFixed(1)}</b><span>클로버 지수 (4점 만점)</span>`;
    const items = [['pay','인건비'], ['guide','지도'], ['mood','분위기'], ['balance','워라밸']];
    let full = !!token;
    const got = await rpc('clover_comments_public', {}, token).catch(() => { full = false; return token ? rpc('clover_comments_public').catch(() => []) : []; });
    $('lab-clv-body').innerHTML = '<div class="lp-card">' + items.map(([k, t]) => `<div class="clv-row"><span>${t}</span>${clover(Math.round(Number(d[k])), 20)}<b>${Number(d[k]).toFixed(1)}</b></div>`).join('')
      + comments(got.filter(c => c.lab_id === id), full) + '</div>' + vote;
  }).catch(() => {});
})();
