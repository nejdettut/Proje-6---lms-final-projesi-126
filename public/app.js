'use strict';

/* ---------- oturum ---------- */
const memory = {};
const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return memory[k] || null; } },
  set(k, v) { memory[k] = v; try { localStorage.setItem(k, v); } catch { /* gizli mod */ } },
  del(k) { delete memory[k]; try { localStorage.removeItem(k); } catch { /* gizli mod */ } },
};
const state = { token: store.get('lms_token'), user: null, courseId: null, lessonId: null, chat: [], draft: null };

/* ---------- yardımcılar ---------- */
const $ = (s) => document.querySelector(s);

// Güvenli DOM üretici: metinler her zaman metin düğümü olarak eklenir.
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (k === 'value' || v === null || v === undefined || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'class') el.className = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  el.append(...kids.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false));
  if (props && props.value !== undefined && props.value !== null) el.value = props.value;
  return el;
}

const LEVELS = { beginner: 'Başlangıç', intermediate: 'Orta', advanced: 'İleri' };
const STATUS = { published: 'Yayında', draft: 'Taslak', archived: 'Arşivlendi' };
const ROLES = { admin: 'Yönetici', instructor: 'Eğitmen', student: 'Öğrenci' };
const DIFFICULTY = { easy: 'Kolay', medium: 'Orta', hard: 'Zor' };
const MESSAGES = {
  'Invalid email or password.': 'E-posta veya şifre hatalı.',
  'An account with this email address already exists.': 'Bu e-posta ile kayıtlı bir hesap zaten var.',
  'Current password is incorrect.': 'Mevcut şifre hatalı.',
  'You are already enrolled in this course.': 'Bu kursa zaten kayıtlısınız.',
  'This user account has been deactivated.': 'Bu hesap devre dışı bırakılmış.',
  'This user account is deactivated.': 'Bu hesap devre dışı bırakılmış.',
  'Too many requests. Please wait before trying again.': 'Çok fazla istek. Lütfen biraz bekleyin.',
  'Administrators cannot deactivate their own account.': 'Yönetici kendi hesabını kapatamaz.',
  'You must be enrolled in this course to access its lessons.': 'Dersleri görmek için kursa kayıtlı olmalısınız.',
};

function toast(text, isError) {
  const el = h('div', { class: isError ? 'err' : '' }, text);
  $('#toast').append(el);
  setTimeout(() => el.remove(), 5000);
}

async function api(path, { method = 'GET', body, params } = {}) {
  const query = params ? new URLSearchParams(Object.entries(params).filter(([, v]) => v)).toString() : '';
  const headers = {};
  if (body) headers['Content-Type'] = 'application/json';
  const sentToken = state.token;
  if (sentToken) headers.Authorization = `Bearer ${sentToken}`;
  let res;
  try {
    res = await fetch(`/api/v1${path}${query ? `?${query}` : ''}`, { method, headers, body: body ? JSON.stringify(body) : undefined });
  } catch {
    throw new Error('Sunucuya bağlanılamadı.');
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    let detail = data && data.detail;
    if (Array.isArray(detail)) detail = detail.map((d) => `${(d.loc || []).slice(-1)[0] || ''}: ${d.msg}`).join(', ');
    // /users/me 401 = yanlış mevcut şifre; oturum hatası değil.
    if (res.status === 401 && sentToken && sentToken === state.token && path !== '/users/me') {
      clearSession();
      render();
      throw new Error('Oturum süreniz doldu. Lütfen yeniden giriş yapın.');
    }
    const error = new Error(MESSAGES[detail] || detail || `Beklenmeyen bir hata oluştu (${res.status}).`);
    error.status = res.status;
    throw error;
  }
  return data;
}

// Düğme/form işlemleri: çift tıklamayı engeller, hataları gösterir.
async function run(btn, fn) {
  if (btn) btn.disabled = true;
  try { await fn(); } catch (e) { toast(e.message, true); } finally { if (btn) btn.disabled = false; }
}
const onSubmit = (fn) => (e) => {
  e.preventDefault();
  const form = e.target;
  const data = Object.fromEntries(new FormData(form));
  run(e.submitter, () => fn(data, form));
};
const button = (label, fn, cls = '') => h('button', { type: 'button', class: cls, onclick: (e) => run(e.currentTarget, fn) }, label);
const field = (label, attrs = {}) => h('label', {}, label, attrs.rows ? h('textarea', attrs) : h('input', attrs));
const select = (label, options, attrs = {}) => h('label', {}, label,
  h('select', attrs, Object.entries(options).map(([v, t]) => h('option', { value: v }, t))));
// Sayısal kimlikli listeler için (sırayı korur).
const pick = (label, items, text, value, onchange) => h('label', {}, label,
  h('select', { value, onchange: (e) => onchange && onchange(e.target.value) }, items.map((i) => h('option', { value: i.id }, text(i)))));
