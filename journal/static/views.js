function present(i) {
  return db[i] && (db[i].recorded || db[i].reflection?.trim() || db[i].r.some(Boolean) || db[i].t.some(x => x.trim()))
}

function draw(v, i) {
  view = v;
  d = i;
  $('nav').innerHTML = ['Today', 'Trends', 'Archive'].map((x, k) =>
    `<button class="${k===v?'on':''}" data-view="${k}" aria-pressed="${k===v}">${icon(k)}${x}</button>`).join('');
  $('#jump').textContent = v === 1 ? 'Back to today →' : 'View trends →'
  const heading = v ? ['', 'Trends', 'Archive'][v] :
    fmt(i, {weekday: 'long'}) + ', <span>' + fmt(i, {
      day: 'numeric',
      month: matchMedia('(max-width:730px)').matches ? 'short' : 'long',
      year: date(i).getUTCFullYear() === date(0).getUTCFullYear() ? undefined : 'numeric'
    }) + '</span>'
  main.innerHTML = `<div class=hero>${art}<h1>${heading}</h1></div>`
  if (!v) journal();
  else if (v === 1) trends();
  else archive();
  window.scrollTo(0, 0)
}

function journal() {
  let start = d - dow(d);
  let a = db[d] ??= {
    t: [''],
    r: [null, null, null]
  }
  main.innerHTML +=
    `<div class=week><button class=arrow aria-label="Previous week" data-date="${d-7}">${icon(3)}</button>` + Array
    .from({
      length: 7
    }, (_, k) => {
      let i = start + k;
      return `<button title="${full(i)}" class="${i===d?'sel ':''}${present(i)?'has':''}" ${i>0?'disabled':''} data-date="${i}" aria-pressed="${i===d}" aria-label="${full(i)}${present(i)?', has entry':''}">${fmt(i,{weekday:'short'}).slice(0,3)}<b>${date(i).getUTCDate()}</b></button>`
    }).join('') +
    `<button class=arrow aria-label="Next week" ${start+7>0?'disabled':''} data-date="${Math.min(d+7,0)}">${icon(4)}</button></div><div class=split><section><div class=between><h2>Journal</h2><small role=status id=status></small></div><div id=problem role=alert></div><div class=writing></div><div class="actions">
      <button class=add id="add"><span>+</span> Add a bullet</button>
      <button class="add reflect" aria-controls="reflection"></button>
    </div><div id="reflection"></div></section><aside><h2>Check-in</h2><div id=ratings></div></aside></div>`
  rows();
  ratings();
  reflection();
  feedback();
  $('#add').onclick = add
}

function reflection(open = !!db[d].reflection?.trim(), focus = false) {
  const button = $('.reflect'), area = $('#reflection')
  area.replaceChildren()
  button.setAttribute('aria-expanded', String(open))
  button.innerHTML = open
    ? '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M5 15l7-7 7 7"/></svg>Hide reflection'
    : icon(0) + (db[d].reflection?.trim() ? 'Show reflection' : 'Add a reflection')
  button.onclick = () => reflection(!open, !open)
  if (!open) return

  const input = document.createElement('textarea')
  input.className = 'note'
  input.setAttribute('aria-label', 'Reflection')
  input.placeholder = 'Anything else on your mind?'
  input.rows = 1
  input.autocomplete = 'off'
  input.spellcheck = false
  input.value = db[d].reflection || ''
  input.oninput = () => {
    db[d].reflection = input.value
    size(input)
    mark()
  }
  area.append(input)
  size(input)
  if (focus) input.focus()
}

function size(e) {
  e.style.height = 'auto';
  e.style.height = (e.scrollHeight + e.offsetHeight - e.clientHeight) + 'px'
}

