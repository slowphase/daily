'use strict'
const $ = s => document.querySelector(s),
  main = $('main'),
  day = 86400000
let base, view, d, db = {},
  range = 90,
  dirty = false,
  saving, timer, failed = 0,
  loading = false,
  shiftReturn = false
const date = i => new Date(base + i * day),
  iso = i => date(i).toISOString().slice(0, 10)
const fmt = (i, o) => date(i).toLocaleDateString('en-AU', {
  timeZone: 'UTC',
  ...o
})
const full = i => fmt(i, {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  year: 'numeric'
})
const dow = i => (date(i).getUTCDay() + 6) % 7,
  offset = s => (Date.parse(s + 'T00:00:00Z') - base) / day
const dialog = $('dialog'),
  detail = $('#detail')

function node(tag, text, parent, action) {
  const el = document.createElement(tag)
  el.textContent = text
  if (action) el.onclick = action
  parent.append(el)
  return el
}
async function api(url, body, method = 'POST') {
  const res = await fetch(url, {
    method: body ? method : 'GET',
    body: JSON.stringify(body),
    headers: {
      'Content-Type': 'application/json',
      'X-Daily': '1'
    },
    redirect: 'error',
    signal: AbortSignal.timeout(15000)
  })
  if (res.status === 401 && url !== '/login') lock()
  if (!res.ok) throw res.status
  if (res.status === 204) return
  return res.json()
}

function draft(value) {
  try {
    if (value === null) sessionStorage.removeItem(draftKey)
    else if (value) sessionStorage.setItem(draftKey, JSON.stringify(value))
    else return JSON.parse(sessionStorage.getItem(draftKey))
  } catch {} // Keep the in-memory editor and navigation guard if storage is unavailable.
}

function feedback() {
  const problem = $('#problem')
  if (!problem) return
  const status = $('#status')
  status.textContent = failed ? 'Save failed' : saving ? 'Saving…' : dirty ? 'Unsaved' : db[d].revision ?
    '✓ Saved' : 'New entry'
  $('#history').hidden = !db[d].revision
  problem.replaceChildren()
  if (failed) {
    problem.textContent = failed === 409 ? 'Another window saved changes. Your draft is here. ' :
      'Couldn’t save. Keep this page open. '
    if (failed === 409) node('button', 'Review', problem, review)
    else node('button', 'Retry', problem, flush)
  }
}

function mark() {
  dirty = true
  draft({
    day: iso(d),
    entry: db[d]
  })
  $('.sel').classList.toggle('has', present(d))
  clearTimeout(timer)
  if (failed !== 409) {
    failed = 0;
    timer = setTimeout(flush, 550)
  }
  feedback()
}
function edit({revision, t, r, reflection = ''}) {
  return {revision, t, r, reflection: reflection.trim() ? reflection : ''}
}

async function drain() {
  while (dirty && !failed) {
    const {revision} = db[d]
    const body = JSON.stringify(edit(db[d]))
    try {
      const saved = await api('/entry/' + iso(d), JSON.parse(body), 'PUT')
      if (saved.revision !== revision + 1) throw Error()
      dirty = JSON.stringify(edit(db[d])) !== body
      db[d].revision = saved.revision
      draft(dirty ? {
        day: iso(d),
        entry: db[d]
      } : null)
    } catch (err) {
      failed = err === 409 ? 409 : 1
    }
  }
}
async function flush() {
  clearTimeout(timer)
  if (!dirty || failed === 409) return !dirty
  if (!saving) {
    failed = 0
    saving = drain().finally(() => {
      saving = null;
      feedback()
    })
    feedback()
  }
  await saving
  return !dirty
}
async function go(v, i = 0, restore = null, expected = null) {
  if (loading) return
  if (view === undefined && pending) {
    v = 0;
    restore = pending.entry;
    expected = pending.day
  }
  loading = true
  const target = expected || (i ? iso(i) : null)
  try {
    if (!await flush()) return
    main.inert = true;
    $('#history').disabled = true
    const cal = await api('/calendar')
    const key = target || cal.today
    const entry = v ? null : await api('/entry/' + key)
    base = Date.parse(cal.today + 'T00:00:00Z')
    db = {}
    for (const [s, r] of Object.entries(cal.days)) db[offset(s)] = {
      r,
      recorded: true,
      t: []
    }
    const index = offset(key)
    if (!v) db[index] = entry
    $('#alert').replaceChildren()
    $('#history').hidden = true
    zone = cal.timezone
    draw(v, index)
    pending = null
    // Drafts from before reflections existed cannot intentionally clear one.
    if (restore) restore.reflection ??= entry.reflection
    if (restore && JSON.stringify(edit(entry)) === JSON.stringify(edit({...restore, revision: entry.revision}))) {
      draft(null)
    } else if (restore) {
      if (restore.revision !== entry.revision) failed = 409
      db[index] = restore
      rows();
      ratings();
      reflection();
      mark()
    }
  } catch {
    $('#alert').textContent = 'Couldn’t open the journal. '
    node('button', 'Retry', $('#alert'), () => go(v, i, restore, expected))
  } finally {
    main.inert = false;
    loading = false;
    $("#history").disabled = false
  }
}