const card = (...kids) => h('div', { class: 'card' }, ...kids);
const empty = (text) => h('div', { class: 'card muted' }, text);
const bar = (pct) => h('div', { class: 'bar', role: 'progressbar', 'aria-valuenow': Math.round(pct) }, h('i', { style: `width:${Math.min(Math.max(pct, 0), 100)}%` }));
const stat = (label, value) => h('div', { class: 'card stat' }, h('span', { class: 'muted' }, label), h('b', {}, String(value)));
const list = (title, items) => (items && items.length ? [h('h3', {}, title), h('ul', {}, items.map((i) => h('li', {}, i)))] : null);
const head = (title, sub) => [h('h1', {}, title), h('div', { class: 'muted' }, sub)];
const date = (v) => (v ? new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(v) ? v : `${v}Z`).toLocaleString('tr-TR') : '-');
const isHttp = (url) => /^https?:\/\//i.test(url || '');
const link = (label, url) => {
  if (!url) return null;
  return h('div', {}, `${label}: `, isHttp(url) ? h('a', { href: url, target: '_blank', rel: 'noopener noreferrer' }, url) : url);
};
const table = (headers, rows) => (rows.length
  ? h('div', { class: 'card scroll' }, h('table', {}, h('thead', {}, h('tr', {}, headers.map((c) => h('th', {}, c)))), h('tbody', {}, rows.map((r) => h('tr', {}, r.map((c) => h('td', {}, c instanceof Node ? c : String(c))))))))
  : empty('Kayıt bulunamadı.'));
const chart = (title, entries, max) => {
  const top = max || Math.max(1, ...entries.map(([, v]) => v));
  return card(h('h3', {}, title), entries.length
    ? entries.map(([k, v]) => h('div', {}, h('span', { class: 'muted' }, `${k}: ${max ? '%' : ''}${Math.round(v)}`), bar((v / top) * 100)))
    : h('div', { class: 'muted' }, 'Henüz veri yok.'));
};
function tabs(items) {
  const body = h('div');
  const nav = h('div', { class: 'tabs' });
  const show = (i) => {
    [...nav.children].forEach((b, n) => b.classList.toggle('on', n === i));
    const pane = h('div');
    body.replaceChildren(pane);
    Promise.resolve(items[i][1](pane, () => show(i))).catch((e) => toast(e.message, true));
  };
  nav.append(...items.map(([label], i) => h('button', { type: 'button', onclick: () => show(i) }, label)));
  show(0);
  return [nav, body];
}
function clearSession() {
  Object.assign(state, { token: null, user: null, courseId: null, lessonId: null, chat: [], draft: null });
  store.del('lms_token');
}

/* ---------- giriş / kayıt ---------- */
function authView(root) {
  const demo = h('div', { class: 'demo' });
  const email = h('input', { name: 'email', type: 'email', required: true, autocomplete: 'username' });
  const password = h('input', { name: 'password', type: 'password', required: true, autocomplete: 'current-password' });
  root.append(h('div', { class: 'auth' },
    h('h1', {}, '🎓 Yapay Zeka Destekli LMS'),
    h('p', { class: 'muted' }, 'Kişiselleştirilmiş eğitim, kurs yönetimi ve değerlendirme platformu'),
    tabs([
      ['Giriş Yap', (p) => p.append(card(h('form', {
        onsubmit: onSubmit(async (d) => {
          const res = await api('/auth/login', { method: 'POST', body: d });
          state.token = res.access_token;
          state.user = res.user;
          store.set('lms_token', state.token);
          history.replaceState(null, '', '#dashboard');
          render();
        }),
      }, h('label', {}, 'E-posta', email), h('label', {}, 'Şifre', password), h('button', { class: 'primary' }, 'Giriş Yap'))), demo)],
      ['Kayıt Ol', (p) => p.append(card(h('form', {
        onsubmit: onSubmit(async (d, form) => {
          if (d.password !== d.confirm) throw new Error('Şifreler eşleşmiyor.');
          await api('/auth/register', { method: 'POST', body: { full_name: d.full_name, email: d.email, password: d.password } });
          form.reset();
          toast('Kayıt tamamlandı! Şimdi "Giriş Yap" sekmesinden girebilirsiniz.');
        }),
      }, field('Ad Soyad', { name: 'full_name', required: true, minlength: 2 }),
      field('E-posta', { name: 'email', type: 'email', required: true }),
      field('Şifre (en az 8 karakter)', { name: 'password', type: 'password', required: true, minlength: 8, autocomplete: 'new-password' }),
      field('Şifre (tekrar)', { name: 'confirm', type: 'password', required: true, autocomplete: 'new-password' }),
      h('button', { class: 'primary' }, 'Öğrenci Hesabı Oluştur'))))],
    ])));
  api('/demo-accounts').then((accounts) => {
    if (!accounts.length) return;
    demo.append(card(h('h3', {}, 'Demo hesaplar'), accounts.map((a) => h('button', {
      type: 'button', onclick: () => { email.value = a.email; password.value = a.password; },
    }, `${a.role}: ${a.email} / ${a.password}`))));
  }).catch(() => {});
}