function rows(f, pos) {
  let box = $('.writing'),
    a = db[d].t;
  box.replaceChildren();
  a.forEach((s, k) => {
    let b = document.createElement('div'),
      e = document.createElement('textarea');
    b.className = 'bullet';
    e.rows = 1;
    e.spellcheck = false;
    e.autocomplete = 'off';
    e.value = s;
    e.placeholder = 'Write a thought…';
    e.setAttribute('aria-label', 'Bullet ' + (k + 1));
    b.append(e);
    box.append(b);
    size(e);
    e.oninput = () => {
      a[k] = e.value;
      size(e);
      mark()
    };
    e.onbeforeinput = ev => {
      if (!ev.isComposing && ev.cancelable) {
        if (ev.inputType === "insertLineBreak" && !shiftReturn) e.onkeydown({
          key: "Enter",
          preventDefault: () => ev.preventDefault()
        })
        if (ev.inputType === "deleteContentBackward" && e.selectionEnd === 0) e.onkeydown({
          key: "Backspace",
          preventDefault: () => ev.preventDefault()
        })
      }
    };
    e.onkeydown = ev => {
      if (ev.isComposing || ev.keyCode === 229) return;
      shiftReturn = ev.shiftKey && ev.key === 'Enter';
      if (ev.key === 'Enter' && !ev.shiftKey) {
        ev.preventDefault();
        a.splice(k, 1, e.value.slice(0, e.selectionStart), e.value.slice(e.selectionEnd));
        rows(k + 1, 0);
        mark()
      } else if (ev.key === 'Backspace' && k && e.selectionEnd === 0) {
        ev.preventDefault();
        let p = a[k - 1].length;
        a[k - 1] += a.splice(k, 1)[0];
        rows(k - 1, p);
        mark()
      }
    }
  });
  if (f != null) {
    let e = box.children[f].firstChild;
    e.focus();
    e.setSelectionRange(pos, pos)
  }
}

function add() {
  let t = db[d].t;
  if (t.at(-1).trim()) {
    t.push('');
    mark()
  }
  rows(t.length - 1, 0)
}
window.onresize = () => document.querySelectorAll('textarea').forEach(size)

function ratings() {
  $('#ratings').innerHTML = names.map((n, j) => {
    let r = db[d].r[j];
    return `<div class=rating style="--c:${r?ramp[r]:col[j]}"><div class=between><span>${icon(5+j)}${n}</span><small>${words[j][r-1]||'—'}</small></div><div class=scale>${words[j].map((w,k)=>`<button aria-label="${n} ${k+1} · ${w}" title="${w}" aria-pressed="${r===k+1}" data-metric="${j}" data-rating="${k+1}">${k+1}</button>`).join('')}</div></div>`
  }).join('')
}

function setRating(j, k) {
  let r = db[d].r;
  r[j] = r[j] === k ? null : k;
  ratings();
  mark();
  $('.rating:nth-child(' + (j + 1) + ') .scale button:nth-child(' + k + ')').focus({
    preventScroll: true
  })
}

function trends() {
  let first = 1 - range,
    days = Array.from({
      length: range
    }, (_, k) => first + k),
    stamp = i => fmt(i, {
      day: 'numeric',
      month: 'short',
      year: 'numeric'
    });
  main.innerHTML +=
    `<div class="between period"><span class=quiet>${stamp(first)} – ${stamp(0)}</span><div class=ctrl>${[30,90,365].map(x=>`<button class="${range===x?'on':''}" aria-pressed="${range===x}" data-range="${x}">${x} days</button>`).join('')}</div></div>` +
    names.map((n, j) => {
      let vals = days.map(i => db[i]?.r[j]).filter(Boolean),
        avg = vals.length ? (vals.reduce((a, b) => a + b) / vals.length).toFixed(1) : '—',
        shade = v => 'background:' + ramp[v || 0];
      return `<div class=metric style="--c:${col[j]}"><div class=between><h2>${icon(j+5)}${n}</h2><span><strong>${avg}</strong><small> / 5 average</small></span></div><div class=maps><div class=map style="grid-template-columns:repeat(${Math.ceil((range+dow(first))/7)},1fr)">${'<i></i>'.repeat(dow(first))}${days.map(i=>{let v=db[i]?.r[j],t=full(i)+' · '+n+' '+(v?v+' · '+words[j][v-1]:'unrated');return `<button style="${shade(v)}" aria-label="${t}" title="${t}" data-date="${i}"></button>`}).join('')}</div></div><div class=between><small>${vals.length} days rated</small><small class=legend><i style="background:#292b36"></i> Unset　${[1,2,3,4,5].map(x=>'<b style="'+shade(x)+'">'+x+'</b>').join('')}</small></div></div>`
    }).join('');
  document.querySelectorAll('.maps').forEach(m => m.scrollLeft = m.scrollWidth)
}