function modal(title) {
  $('dialog h2').textContent = title
  detail.replaceChildren()
  dialog.showModal()
}

function preview(e, parent) {
  const box = node('article', '', parent)
  node('small', names.map((n, j) => n + ' ' + (e.r[j] || '–')).join(' · '), box)
  for (const s of e.t)
    if (s) node('p', '• ' + s, box)
  if (e.reflection?.trim()) node('p', e.reflection, box).className = 'excerpt'
  return box
}

function replaceEntry(e, revision) {
  db[d] = {
    revision,
    r: e.r,
    t: e.t,
    reflection: e.reflection
  }
  rows();
  ratings();
  reflection();
  failed = 0;
  mark();
  dialog.close();
  flush()
}
async function review() {
  modal('Review changes')
  try {
    const key = iso(d),
      other = await api('/entry/' + key)
    if (!dialog.open || $('dialog h2').textContent !== 'Review changes' || iso(d) !== key) return
    node('p', 'Saved version', detail);
    preview(other, detail)
    node('p', 'Your draft', detail);
    preview(db[d], detail)
    node('button', 'Save my draft as a new revision', detail, () => replaceEntry(db[d], other.revision))
    node('button', 'Discard draft and use saved', detail, () => {
      db[d] = other;
      dirty = false;
      failed = 0;
      draft(null);
      dialog.close();
      rows();
      ratings();
      reflection();
      feedback()
      $('.sel').classList.toggle('has', present(d))
    })
  } catch {
    detail.textContent = 'Couldn’t load the saved version. Your draft is still here.'
  }
}
$('#close').onclick = () => dialog.close()
$('#history').onclick = async () => {
  modal('History')
  const key = iso(d)
  async function page(before = '') {
    try {
      const entries = await api('/history/' + key + before)
      if (!dialog.open || $('dialog h2').textContent !== 'History' || iso(d) !== key) return
      if (!entries.length) node('p', 'No earlier revisions.', detail)
      for (const e of entries) {
        const when = new Date(e.modified).toLocaleString('en-AU', {
          timeZone: zone
        })
        node('p', when + ' · Revision ' + e.revision, detail)
        const box = preview(e, detail)
        if (e.revision !== db[d].revision) node('button', 'Restore as new revision', box, () => {
          if (!dirty) replaceEntry(e, db[d].revision)
          else node('p', 'Save the current draft first.', box)
        })
      }
      if (entries.length === 10) node('button', 'Older revisions', detail, ev => {
        ev.target.remove();
        page('?before=' + entries.at(-1).revision)
      })
    } catch {
      node('p', 'Couldn’t open history. Try again.', detail)
    }
  }
  page()
}
$('#export').onclick = async () => {
  if (loading || !await flush()) return
  modal('Export')
  node('p', 'Private, unencrypted files. Save somewhere secure outside Google Drive.', detail)
  for (const [kind, label] of [
      ['json', 'JSON · all revisions'],
      ['md', 'Markdown · latest entries']
    ]) {
    const a = node('a', label, node('p', '', detail))
    a.href = '/export/' + kind;
    a.download = 'daily.' + kind
  }
}