/* ---------- dashboard ---------- */
async function dashboard(root) {
  const { role, full_name: name } = state.user;
  root.append(...head(`Hoş geldiniz, ${name}`, 'Özetiniz'));
  if (role === 'admin') {
    const s = await api('/analytics/system');
    root.append(
      h('div', { class: 'stats' }, stat('Toplam kullanıcı', s.users.total), stat('Toplam kurs', s.courses.total), stat('Toplam kayıt', s.learning.total_enrollments), stat('AI istek sayısı', s.ai.total_requests)),
      h('h2', {}, 'Platform dağılımı'),
      h('div', { class: 'grid' },
        chart('Rol bazlı kullanıcılar', Object.entries(s.users.by_role).map(([k, v]) => [ROLES[k] || k, v])),
        chart('Kurs durumları', Object.entries(s.courses.by_status).map(([k, v]) => [STATUS[k] || k, v])),
        chart('AI özellik kullanımı', Object.entries(s.ai.by_feature))));
  } else if (role === 'instructor') {
    const [s, mine] = await Promise.all([api('/analytics/instructor'), api('/courses/my')]);
    root.append(
      h('div', { class: 'stats' }, stat('Toplam kurs', s.total_courses), stat('Yayındaki kurs', s.published_courses), stat('Öğrenci kaydı', s.total_enrollments), stat('Quiz', s.total_quizzes)),
      h('h2', {}, 'Kurslarım'),
      table(['Kurs', 'Kategori', 'Durum', 'Ders', 'Öğrenci'], mine.map((c) => [c.title, c.category, STATUS[c.status], c.lesson_count, c.enrollment_count])));
  } else {
    const s = await api('/progress/me');
    root.append(
      h('div', { class: 'stats' }, stat('Kayıtlı kurs', s.enrolled_courses_count), stat('Tamamlanan ders', s.completed_lessons_total),
        stat('Ortalama quiz puanı', s.average_quiz_score === null ? '-' : `%${Math.round(s.average_quiz_score)}`), stat('Genel ilerleme', `%${Math.round(s.overall_progress_percentage)}`)),
      h('h2', {}, 'Öğrenmeye devam et'),
      s.courses.length
        ? chart('Kurs bazlı ilerleme', s.courses.map((c) => [`${c.course_title} (${c.completed_lessons}/${c.total_published_lessons})`, c.progress_percentage]), 100)
        : empty('Henüz bir kursa kayıtlı değilsiniz. Kurslar sayfasından keşfedin.'));
  }
}

/* ---------- kurs kataloğu ---------- */
async function courses(root) {
  const results = h('div', { class: 'grid' });
  const detail = h('div');
  let filters = {};
  let request = 0;
  const load = async () => {
    const mine = ++request;
    const [items, enrollments] = await Promise.all([api('/courses', { params: filters }), api('/enrollments/me')]);
    if (mine !== request) return;
    const enrolled = new Map(enrollments.map((e) => [e.course_id, e]));
    results.replaceChildren(...(items.length ? items.map((c) => {
      const e = enrolled.get(c.id);
      return card(
        isHttp(c.thumbnail_url) ? h('img', { src: c.thumbnail_url, alt: '', loading: 'lazy' }) : null,
        h('span', { class: 'badge' }, c.category), h('span', { class: 'badge' }, LEVELS[c.level] || c.level),
        h('span', { class: `badge ${c.status === 'published' ? 'ok' : 'warn'}` }, STATUS[c.status]),
        h('h3', {}, c.title), h('p', {}, c.description.length > 180 ? `${c.description.slice(0, 180)}…` : c.description),
        h('div', { class: 'muted' }, `Eğitmen: ${c.instructor_name || '-'} · Ders: ${c.published_lesson_count} · Öğrenci: ${c.enrollment_count}`),
        e ? [bar(e.progress_percentage), h('div', { class: 'muted' }, `İlerleme: %${Math.round(e.progress_percentage)}`)] : null,
        h('div', { class: 'actions' },
          e ? button('Kursa Devam Et', () => { state.courseId = c.id; state.lessonId = null; location.hash = 'learning'; }, 'primary')
            : c.status === 'published' ? button('Kursa Kaydol', async () => {
              await api('/enrollments', { method: 'POST', body: { course_id: c.id } });
              toast(`"${c.title}" kursuna kaydoldunuz.`);
              await load();
            }, 'primary') : null,
          button('Detaylar', async () => {
            const lessons = await api(`/courses/${c.id}/lessons`);
            detail.replaceChildren(card(h('h3', {}, c.title), h('p', { class: 'content' }, c.description),
              lessons.length ? h('ul', {}, lessons.map((l) => h('li', {}, `${l.position}. ${l.title}`))) : h('div', { class: 'muted' }, 'Henüz ders eklenmemiş.')));
            detail.scrollIntoView({ behavior: 'smooth' });
          })));
    }) : [empty('Filtrelere uygun kurs bulunamadı.')]));
  };
  root.append(...head('Kurs Kataloğu', 'Kursları keşfedin, filtreleyin ve kayıt olun'),
    h('form', { class: 'card row', onsubmit: onSubmit(async (d) => { filters = d; await load(); }) },
      field('Kurs ara', { name: 'q', placeholder: 'Python, FastAPI, Yapay Zeka…' }),
      select('Seviye', { '': 'Tüm seviyeler', ...LEVELS }, { name: 'level' }),
      field('Kategori', { name: 'category', placeholder: 'Yazılım Geliştirme' }),
      h('label', {}, h('button', { class: 'primary' }, 'Filtrele'))),
    results, detail);
  await load();
}

