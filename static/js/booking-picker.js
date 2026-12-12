/* SLot v3: a deliberate, keyboard-friendly time wheel. The server receives
   ordinary ModelForm start/end fields and independently validates them. */
(() => {
  const form = document.getElementById('booking-form');
  if (!form) return;
  const startInput = form.querySelector('[name="start"]');
  const endInput = form.querySelector('[name="end"]');
  const strips = document.getElementById('booking-day-choices');
  const summary = document.getElementById('booking-time-summary');
  const warning = document.getElementById('time-picker-warning');
  const submit = document.getElementById('submit-booking');
  if (!startInput || !endInput || !strips || !summary) return;
  document.documentElement.classList.add('js-enabled');

  const intervalOptions = [30, 60, 90, 120, 180, 240, 360];
  const hours = Array.from({length:12}, (_, i) => i + 8);
  const minutes = [0, 15, 30, 45];
  const two = n => String(n).padStart(2, '0');
  const stamp = d => `${d.getFullYear()}-${two(d.getMonth()+1)}-${two(d.getDate())}`;
  const localDate = value => {
    const m = String(value || '').match(/^(\d{4})-(\d\d)-(\d\d)/);
    return m ? new Date(+m[1], +m[2]-1, +m[3], 12) : new Date();
  };
  const initialStart = startInput.value;
  const initialEnd = endInput.value;
  let chosenDate = localDate(initialStart);
  let startHour = +(initialStart.match(/T(\d\d):/) || [0, '10'])[1];
  let startMinute = +(initialStart.match(/T\d\d:(\d\d)/) || [0, '00'])[1];
  let duration = 60;
  if (initialStart && initialEnd) {
    const a = new Date(initialStart), b = new Date(initialEnd);
    const difference = Math.round((b - a) / 60000);
    if (difference > 0 && difference <= 12 * 60 && difference % 15 === 0) {
      duration = difference;
      if (!intervalOptions.includes(duration)) intervalOptions.push(duration);
    }
  }
  startHour = Math.max(8, Math.min(19, startHour));
  startMinute = minutes.reduce((a,b) => Math.abs(b-startMinute) < Math.abs(a-startMinute) ? b : a, 0);
  intervalOptions.sort((a,b) => a-b);

  const weekStart = d => {
    const c = new Date(d.getFullYear(), d.getMonth(), d.getDate(), 12);
    c.setDate(c.getDate() - (c.getDay()+6)%7);
    return c;
  };
  let monday = weekStart(chosenDate);
  const fmtDay = new Intl.DateTimeFormat('ru-RU', {weekday:'short'});
  const fmtMonth = new Intl.DateTimeFormat('ru-RU', {month:'short'});
  const displayDate = new Intl.DateTimeFormat('ru-RU', {day:'numeric', month:'long'});

  function renderDays() {
    strips.textContent = '';
    for (let i=0;i<7;i++) {
      const d = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate()+i, 12);
      const active = stamp(d) === stamp(chosenDate);
      const btn = document.createElement('button');
      btn.type = 'button'; btn.className = 'day-choice' + (active ? ' selected' : '');
      btn.setAttribute('aria-pressed', String(active));
      btn.innerHTML = `<span>${fmtDay.format(d)}</span><strong>${two(d.getDate())}</strong><small>${fmtMonth.format(d)}</small>`;
      btn.addEventListener('click', () => { chosenDate = d; renderDays(); refresh(); });
      strips.appendChild(btn);
    }
    const end = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate()+6, 12);
    document.getElementById('booking-week-label').textContent =
      `${two(monday.getDate())}.${two(monday.getMonth()+1)} — ${two(end.getDate())}.${two(end.getMonth()+1)}`;
  }
  const selections = {hour:() => startHour, minute:() => startMinute, duration:() => duration};
  const options = {hour:hours, minute:minutes, duration:intervalOptions};
  const label = (kind,value) => kind === 'duration'
    ? (value < 60 ? `${value} мин` : (value%60 ? `${Math.floor(value/60)} ч ${value%60} мин` : `${value/60} ч`))
    : two(value);
  const lists = Object.fromEntries(['hour','minute','duration'].map(kind => [kind, document.querySelector(`.wheel-list[data-kind="${kind}"]`)]));
  const timers = {};

  function setValue(kind, value) {
    if (kind==='hour') startHour=value;
    if (kind==='minute') startMinute=value;
    if (kind==='duration') duration=value;
    for (const k of Object.keys(lists)) sync(k, k===kind);
    refresh();
  }
  function sync(kind, animate=false) {
    const list = lists[kind];
    const value = selections[kind]();
    const index = options[kind].indexOf(value);
    if (!list || index < 0) return;
    list.querySelectorAll('button').forEach(btn => {
      const active = +btn.dataset.value===value;
      btn.classList.toggle('selected',active);
      btn.setAttribute('aria-pressed', String(active));
    });
    list.scrollTo({top:index*48,behavior:animate?'smooth':'instant'});
  }
  for (const [kind,list] of Object.entries(lists)) {
    if (!list) continue;
    options[kind].forEach(value => {
      const btn = document.createElement('button');
      btn.type='button';btn.dataset.value=String(value);btn.textContent=label(kind,value);
      btn.addEventListener('click', () => setValue(kind,value));
      list.appendChild(btn);
    });
    list.addEventListener('scroll', () => {
      clearTimeout(timers[kind]);
      timers[kind] = setTimeout(() => {
        const index = Math.max(0,Math.min(options[kind].length-1,Math.round(list.scrollTop/48)));
        if (options[kind][index] !== selections[kind]()) setValue(kind,options[kind][index]);
      },110);
    },{passive:true});
    list.addEventListener('keydown', e => {
      if (!['ArrowUp','ArrowDown'].includes(e.key)) return;
      e.preventDefault();
      const index = options[kind].indexOf(selections[kind]());
      const next = Math.max(0,Math.min(options[kind].length-1,index + (e.key==='ArrowDown'?1:-1)));
      setValue(kind,options[kind][next]);
    });
  }
  function refresh() {
    // Construct local wall-clock datetimes; Django interprets these as Moscow time.
    const a = new Date(chosenDate.getFullYear(),chosenDate.getMonth(),chosenDate.getDate(),startHour,startMinute);
    const b = new Date(a.getTime()+duration*60000);
    const hhmm = d => `${two(d.getHours())}:${two(d.getMinutes())}`;
    const fmt = d => `${stamp(d)}T${hhmm(d)}`;
    startInput.value = fmt(a); endInput.value = fmt(b);
    const permitted = stamp(a)===stamp(b) && b.getHours()*60 + b.getMinutes() <= 20*60;
    summary.textContent = `${displayDate.format(a)} · ${hhmm(a)} — ${hhmm(b)} · ${label('duration',duration)}`;
    warning.hidden = permitted;
    if (!permitted) warning.textContent = 'Бронирование выходит за 20:00. Выберите более раннее начало или меньшую длительность.';
    submit.disabled = !permitted;
  }
  document.getElementById('booking-week-prev').addEventListener('click', () => {
    monday.setDate(monday.getDate()-7);chosenDate = new Date(monday);renderDays();refresh();
  });
  document.getElementById('booking-week-next').addEventListener('click', () => {
    monday.setDate(monday.getDate()+7);chosenDate = new Date(monday);renderDays();refresh();
  });
  renderDays();
  for (const kind of Object.keys(lists)) sync(kind,false);
  refresh();
})();
