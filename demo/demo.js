// Read-only demo for GitHub Pages. Answers the app's API requests from
// data.json, which demo/build.py recorded from the real backend with the
// demo data. Anything that would change data is refused with a message.
(function () {
  const data = fetch('data.json').then(r => r.json());
  const realFetch = window.fetch.bind(window);
  const READ_ONLY = 'This is a read-only demo, so changes aren\'t saved. Run Placewise locally to try this (see the README).';

  const reply = (body, status = 200) =>
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

  function roleOf(headers) {
    const auth = (headers && (headers.Authorization || headers.authorization)) || '';
    const m = /Bearer demo-(\w+)/.exec(auth);
    return m ? m[1] : 'public';
  }

  // Search, status filter and paging for the admin lists, done here instead
  // of by the server.
  function filterList(items, params) {
    let list = items;
    const search = (params.get('search') || '').trim().toLowerCase();
    if (search) list = list.filter(x => JSON.stringify(x).toLowerCase().includes(search));
    const status = params.get('status');
    if (status) {
      list = list.filter(x => {
        if ('approval_status' in x) return x.approval_status === status;
        if (status === 'active' || status === 'blacklisted') return x.is_active === (status === 'active');
        return x.status === status;
      });
    }
    if (!params.has('page')) return list;
    const perPage = Math.min(100, Math.max(1, parseInt(params.get('per_page'), 10) || 25));
    const page = Math.max(1, parseInt(params.get('page'), 10) || 1);
    return {
      items: list.slice((page - 1) * perPage, page * perPage),
      total: list.length, page, per_page: perPage, pages: Math.ceil(list.length / perPage),
    };
  }

  window.fetch = async function (input, init = {}) {
    const raw = typeof input === 'string' ? input : input.url;
    const i = raw.indexOf('/api/');
    if (i === -1) return realFetch(input, init);
    const url = new URL(raw.slice(i), location.origin);
    const method = (init.method || 'GET').toUpperCase();
    const d = await data;

    if (url.pathname === '/api/auth/login' && method === 'POST') {
      const { email = '', password = '' } = JSON.parse(init.body || '{}');
      const login = Object.values(d.logins).find(l => l.email === email.trim().toLowerCase() && l.password === password);
      if (!login) return reply({ error: 'In this demo, sign in with one of the accounts in the banner above.' }, 400);
      const { email: _e, password: _p, ...body } = login;
      return reply(body);
    }
    if (url.pathname === '/api/auth/refresh') return reply({ access_token: 'demo-' + roleOf(init.headers) });
    if (method !== 'GET') return reply({ error: READ_ONLY, message: READ_ONLY }, 403);

    const role = roleOf(init.headers);
    const key = role + ' ' + url.pathname;
    const hit = d.responses[key] || d.responses['public ' + url.pathname];
    if (!hit) return reply({ error: 'Not part of the demo data.' }, 404);
    const [status, body] = hit;
    return reply(Array.isArray(body) && url.search ? filterList(body, url.searchParams) : body, status);
  };

  function signIn(login) {
    localStorage.setItem('token', login.access_token);
    localStorage.setItem('refresh_token', login.refresh_token);
    localStorage.setItem('role', login.role);
    localStorage.setItem('user_id', login.user_id);
    location.hash = '#/' + login.role + '/dashboard';
    location.reload();
  }

  document.addEventListener('DOMContentLoaded', async () => {
    const d = await data;
    const bar = document.createElement('div');
    bar.style.cssText = 'background:#2A4737;color:#F0F7F4;font-size:14px;padding:8px 12px;text-align:center;';
    bar.append('Demo with made-up data, read-only. Sign in as: ');
    for (const [role, label] of [['student', 'Student'], ['company', 'Recruiter'], ['admin', 'Placement admin']]) {
      const b = document.createElement('button');
      b.textContent = label;
      b.style.cssText = 'margin:0 4px;padding:2px 10px;border:1px solid #F0F7F4;border-radius:4px;background:transparent;color:inherit;';
      b.addEventListener('click', () => signIn(d.logins[role]));
      bar.append(b);
    }
    const link = document.createElement('a');
    link.href = 'https://github.com/PixelCode01/placewise2';
    link.textContent = 'Source';
    link.style.cssText = 'color:inherit;margin-left:8px;text-decoration:underline;';
    bar.append(link);
    document.body.prepend(bar);
  });
})();