/* ---------- öğrendiklerim ---------- */
async function learning(root) {
  const enrollments = await api('/enrollments/me');
  root.append(...head('Öğrendiklerim', 'Dersleri tamamlayın, AI ile özet çıkarın'));
  if (!enrollments.length) { root.append(empty('Henüz kayıtlı kurs yok. Kurslar sayfasından kaydolun.')); return; }
  if (!enrollments.some((e) => e.course_id === state.courseId)) state.courseId = enrollments[0].course_id;
  const area = h('div');
  let request = 0;
  const open = async () => {
    const mine = ++request;
    const courseId = state.courseId;
    const [lessons, progress] = await Promise.all([api(`/courses/${courseId}/lessons`), api(`/progress/courses/${courseId}`)]);
    if (mine !== request) return;
    const done = new Set(progress.completed_lesson_ids);
    if (!lessons.some((l) => l.id === state.lessonId)) state.lessonId = lessons.length ? lessons[0].id : null;
    const lesson = state.lessonId ? await api(`/lessons/${state.lessonId}`) : null;
    if (mine !== request) return;
    const top = card(h('div', {}, `Kurs ilerlemesi: ${progress.completed_lessons} / ${progress.total_published_lessons} ders (%${Math.round(progress.progress_percentage)})`), bar(progress.progress_percentage));
    if (!lesson) { area.replaceChildren(top, empty('Bu kursta yayınlanmış ders yok.')); return; }
    const index = lessons.findIndex((l) => l.id === lesson.id);
    const summary = h('div');
    const go = (id) => (e) => run(e.currentTarget, () => { state.lessonId = id; return open(); });
    area.replaceChildren(top, h('div', { class: 'split' },
      h('div', { class: 'card lessons' }, lessons.map((l) => h('button', { type: 'button', class: l.id === lesson.id ? 'on' : '', onclick: go(l.id) },
        `${done.has(l.id) ? '✅' : '⬜'} ${l.position}. ${l.title}`))),
      h('div', {},
        card(h('h3', {}, lesson.title), link('Video', lesson.video_url), link('Doküman', lesson.document_url),
          h('div', { class: 'content' }, lesson.content || 'Bu ders için henüz metin içeriği yok.'),
          h('div', { class: 'actions' },
            h('button', {
              type: 'button', class: 'primary', disabled: done.has(lesson.id),
              onclick: (e) => run(e.currentTarget, async () => { await api(`/progress/lessons/${lesson.id}/complete`, { method: 'POST' }); toast('Ders tamamlandı.'); await open(); }),
            }, done.has(lesson.id) ? 'Tamamlandı ✓' : 'Dersi Tamamla'),
            button('AI ile Özetle', async () => {
              summary.replaceChildren(empty('Özet hazırlanıyor…'));
              try {
                const r = await api('/ai/summarize', { method: 'POST', body: { lesson_id: lesson.id, length: 'medium', level: 'beginner', language: 'tr' } });
                summary.replaceChildren(card(h('h3', {}, 'AI Ders Özeti'), h('p', {}, r.summary.short_summary),
                  list('Anahtar kavramlar', r.summary.key_concepts), list('Öğrenme kazanımları', r.summary.learning_outcomes), list('Önemli bilgiler', r.summary.important_points),
                  h('div', { class: 'muted' }, `${r.provider} (${r.model_name}) · ${r.disclaimer}`)));
              } catch (e) { summary.replaceChildren(); throw e; }
            }),
            button('AI Asistana Sor', () => { location.hash = 'assistant'; }),
            h('button', { type: 'button', disabled: index + 1 >= lessons.length, onclick: go(lessons[index + 1]?.id) }, 'Sonraki Ders →'))),
        summary)));
  };
  root.append(pick('Aktif kurs', enrollments.map((e) => ({ ...e, id: e.course_id })), (e) => `${e.course_title} (%${Math.round(e.progress_percentage)})`, state.courseId,
    (v) => { state.courseId = Number(v); state.lessonId = null; run(null, open); }), area);
  await open();
}