function archive() {
  main.insertAdjacentHTML('beforeend',
    '<div class=filters><input type=search autocomplete=off aria-label="Search entries" placeholder="Search entries…"><select aria-label="Filter by month"><option value="">All months</option></select></div><div class=archive></div>'
    )
  const input = $('input[type=search]'),
    select = $('select'),
    box = $('.archive')
  const months = new Set(Object.keys(db).map(i => iso(+i).slice(0, 7)).sort().reverse())
  for (const m of months) node('option', fmt(offset(m + '-01'), {
    month: 'long',
    year: 'numeric'
  }), select).value = m
  let serial = 0,
    delay
  async function list(before = '') {
    const current = ++serial
    if (!before) box.replaceChildren()
    try {
      const result = await api('/archive', {
        q: input.value,
        month: select.value,
        before
      })
      if (current !== serial || !box.isConnected) return
      if (!result.entries.length && !before) node('p', months.size || input.value ? 'No matching entries' :
        'No entries yet', box).className = 'quiet'
      for (const e of result.entries) {
        const i = offset(e.day),
          btn = node('button', '', box)
        btn.className = 'entry';
        btn.dataset.date = i
        const heading = node('div', '', btn);
        heading.className = 'between'
        node('h2', full(i), heading)
        const row = node('div', '', heading);
        row.className = 'row'
        names.forEach((n, j) => node('small', n + ' ' + (e.r[j] || '–'), row).style.color = ramp[e.r[j]] ||
          'var(--dim)')
        for (const s of e.t.filter(Boolean).slice(0, 4)) node('p', '• ' + (s.length > 350 ? s.slice(0, 350) +
          '…' : s), btn)
        if (e.reflection) node('p', e.reflection, btn).className = 'excerpt'
      }
      if (result.more) node('button', 'Show older entries ↓', box, ev => {
        ev.target.remove();
        list(result.entries.at(-1).day)
      }).className = 'more'
    } catch {
      if (current === serial) node('button', 'Couldn’t load entries · Retry', box, ev => {
        ev.target.remove();
        list(before)
      })
    }
  }
  input.oninput = select.onchange = () => {
    serial++;
    clearTimeout(delay);
    box.replaceChildren();
    delay = setTimeout(() => list(), 160)
  }
  list()
}
document.addEventListener('click', ev => {
  const b = ev.target.closest('button')
  if (!b || b.disabled) return
  const x = b.dataset
  if ('view' in x) go(+x.view)
  if ('date' in x) go(0, +x.date, null, iso(+x.date))
  if (x.rating) setRating(+x.metric, +x.rating)
  if (x.range) {
    range = +x.range;
    go(1)
  }
})
$('#jump').onclick = () => go(view === 1 ? 0 : 1)
window.addEventListener('beforeunload', e => {
  if (dirty) {
    e.preventDefault();
    e.returnValue = true
  }
})
window.addEventListener('online', () => {
  if (dirty) flush()
})
window.addEventListener('keyup', () => shiftReturn = false)
async function tick() {
  if (!unlocked || document.hidden || loading || dialog.open || view == null) return
  if (new Intl.DateTimeFormat('sv-SE', {
      timeZone: zone
    }).format(new Date()) !== iso(0)) {
    if (dirty || document.activeElement?.matches('textarea,input,select') || view === 2) {
      $('#alert').textContent = 'A new day has started. '
      node('button', 'Open today', $('#alert'), () => go(0))
    } else go(view, d)
  }
}
setInterval(tick, 30000)
document.addEventListener('visibilitychange', () => document.hidden ? (!failed && flush()) : tick())
let pending, draftKey, zone = 'UTC', unlocked = false, expires
const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('daily-session') : null
$('#signin .hero').insertAdjacentHTML('beforeend', art)

function lock(message = '') {
  unlocked = false
  clearTimeout(expires)
  clearTimeout(timer)
  dialog.close()
  document.body.classList.add('locked')
  $('#notice').textContent = message
  $('#pass').value = ''
}

async function unlock() {
  try {
    const session = await api('/session')
    const key = 'daily-draft-' + session.instance
    if (draftKey && key !== draftKey) {
      lock('The journal has changed. Reload to open it.')
      return
    }
    draftKey = key
    $('#logout').hidden = !session.localLogin
    unlocked = true
    document.body.classList.remove('locked')
    if (view === undefined) {
      pending = draft()
      await go(0, 0, pending?.entry, pending?.day)
    } else if (dirty && failed !== 409) await flush()
    if (session.localLogin) watchSession()
  } catch (e) {
    lock(e === 401 ? '' : 'Couldn’t connect. Please reload.')
  }
}

async function watchSession() {
  clearTimeout(expires)
  if (!unlocked) return
  try { await api('/session') } catch {}
  if (unlocked) expires = setTimeout(watchSession, 60000)
}

$('#signin').onsubmit = async e => {
  e.preventDefault()
  const button = $('#signin button')
  button.disabled = true
  try {
    await api('/login', {password: $('#pass').value})
    $('#pass').value = ''
    await unlock()
  } catch (code) {
    lock(code === 429 ? 'Please wait a minute before trying again.' :
      code === 401 ? 'Incorrect passphrase.' : 'Couldn’t sign in. Check the connection and site address.')
  } finally { button.disabled = false }
}

$('#logout').onclick = async () => {
  if (!await flush()) return
  main.inert = true
  try {
    await api('/logout', {})
    draft(null)
    channel?.postMessage('logout')
    lock()
    location.reload()
  } catch {
    $('#alert').textContent = 'Couldn’t confirm sign out. Please try again.'
  } finally { main.inert = false }
}
if (channel) channel.onmessage = () => lock()
window.addEventListener('pageshow', e => { if (e.persisted) { lock(); unlock() } })
document.addEventListener('visibilitychange', () => {
  if (!document.hidden && unlocked && !$('#logout').hidden) watchSession()
})
unlock().finally(() => { $("#pass").disabled = false })