/* ---------- AI asistan ---------- */
async function assistant(root) {
  const enrollments = await api('/enrollments/me');
  const groups = await Promise.all(enrollments.map(async (e) => (await api(`/courses/${e.course_id}/lessons`).catch(() => []))
    .map((l) => ({ id: l.id, name: `${e.course_title} → ${l.title}` }))));
  const lessons = [{ id: '', name: 'Genel mod (ders seçmeden)' }, ...groups.flat()];
  const current = lessons.some((l) => l.id === state.lessonId) ? state.lessonId : '';
  root.append(...head('AI Öğrenme Asistanı', 'Ders odaklı soru-cevap ve açık uçlu cevap analizi'), ...tabs([
    ['Sohbet', (pane) => {
      const chat = h('div', { class: 'chat', 'aria-live': 'polite' });
      const bubble = (m) => h('div', { class: `msg ${m.role}` }, m.text, m.meta ? h('div', { class: 'muted' }, m.meta) : null);
      const draw = () => { chat.replaceChildren(...(state.chat.length ? state.chat.map(bubble) : [h('div', { class: 'muted' }, 'Dersle veya konuyla ilgili sorunuzu yazın.')])); chat.scrollTop = chat.scrollHeight; };
      const lessonPick = pick('Ders bağlamı', lessons, (l) => l.name, current);
      const level = select('Açıklama seviyesi', LEVELS);
      const provider = select('AI sağlayıcı', { '': 'Varsayılan', gemini: 'Gemini', groq: 'Groq' });
      pane.append(card(h('div', { class: 'row' }, lessonPick, level, provider), chat,
        h('form', {
          onsubmit: onSubmit(async (d, form) => {
            const messages = state.chat;
            messages.push({ role: 'user', text: d.question });
            draw();
            chat.append(bubble({ role: 'assistant', text: 'Yanıt hazırlanıyor…' }));
            const body = { question: d.question, level: level.querySelector('select').value, language: 'tr' };
            const lessonId = lessonPick.querySelector('select').value;
            if (lessonId) body.lesson_id = Number(lessonId);
            const chosen = provider.querySelector('select').value;
            if (chosen) body.provider = chosen;
            try {
              const r = await api('/ai/tutor', { method: 'POST', body });
              messages.push({ role: 'assistant', text: r.answer, meta: `${r.provider} (${r.model_name}) · ${r.disclaimer}` });
              form.reset();
            } finally { draw(); }
          }),
        }, field('Sorunuz', { name: 'question', required: true, minlength: 2, maxlength: 3000, autocomplete: 'off' }),
        h('div', { class: 'actions' }, h('button', { class: 'primary' }, 'Gönder'), button('Sohbeti Temizle', () => { state.chat = []; draw(); })))));
      draw();
    }],
    ['Cevap Analizi', (pane) => {
      const out = h('div');
      pane.append(card(h('form', {
        onsubmit: onSubmit(async (d) => {
          out.replaceChildren(empty('AI cevabı değerlendiriyor…'));
          try {
            const r = await api('/ai/analyze-answer', { method: 'POST', body: { ...d, language: 'tr' } });
            out.replaceChildren(card(stat('Önerilen puan', `${r.analysis.score} / 100`), h('p', {}, r.analysis.feedback),
              list('Güçlü yönler', r.analysis.strengths), list('Gelişim önerileri', r.analysis.improvements),
              h('div', { class: 'muted' }, `${r.provider} (${r.model_name}) · ${r.disclaimer}`)));
          } catch (e) { out.replaceChildren(); throw e; }
        }),
      }, field('Soru', { name: 'question', rows: 2, required: true, minlength: 3 }),
      field('Referans cevap', { name: 'reference_answer', rows: 3, required: true }),
      field('Öğrenci cevabı', { name: 'student_answer', rows: 3, required: true }),
      field('Değerlendirme kriterleri (isteğe bağlı)', { name: 'criteria' }),
      h('button', { class: 'primary' }, 'Cevabı Analiz Et'))), out);
    }],
  ]));
}

/* ---------- quizler ---------- */
const letter = (i) => String.fromCharCode(65 + i);
function quizResult(a) {
  return card(h('h3', {}, `${a.quiz_title}: ${a.score} / ${a.max_score} (%${Math.round(a.percentage)})`), bar(a.percentage),
    a.answers.map((x, i) => card(
      h('b', {}, `${x.is_correct ? '✅' : '❌'} ${i + 1}. ${x.question_text} (${x.earned_points}/${x.max_points})`),
      h('div', {}, `Sizin cevabınız: ${x.options[x.student_answer] ?? 'Boş'}`),
      h('div', {}, `Doğru cevap: ${x.options[x.correct_answer] ?? '-'}`),
      x.explanation ? h('div', { class: 'muted' }, x.explanation) : null)));
}

async function quizzes(root) {
  root.append(...head('Quizler', 'Quiz çözün ve puanlarınızı inceleyin'), ...tabs([
    ['Quiz Çöz', async (pane) => {
      const enrollments = await api('/enrollments/me');
      if (!enrollments.length) { pane.append(empty('Quiz çözmek için önce bir kursa kaydolun.')); return; }
      const area = h('div');
      let courseRequest = 0;
      const openCourse = async (courseId) => {
        const mine = ++courseRequest;
        const items = await api(`/quizzes/course/${courseId}`);
        if (mine !== courseRequest) return;
        if (!items.length) { area.replaceChildren(empty('Bu kurs için henüz quiz yok.')); return; }
        const body = h('div');
        let quizRequest = 0;
        const show = async (id) => {
          const current = ++quizRequest;
          const q = await api(`/quizzes/${id}`);
          if (current !== quizRequest) return;
          const out = h('div');
          body.replaceChildren(card(h('h3', {}, q.title), h('form', {
            onsubmit: onSubmit(async (d) => {
              const answers = q.questions.map((x) => ({ question_id: x.id, selected_option: Number(d[`q${x.id}`]) }));
              out.replaceChildren(quizResult(await api(`/quizzes/${q.id}/submit`, { method: 'POST', body: { answers } })));
              out.scrollIntoView({ behavior: 'smooth' });
            }),
          }, q.questions.map((x, n) => h('fieldset', { class: 'card' }, h('legend', {}, `${n + 1}. ${x.question_text} (${x.points} puan)`),
            x.options.map((o, i) => h('label', {}, h('input', { type: 'radio', name: `q${x.id}`, value: i, required: true }), `${letter(i)}) ${o}`)))),
          h('button', { class: 'primary' }, 'Cevapları Gönder'))), out);
        };
        area.replaceChildren(pick('Quiz seçin', items, (q) => `${q.title} (${q.question_count} soru)${q.is_ai_generated ? ' · AI' : ''}`, items[0].id, (v) => run(null, () => show(v))), body);
        await show(items[0].id);
      };
      pane.append(pick('Kurs seçin', enrollments.map((e) => ({ ...e, id: e.course_id })), (e) => e.course_title, enrollments[0].course_id, (v) => run(null, () => openCourse(v))), area);
      await openCourse(enrollments[0].course_id);
    }],
    ['Geçmişim', async (pane) => {
      const attempts = await api('/quizzes/my-attempts');
      const detail = h('div');
      if (!attempts.length) { pane.append(empty('Henüz tamamlanmış quiz denemeniz yok.')); return; }
      pane.append(table(['Quiz', 'Puan', 'Başarı', 'Tarih', ''], attempts.map((a) => [a.quiz_title, `${a.score} / ${a.max_score}`, `%${Math.round(a.percentage)}`, date(a.completed_at || a.started_at),
        button('İncele', () => { detail.replaceChildren(quizResult(a)); detail.scrollIntoView({ behavior: 'smooth' }); })])), detail);
    }],
  ]));
}

/* ---------- eğitmen paneli ---------- */
function courseFields(c = {}, statuses = ['draft', 'published']) {
  return [
    field('Kurs başlığı', { name: 'title', required: true, minlength: 3, maxlength: 200, value: c.title }),
    field('Açıklama', { name: 'description', rows: 3, value: c.description }),
    h('div', { class: 'row' },
      field('Kategori', { name: 'category', required: true, minlength: 2, value: c.category || 'Yazılım Geliştirme' }),
      select('Seviye', LEVELS, { name: 'level', value: c.level || 'beginner' }),
      select('Durum', Object.fromEntries(statuses.map((s) => [s, STATUS[s]])), { name: 'status', value: c.status || 'draft' })),
    field('Kapak görseli URL (isteğe bağlı)', { name: 'thumbnail_url', type: 'url', value: c.thumbnail_url }),
  ];
}

// Kurs seçimine bağlı sekme gövdesi.
async function withCourse(pane, fn) {
  const mine = await api('/courses/my');
  if (!mine.length) { pane.append(empty('Önce bir kurs oluşturun.')); return; }
  const area = h('div');
  let request = 0;
  const open = async (id) => {
    const current = ++request;
    const box = h('div');
    await fn(box, Number(id), () => open(id));
    if (current === request) area.replaceChildren(box);
  };
  pane.append(pick('Kurs seçin', mine, (c) => c.title, mine[0].id, (v) => run(null, () => open(v))), area);
  await open(mine[0].id);
}

async function instructor(root) {
  root.append(...head('Eğitmen Paneli', 'Kurs ve ders oluşturun, AI ile quiz hazırlayın'), ...tabs([
    ['Kurslar', async (pane, reload) => {
      const mine = await api('/courses/my');
      pane.append(card(h('h3', {}, 'Yeni kurs oluştur'), h('form', {
        onsubmit: onSubmit(async (d) => {
          await api('/courses', { method: 'POST', body: { ...d, thumbnail_url: d.thumbnail_url || null } });
          toast('Kurs oluşturuldu.');
          reload();
        }),
      }, courseFields(), h('button', { class: 'primary' }, 'Kursu Oluştur'))),
      h('h2', {}, 'Mevcut kurslarım'),
      ...(mine.length ? mine.map((c) => h('details', { class: 'card' }, h('summary', {}, `${c.title} [${STATUS[c.status]}] — ${c.lesson_count} ders`), h('form', {
        onsubmit: onSubmit(async (d) => {
          await api(`/courses/${c.id}`, { method: 'PATCH', body: { ...d, thumbnail_url: d.thumbnail_url || null } });
          toast('Kurs güncellendi.');
          reload();
        }),
      }, courseFields(c, ['draft', 'published', 'archived']), h('div', { class: 'actions' }, h('button', { class: 'primary' }, 'Kaydet'),
        button('Arşivle', async () => {
          if (!confirm(`"${c.title}" arşivlensin mi?`)) return;
          await api(`/courses/${c.id}`, { method: 'DELETE' });
          toast('Kurs arşivlendi.');
          reload();
        }, 'danger'))))) : [empty('Henüz oluşturduğunuz kurs yok.')]));
    }],
    ['Dersler', (pane) => withCourse(pane, async (box, courseId, reload) => {
      const lessons = await api(`/courses/${courseId}/lessons`);
      box.append(card(h('h3', {}, 'Yeni ders ekle'), h('form', {
        onsubmit: onSubmit(async (d) => {
          await api(`/courses/${courseId}/lessons`, { method: 'POST', body: { title: d.title, content: d.content, video_url: d.video_url || null, document_url: d.document_url || null, is_published: d.is_published === 'on' } });
          toast('Ders eklendi.');
          await reload();
        }),
      }, field('Ders başlığı', { name: 'title', required: true, minlength: 2 }), field('İçerik', { name: 'content', rows: 8 }),
      h('div', { class: 'row' }, field('Video URL', { name: 'video_url', type: 'url' }), field('Doküman URL', { name: 'document_url', type: 'url' })),
      h('label', {}, h('input', { type: 'checkbox', name: 'is_published', checked: true }), 'Yayınla'),
      h('button', { class: 'primary' }, 'Dersi Ekle'))),
      table(['Sıra', 'Başlık', 'Durum', 'İşlem'], lessons.map((l) => [l.position, l.title, l.is_published ? 'Yayında' : 'Taslak',
        h('div', { class: 'actions' },
          button(l.is_published ? 'Taslağa al' : 'Yayınla', async () => { await api(`/lessons/${l.id}`, { method: 'PATCH', body: { is_published: !l.is_published } }); await reload(); }),
          button('Sil', async () => { if (!confirm(`"${l.title}" silinsin mi?`)) return; await api(`/lessons/${l.id}`, { method: 'DELETE' }); await reload(); }, 'danger'))])));
    })],
    ['AI Quiz', (pane) => withCourse(pane, async (box, courseId) => {
      const lessons = await api(`/courses/${courseId}/lessons`);
      if (!lessons.length) { box.append(empty('Bu kursa önce ders ekleyin.')); return; }
      const out = h('div');
      const showDraft = () => {
        const draft = state.draft;
        if (!draft || draft.courseId !== courseId) { out.replaceChildren(); return; }
        out.replaceChildren(card(h('h3', {}, 'Soruları inceleyip kaydedin'), h('div', { class: 'muted' }, `${draft.meta} · ${draft.note}`),
          draft.questions.map((q, i) => card(h('b', {}, `${i + 1}. ${q.question}`),
            q.options.map((o, n) => h('div', {}, `${n === q.correct_answer ? '✅' : '•'} ${letter(n)}) ${o}`)),
            q.explanation ? h('div', { class: 'muted' }, q.explanation) : null,
            button('Soruyu çıkar', () => { draft.questions.splice(i, 1); if (!draft.questions.length) state.draft = null; showDraft(); }, 'danger'))),
          h('form', {
            onsubmit: onSubmit(async (d) => {
              await api('/quizzes', { method: 'POST', body: {
                course_id: draft.courseId, lesson_id: draft.lessonId, title: d.title, is_ai_generated: true,
                questions: draft.questions.map((q) => ({ question_text: q.question, question_type: 'multiple_choice', options: q.options, correct_answer: q.correct_answer, explanation: q.explanation || '', points: 10 })),
              } });
              state.draft = null;
              showDraft();
              toast('Quiz kaydedildi.');
            }),
          }, field('Quiz başlığı', { name: 'title', required: true, minlength: 3, value: 'AI Destekli Değerlendirme Quizi' }), h('button', { class: 'primary' }, 'Onayla ve Kaydet'))));
      };
      box.append(card(h('form', {
        onsubmit: onSubmit(async (d) => {
          state.draft = null;
          out.replaceChildren(empty('AI sorular üretiyor…'));
          try {
            const r = await api('/ai/generate-quiz', { method: 'POST', body: { lesson_id: Number(d.lesson_id), num_questions: Number(d.num), difficulty: d.difficulty, language: 'tr' } });
            state.draft = { courseId, lessonId: Number(d.lesson_id), questions: r.questions, note: r.note, meta: `${r.provider} (${r.model_name})` };
          } finally { showDraft(); }
        }),
      }, h('label', {}, 'Kaynak ders', h('select', { name: 'lesson_id' }, lessons.map((l) => h('option', { value: l.id }, `${l.position}. ${l.title}`)))),
      h('div', { class: 'row' }, field('Soru sayısı', { name: 'num', type: 'number', min: 1, max: 10, value: 3, required: true }), select('Zorluk', DIFFICULTY, { name: 'difficulty', value: 'medium' })),
      h('button', { class: 'primary' }, 'AI ile Quiz Üret'))), out);
      showDraft();
    })],
    ['Öğrenciler', (pane) => withCourse(pane, async (box, courseId) => {
      const items = await api(`/enrollments/course/${courseId}`);
      box.append(table(['Öğrenci', 'E-posta', 'Tamamlanan', 'İlerleme', 'Kayıt tarihi'],
        items.map((e) => [e.user_name, e.user_email, `${e.completed_lessons} / ${e.total_published_lessons}`, `%${Math.round(e.progress_percentage)}`, date(e.enrolled_at)])));
    })],
  ]));
}

/* ---------- yönetici paneli ---------- */
async function admin(root) {
  root.append(...head('Yönetici Paneli', 'Kullanıcılar, kurslar, analitik ve AI kayıtları'), ...tabs([
    ['Kullanıcılar', async (pane, reload) => {
      const users = await api('/users');
      pane.append(table(['ID', 'Ad Soyad', 'E-posta', 'Rol', 'Aktif', ''], users.map((u) => {
        const role = h('select', { value: u.role, 'aria-label': 'Rol' }, Object.entries(ROLES).map(([v, t]) => h('option', { value: v }, t)));
        const active = h('input', { type: 'checkbox', checked: u.is_active, 'aria-label': 'Aktif' });
        return [u.id, u.full_name, u.email, role, active, button('Güncelle', async () => {
          await api(`/users/${u.id}`, { method: 'PATCH', body: { role: role.value, is_active: active.checked } });
          toast('Kullanıcı güncellendi.');
          if (u.id === state.user.id) { state.user = await api('/auth/me'); render(); } else reload();
        })];
      })));
    }],
    ['Kurslar', async (pane) => {
      const out = h('div');
      const load = async (status) => {
        const items = await api('/courses', { params: { status } });
        out.replaceChildren(table(['ID', 'Başlık', 'Eğitmen', 'Kategori', 'Durum', 'Ders', 'Kayıt'],
          items.map((c) => [c.id, c.title, c.instructor_name, c.category, STATUS[c.status], c.lesson_count, c.enrollment_count])));
      };
      pane.append(select('Durum filtresi', { '': 'Tümü', ...STATUS }, { onchange: (e) => run(null, () => load(e.target.value)) }), out);
      await load('');
    }],
    ['Analitik', async (pane) => {
      const s = await api('/analytics/system');
      pane.append(h('div', { class: 'stats' }, stat('Aktif kullanıcı', s.users.active), stat('Ders', s.courses.total_lessons), stat('Tamamlanan ders', s.learning.completed_lessons),
        stat('Quiz', s.learning.total_quizzes), stat('Quiz denemesi', s.learning.total_quiz_attempts), stat('Başarılı AI isteği', s.ai.successful_requests), stat('AI token', s.ai.input_tokens + s.ai.output_tokens)),
      h('h2', {}, 'Dağılımlar'), h('div', { class: 'grid' },
        chart('Kullanıcı rolleri', Object.entries(s.users.by_role).map(([k, v]) => [ROLES[k] || k, v])),
        chart('AI özellikleri', Object.entries(s.ai.by_feature)),
        chart('AI sağlayıcıları', Object.entries(s.ai.by_provider))));
    }],
    ['AI Kayıtları', async (pane) => {
      const logs = await api('/ai/usage', { params: { limit: 200 } });
      pane.append(table(['Tarih', 'Kullanıcı', 'Özellik', 'Sağlayıcı', 'Model', 'Girdi', 'Çıktı', 'Durum'],
        logs.map((l) => [date(l.created_at), l.user_id, l.feature, l.provider, l.model_name, l.input_tokens, l.output_tokens, l.status])));
    }],
  ]));
}

/* ---------- profil ---------- */
async function profile(root) {
  const u = state.user;
  root.append(...head('Profilim', 'Hesap bilgileri ve şifre'), h('div', { class: 'grid' },
    card(h('h3', {}, 'Hesap bilgileri'), h('form', {
      onsubmit: onSubmit(async (d) => { state.user = await api('/users/me', { method: 'PATCH', body: { full_name: d.full_name } }); toast('Profil güncellendi.'); render(); }),
    }, field('Ad Soyad', { name: 'full_name', required: true, minlength: 2, value: u.full_name }),
    field('E-posta', { value: u.email, disabled: true }), field('Rol', { value: ROLES[u.role], disabled: true }),
    h('button', { class: 'primary' }, 'Adı Güncelle'))),
    card(h('h3', {}, 'Şifre değiştir'), h('form', {
      onsubmit: onSubmit(async (d, form) => {
        if (d.new_password !== d.confirm) throw new Error('Yeni şifreler eşleşmiyor.');
        await api('/users/me', { method: 'PATCH', body: { current_password: d.current_password, new_password: d.new_password } });
        form.reset();
        toast('Şifre güncellendi.');
      }),
    }, field('Mevcut şifre', { name: 'current_password', type: 'password', required: true, autocomplete: 'current-password' }),
    field('Yeni şifre (en az 8 karakter)', { name: 'new_password', type: 'password', required: true, minlength: 8, autocomplete: 'new-password' }),
    field('Yeni şifre (tekrar)', { name: 'confirm', type: 'password', required: true, autocomplete: 'new-password' }),
    h('button', { class: 'primary' }, 'Şifreyi Güncelle')))));
}

/* ---------- yönlendirme ---------- */
const PAGES = {
  dashboard: ['📊 Dashboard', dashboard],
  courses: ['📚 Kurslar', courses],
  learning: ['🎓 Öğrendiklerim', learning],
  assistant: ['🤖 AI Asistan', assistant],
  quizzes: ['📝 Quizler', quizzes],
  instructor: ['🧑‍🏫 Eğitmen Paneli', instructor, ['instructor', 'admin']],
  admin: ['🛡️ Admin Paneli', admin, ['admin']],
  profile: ['👤 Profil', profile],
};

function render() {
  const app = $('#app');
  app.replaceChildren();
  if (!state.token || !state.user) { authView(app); return; }
  const allowed = Object.entries(PAGES).filter(([, p]) => !p[2] || p[2].includes(state.user.role));
  const wanted = location.hash.slice(1);
  const key = allowed.some(([k]) => k === wanted) ? wanted : 'dashboard';
  const main = h('main', {}, h('p', { class: 'muted' }, 'Yükleniyor…'));
  app.append(h('div', { class: 'shell' },
    h('aside', {}, h('div', { class: 'brand' }, 'LMS'),
      allowed.map(([k, p]) => h('a', { class: `nav${k === key ? ' active' : ''}`, href: `#${k}` }, p[0])),
      h('div', { class: 'who' }, h('b', {}, state.user.full_name), h('div', { class: 'muted' }, `${state.user.email} · ${ROLES[state.user.role]}`),
        button('Çıkış', async () => {
          try { await api('/auth/logout', { method: 'POST' }); } catch { /* yine de çık */ }
          clearSession();
          history.replaceState(null, '', location.pathname);
          render();
        }))),
    main));
  const page = h('div');
  Promise.resolve(PAGES[key][1](page))
    .then(() => main.replaceChildren(page))
    .catch((e) => main.replaceChildren(empty(e.message), button('Tekrar dene', () => render())));
}

async function start() {
  if (state.token) {
    try {
      state.user = await api('/auth/me');
    } catch (e) {
      if (e.status === 401 || e.status === 403) clearSession();
      else toast(e.message, true);
    }
  }
  window.addEventListener('hashchange', render);
  render();
}
start();
