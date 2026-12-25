'use strict';

const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];
const escapeHTML = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const E = escapeHTML;
const icons = {
  sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5"/>',
  moon:'<path d="M20.5 13.5A9 9 0 0 1 10.5 3a9 9 0 1 0 10 10.5Z"/>',
  grid:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  image:'<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="8" cy="9" r="1.5"/><path d="m3 17 6-6 4 4 3-3 5 5"/>',
  box:'<path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/><rect x="7" y="7" width="10" height="10" rx="1"/>',
  spark:'<path d="m12 3 2.3 6.7L21 12l-6.7 2.3L12 21l-2.3-6.7L3 12l6.7-2.3Z"/>',
  play:'<circle cx="12" cy="12" r="9"/><path d="m10 8 6 4-6 4Z"/>',
  settings:'<path d="m10 3-1 3-3 1-2-1-2 4 2 2v3l-2 2 2 4 3-1 3 1 1 3h4l1-3 3-1 2 1 2-4-2-2v-3l2-2-2-4-3 1-3-1-1-3Z" transform="translate(0,-1) scale(.94)"/><circle cx="12" cy="12" r="3"/>',
  cpu:'<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 2v4m6-4v4M9 18v4m6-4v4M2 9h4m-4 6h4m12-6h4m-4 6h4"/>',
  lock:'<rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/><path d="M12 14v3"/>',
  help:'<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 4 2c-1 .5-1.5 1-1.5 2M12 16h.01"/>',
  upload:'<path d="M12 16V3m-5 5 5-5 5 5M4 16v4a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-4"/>',
  camera:'<path d="m8 5 2-2h4l2 2h4a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z"/><circle cx="12" cy="12" r="4"/>',
  arrow:'<path d="M4 12h16m-6-6 6 6-6 6"/>',
  chevron:'<path d="m9 5 7 7-7 7"/>',
  left:'<path d="m14 5-7 7 7 7"/>',
  check:'<path d="m5 12 4 4L19 6"/>',
  circleCheck:'<circle cx="12" cy="12" r="9"/><path d="m7.5 12 3 3 6-6"/>',
  clock:'<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  x:'<path d="m6 6 12 12M6 18 18 6"/>',
  trash:'<path d="M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7"/>',
  search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
  cursor:'<path d="m5 3 14 10-7 1-3 7Z"/>',
  undo:'<path d="m7 4-4 4 4 4M3 8h11a6 6 0 0 1 0 12h-4"/>',
  redo:'<path d="m17 4 4 4-4 4m4-4H10a6 6 0 0 0 0 12h4"/>',
  zoom:'<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6M7 10h6m-3-3v6"/>',
  download:'<path d="M12 3v13m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  alert:'<path d="m12 3 10 18H2Z"/><path d="M12 9v5m0 3h.01"/>',
  leaf:'<path d="M20 3c1 11-4 17-10 15S3 10 8 7s8-2 12-4Z"/><path d="M4 21 16 9"/>',
  layers:'<path d="m12 3 10 6-10 6L2 9Zm-9 11 9 5 9-5m-18 5 9 5 9-5" transform="translate(0,-1) scale(.96)"/>',
  stop:'<rect x="5" y="5" width="14" height="14" rx="2"/>',
  link:'<path d="m10 13 4-4m-6 5-2 2a4 4 0 0 0 6 6l4-4a4 4 0 0 0 0-6m0-2 2-2a4 4 0 0 0-6-6L8 6a4 4 0 0 0 0 6" transform="translate(0,-1)"/>'
};
const icon = name => `<span class="icon" aria-hidden="true"><svg viewBox="0 0 24 24">${icons[name] || icons.box}</svg></span>`;
const button = (text, action, type = '', ico = '', attrs = '') => `<button class="button ${type}" data-action="${action}" ${attrs}>${ico ? icon(ico) : ''}${text}</button>`;
const fmt = n => n !== null && n !== undefined && Number.isFinite(+n) ? Math.round(+n * 100) + '%' : '—';
const dateFmt = value => {if (!value) return ''; const d = new Date(typeof value === 'number' ? value*1000 : value); return isNaN(d) ? '' : d.toLocaleString('fr-FR', {day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});};
const sessionName = prefix => `${prefix} ${new Date().toLocaleString('fr-FR', {day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit'})}`;
let state = {project:{name:'Mon robot',classes:[],pi_url:''}, images:[],jobs:[],exports:[],capabilities:{yolo:false},model:{available:false}};
let route = 'overview', filter = 'all', query = '', selectedImageId = null, activeClassId = null, check = null;
let activeJobId = null, testImage = null, testResult = null, predictionBusy = false, importBusy = false;
let trainingConfig = {model:'yolo26n.pt',epochs:30,imgsz:640,batch:4,device:'auto'};
let engineError = false, piConnected = false, piTimer = null, cameraStream = null, cameraType = 'mac', cameraActive = false, cameraSession = '', cameraCaptured = 0;
let editor = {image:null,tool:'draw',selected:-1,drag:null,zoom:1,pan:{x:0,y:0},rect:null,space:false,history:new Map(),redo:new Map()};
let saveCount = 0, verifyingId = null;
const saveQueues = new Map(), revisions = new Map();
const saveFailures = new Map();
const pendingGroups = new Map();
let groupSaveTimer = null;

async function api(path, method = 'GET', data) {
  const response = await fetch(path, {method,headers:data === undefined ? {} : {'Content-Type':'application/json'},body:data === undefined ? undefined : JSON.stringify(data)});
  const result = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(result.error || `Action impossible (${response.status}).`);
  return result;
}
function toast(message, error = false) {
  const node = document.createElement('div'); node.className = 'toast' + (error ? ' error' : '');
  node.innerHTML = icon(error ? 'alert' : 'check') + `<span>${E(message)}</span>`;
  $('#toasts').append(node); setTimeout(() => node.remove(), error ? 8500 : 4500);
}
function hydrateIcons(root = document) {$$('[data-icon]',root).forEach(el => el.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[el.dataset.icon] || icons.box}</svg>`);}
function applyTheme(theme, remember = false) {
  const dark = theme === 'dark';
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  const toggle = $('#theme-toggle');
  toggle.setAttribute('aria-pressed', String(dark));
  toggle.title = dark ? 'Passer au mode clair' : 'Passer au mode sombre';
  toggle.innerHTML = icon(dark ? 'moon' : 'sun') + `<span class="theme-label">Mode ${dark ? 'sombre' : 'clair'}</span>`;
  $('meta[name="theme-color"]').content = dark ? '#101916' : '#152b29';
  if (remember) {try {localStorage.setItem('vision-lab-theme', dark ? 'dark' : 'light');} catch (_) {}}
}
$('#theme-toggle').addEventListener('click', () => applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark', true));
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', e => {
  let saved;
  try {saved = localStorage.getItem('vision-lab-theme');} catch (_) {}
  if (saved !== 'dark' && saved !== 'light') applyTheme(e.matches ? 'dark' : 'light');
});
window.addEventListener('storage', e => {
  if (e.key === 'vision-lab-theme') applyTheme(e.newValue === 'dark' || e.newValue === 'light' ? e.newValue : (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'));
});
applyTheme(document.documentElement.dataset.theme);
function updateChrome() {
  $('#sidebar-project').textContent = state.project.name;
  $('#header-project').textContent = state.project.name;
  $('#images-count').textContent = state.images.length;
  $('#review-count').textContent = state.images.filter(i=>!i.reviewed).length;
  $('#engine-footer').textContent = state.capabilities.yolo ? `Moteur YOLO · ${state.capabilities.device || 'prêt'}` : 'Moteur YOLO à installer';
  $('#pi-sidebar-status').textContent = piConnected ? 'Connecté au laboratoire' : state.project.pi_url ? 'Connexion à vérifier' : 'À connecter';
  $('#pi-dot').classList.toggle('connected',piConnected);
  $$('nav a').forEach(a => {const active = a.dataset.route === route; a.classList.toggle('active',active); active ? a.setAttribute('aria-current','page') : a.removeAttribute('aria-current');});
  document.title = `${({overview:'Vue d’ensemble',images:'Images',annotate:'Annoter',train:'Entraîner',test:'Tester & exporter'})[route]} — Vision Lab`;
}
async function refresh(renderPage = true) {
  await flushSaves();
  state = await api('/api/state');
  state.images ||= [];state.jobs ||= [];state.exports ||= [];state.project.classes ||= [];
  if (activeClassId === null || !state.project.classes.some(c=>c.id===activeClassId)) activeClassId = state.project.classes[0]?.id ?? null;
  if (selectedImageId && !state.images.some(i=>i.id===selectedImageId)) selectedImageId = null;
  engineError = false;updateChrome(); if (renderPage) render();
}
function navigate(next) {
  if (!['overview','images','annotate','train','test'].includes(next)) next = 'overview';
  if (route === 'annotate') {editor.drag = null;editor.space = false;}
  route = next;location.hash = next;updateChrome();render();
}
window.addEventListener('hashchange', () => {const next = location.hash.slice(1);if(next !== route) navigate(next);});
function heading(eyebrow,title,description,actions = '') {return `<div class="page-heading"><div><div class="eyebrow">${eyebrow}</div><h1>${title}</h1><p>${description}</p></div>${actions ? `<div class="actions">${actions}</div>` : ''}</div>`;}
function currentImage() {return state.images.find(i=>i.id===selectedImageId) || state.images[0];}
function classById(id) {return state.project.classes.find(c=>c.id===id);}
function jobsOf(type) {return state.jobs.filter(j=>j.type===type);}
function trainingJob() {return state.jobs.find(j=>j.id===activeJobId) || jobsOf('train')[0];}
function jobActive(j) {return j && ['running','queued'].includes(j.status);}
function jobBadge(j) {const names = {queued:'En attente',running:'En cours',done:'Terminé',failed:'Échec',stopped:'Arrêté'};return `<span class="badge ${j.status==='done'?'green':j.status==='failed'?'red':jobActive(j)?'amber':''}">${E(names[j.status] || j.status)}</span>`;}
function render() {
  updateChrome();
  $('#main').classList.toggle('annotation-page',route==='annotate');
  $('#main').innerHTML = ({overview:renderOverview,images:renderImages,annotate:renderAnnotation,train:renderTrain,test:renderTest})[route]();
  if(route==='images') bindDropzone();
  if(route==='annotate' && state.images.length) initEditor();
  if(route==='train') {loadCheck();}
  if(route==='test' && testImage) drawPrediction();
}
function renderOverview() {
  const reviewed = state.images.filter(i=>i.reviewed).length, classes = state.project.classes.length;
  const trained = state.model.available;
  const steps = [
    {label:'Préparer les images',detail:classes ? `${classes} classe${classes>1?'s':''} · ${state.images.length} image${state.images.length>1?'s':''} dans le projet` : 'Définir vos objets et ajouter quelques photos',done:!!state.images.length && !!classes,route:'images'},
    {label:'Dessiner et vérifier',detail:state.images.length ? `${reviewed} / ${state.images.length} images vérifiées` : 'Encadrer chaque objet, puis valider l’image',done:!!state.images.length && reviewed===state.images.length,route:'annotate'},
    {label:'Entraîner le modèle',detail:trained ? 'Un modèle entraîné est disponible' : 'Apprendre à reconnaître vos objets sur le Mac',done:trained,route:'train'},
    {label:'Tester et envoyer au Pi',detail:state.exports.length ? `${state.exports.length} export${state.exports.length>1?'s':''} disponible${state.exports.length>1?'s':''}` : 'Vérifier le résultat avant de l’utiliser sur le robot',done:!!state.exports.length,route:'test'}
  ];
  const next = steps.find(s=>!s.done) || steps[3];
  const title = !state.images.length ? 'Apprendre à voir.<br>Un objet à la fois.' : trained ? 'Votre modèle est prêt<br>à faire ses preuves.' : reviewed === state.images.length && reviewed ? 'Vos exemples sont prêts.<br>Place à l’apprentissage.' : 'Chaque image rapproche<br>votre robot du résultat.';
  const desc = !state.images.length ? 'Un atelier pour apprendre à votre robot à reconnaître vos objets. Vos photos, vos annotations et vos modèles restent ici, sur votre Mac.' : 'Retrouvez votre progression et poursuivez là où vous en êtes. Le modèle apprend à partir des images que vous avez vérifiées.';
  const actionText = !state.images.length ? 'Commencer mon projet' : next.route==='annotate' ? 'Continuer les annotations' : next.route==='train' ? 'Préparer l’entraînement' : next.route==='test' ? 'Tester mon modèle' : 'Ajouter des images';
  const art = `<svg viewBox="0 0 280 190" role="img" aria-label="Illustration d’un objet encadré pour apprendre au robot à le reconnaître"><defs><pattern id="dots" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".8" fill="var(--hero-dots)"/></pattern></defs><rect width="280" height="190" fill="url(#dots)"/><path d="M76 123 112 143 153 121 117 101Z" fill="#789675" opacity=".18"/><path d="m100 58 51-12 28 37-52 14Z" fill="#c8d5b8"/><path d="m100 58 27 39v46l-27-37Z" fill="#91ad85"/><path d="m127 97 52-14v44l-52 16Z" fill="#afc298"/><path d="m112 73 24-5m-17 14 24-5" stroke="#719765" stroke-width="2" opacity=".7"/><rect x="79" y="34" width="119" height="125" rx="3" stroke="var(--hero-outline)" stroke-width="1.5" fill="none" stroke-dasharray="4 3"/><g fill="var(--hero-handle)" stroke="var(--hero-outline)" stroke-width="1.5"><rect x="75" y="30" width="8" height="8" rx="1"/><rect x="194" y="30" width="8" height="8" rx="1"/><rect x="75" y="155" width="8" height="8" rx="1"/><rect x="194" y="155" width="8" height="8" rx="1"/></g><rect x="79" y="15" width="80" height="20" rx="4" fill="#3a7050"/><text x="89" y="29" fill="#f2f7eb" font-size="9" font-family="sans-serif">mon objet</text><path d="m219 109 5 13 7-6Z" fill="#436c46"/><path d="M18 165h34m176-117h25" stroke="#aabf9b" stroke-width="1"/></svg>`;
  return heading('VOTRE ATELIER','Un peu plus loin, à chaque étape.','Un parcours clair pour construire la vision de votre robot.',button('Réglages du projet','project','ghost','settings'))+
    `<section class="hero"><div><div class="eyebrow">${!state.images.length?'VOTRE PREMIER MODÈLE':'PROCHAINE ÉTAPE'}</div><h2>${title}</h2><p>${desc}</p>${button(actionText,!state.images.length?'start-project':`go-${next.route}`,'primary','arrow')}</div><div class="hero-art">${art}</div></section>`+
    `<div class="stat-grid">${[
      ['image','Images',state.images.length,'Vos exemples de terrain'],['box','Vérifiées',reviewed,'Prêtes pour l’apprentissage'],['layers','Classes',classes,'Objets à reconnaître'],['spark','Modèles',jobsOf('train').filter(j=>j.status==='done').length,'Entraînements terminés']
    ].map(([ico,label,value,note])=>`<div class="card stat"><div class="stat-label">${icon(ico)}${label}</div><div class="stat-number">${value}</div><div class="stat-note">${note}</div></div>`).join('')}</div>`+
    `<div class="overview-grid"><section class="card"><div class="card-head"><h2>Votre parcours</h2><span class="tiny-label">4 ÉTAPES</span></div>${steps.map((s,i)=>`<div class="journey-row" role="button" tabindex="0" data-action="go-${s.route}"><span class="step-num ${s.done?'complete':s===next?'current':''}">${s.done?icon('check'):String(i+1).padStart(2,'0')}</span><div><h3>${s.label}</h3><p>${E(s.detail)}</p></div><span class="row-arrow">${icon('chevron')}</span></div>`).join('')}</section>`+
    `<aside class="card mini-guide"><div class="section-title"><h2>De bons exemples, un meilleur robot.</h2>${icon('leaf')}</div><div class="guide-item">${icon('camera')}<div><h3>Changez de point de vue</h3><p>Variez les angles, la lumière et les fonds. Quelques scènes différentes apportent plus que des dizaines de photos identiques.</p></div></div><div class="guide-item">${icon('box')}<div><h3>Encadrez chaque objet</h3><p>Une image peut contenir plusieurs objets. Vérifiez aussi les images où aucune cible n’apparaît.</p></div></div><div class="guide-item">${icon('play')}<div><h3>Gardez des images pour le test</h3><p>Votre modèle doit reconnaître des scènes qu’il n’a jamais vues pendant l’entraînement.</p></div></div><div class="note">${icon('lock')}Sauvegarde automatique dans le dossier local du projet. Pensez à télécharger une sauvegarde avant un changement de Mac.</div></aside></div>`;
}
function renderClasses(remove = false) {
  return state.project.classes.length ? state.project.classes.map(c=>`<div class="class-row"><span class="class-color" style="background:${safeColor(c.color)}"></span><span class="class-name">${E(c.name)}</span><span class="class-count">${state.images.filter(i=>i.boxes.some(b=>b.class_id===c.id)).length} img.</span>${remove ? button('','delete-class','small icon-only','x',`data-id="${c.id}" aria-label="Supprimer la classe ${E(c.name)}"`) : ''}</div>`).join('') : '<p style="font-size:11px">Ajoutez le nom d’un objet que votre robot doit reconnaître.</p>';
}
function safeColor(c) {return /^#[0-9a-f]{6}$/i.test(c || '') ? c : '#568c6c';}
function renderImages() {
  const visible = state.images.filter(i=>(filter==='all' || filter==='pending'&&!i.reviewed || filter==='reviewed'&&i.reviewed || i.split===filter) && (!query || (i.name+' '+i.group).toLocaleLowerCase().includes(query.toLocaleLowerCase())));
  return heading('01 / LES EXEMPLES','Vos images, le point de départ.','Importez des photos ou capturez les scènes que votre robot verra.',button('Caméra','camera','','camera')+button('Importer des images','import','primary','upload'))+
    `<div class="content-grid"><div><div class="dropzone" id="dropzone" role="button" tabindex="0" data-action="import">${icon('upload')}<div><h3>Déposez vos images ici</h3><p>JPG, PNG ou WebP · Chaque import forme une session distincte.</p></div>${button('Parcourir','import','small')}</div><div class="toolbar"><div class="segmented">${[['all','Toutes'],['pending','À vérifier'],['reviewed','Vérifiées']].map(([v,l])=>`<button data-action="filter" data-filter="${v}" class="${filter===v?'active':''}">${l}</button>`).join('')}</div><label class="search">${icon('search')}<input id="image-search" aria-label="Rechercher une image ou une session" placeholder="Rechercher…" value="${E(query)}"></label></div><div id="gallery-content">${renderGallery(visible)}</div></div><aside class="aside-stack"><section class="card card-pad"><div class="section-title"><h2>Objets à reconnaître</h2><span class="badge">${state.project.classes.length}</span></div>${renderClasses()}<form class="class-add" id="class-form"><input id="class-name" placeholder="Ex. tasse, cube…" maxlength="60" required aria-label="Nom de la nouvelle classe"><button class="button" type="submit" aria-label="Ajouter une classe">${icon('plus')}</button></form></section><section class="card card-pad"><h3>Vos sessions</h3>${[...new Set(state.images.map(i=>i.group))].slice(-6).map(g=>`<div class="summary-line"><span>${E(g)}</span><b>${state.images.filter(i=>i.group===g).length}</b></div>`).join('') || '<p class="gap-top" style="font-size:11px">Une session rassemble les photos d’une même scène ou d’une même capture.</p>'}<div class="note gap-top">Gardez les photos proches dans la même session. Elles seront réparties ensemble entre apprentissage, validation et test.</div>${state.images.length ? button('Répartir les sessions','split','full small gap-top','layers') : ''}</section><section class="card card-pad"><h3>Votre travail est conservé</h3><p style="font-size:11px;margin:9px 0 14px">Images et annotations sont enregistrées au fur et à mesure.</p><a class="button small full" href="/api/backup" download>${icon('download')}Sauvegarder le projet</a></section></aside></div>`;
}
function renderGallery(images) {
  if(!images.length) return `<div class="card empty">${icon('image')}<h2>${state.images.length?'Aucune image dans ce filtre':'Votre première image ?'}</h2><p>${state.images.length?'Essayez un autre filtre ou un autre nom.':'Photographiez un objet de votre robot, ou importez une image depuis votre Mac. Vous pourrez ensuite l’encadrer.'}</p>${!state.images.length?`<div class="actions">${button('Importer des images','import','primary','upload')}${button('Ouvrir la caméra','camera','','camera')}</div>`:''}</div>`;
  return `<div class="gallery">${images.map(i=>`<button class="image-card" data-action="open-image" data-id="${E(i.id)}" aria-label="Annoter ${E(i.name)}"><div class="image-thumb"><img src="${E(i.url)}" alt="${E(i.name)}" loading="lazy"><span class="badge ${i.reviewed?'green':'amber'}">${i.reviewed?'✓ Vérifiée':'À vérifier'}</span></div><div class="image-meta"><h3>${E(i.name)}</h3><p><span>${i.boxes.length} objet${i.boxes.length>1?'s':''} · ${i.width} × ${i.height}</span><span>${({train:'Apprent.',val:'Validation',test:'Test'})[i.split] || ''}</span></p></div></button>`).join('')}</div>`;
}
function bindDropzone() {
  const drop = $('#dropzone');if(!drop) return;
  ['dragenter','dragover'].forEach(n=>drop.addEventListener(n,e=>{e.preventDefault();drop.classList.add('dragover');}));
  ['dragleave','drop'].forEach(n=>drop.addEventListener(n,e=>{e.preventDefault();drop.classList.remove('dragover');}));
  drop.addEventListener('drop',e=>importFiles([...e.dataTransfer.files]));
  $('#image-search')?.addEventListener('input',e=>{query=e.target.value;$('#gallery-content').innerHTML=renderGallery(state.images.filter(i=>(filter==='all'||filter==='pending'&&!i.reviewed||filter==='reviewed'&&i.reviewed||i.split===filter)&& (i.name+' '+i.group).toLocaleLowerCase().includes(query.toLocaleLowerCase())));});
}
function readDataURL(file) {return new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(new Error('Impossible de lire ce fichier.'));r.readAsDataURL(file);});}
async function importFiles(files) {
  if(importBusy) return;files=files.filter(f=>['image/jpeg','image/png','image/webp'].includes(f.type));
  if(!files.length) return toast('Choisissez des images JPG, PNG ou WebP.',true);
  importBusy=true;const group=sessionName('Import');let added=0,duplicates=0;const errors=[];
  $('#save-status').textContent='Import en cours…';
  for(let index=0;index<files.length;index++) {
    const file=files[index];
    try {if(file.size>15*1024*1024) throw new Error(`${file.name} dépasse 15 Mo.`);const im=await api('/api/images','POST',{name:file.name,data_url:await readDataURL(file),group}); if(im.duplicate) duplicates++;else added++;}
    catch(e){errors.push(e.message);}
    $('#save-status').textContent=`Import ${index+1} / ${files.length}`;
  }
  importBusy=false;await refresh();setSaveStatus();
  if(added) toast(`${added} image${added>1?'s':''} ajoutée${added>1?'s':''} à la session « ${group} ».`);
  if(duplicates) toast(`${duplicates} doublon${duplicates>1?'s':''} déjà présent${duplicates>1?'s':''}.`);
  if(errors.length) toast(errors.slice(0,2).join(' ') + (errors.length>2?` (${errors.length} fichiers non importés)` : ''),true);
}
function renderAnnotation() {
  if(!state.images.length) return heading('02 / ANNOTATION','Montrez-lui ce qu’il doit voir.','Un rectangle autour de chaque objet, puis une vérification.')+`<div class="card empty">${icon('box')}<h2>Ajoutez d’abord vos images</h2><p>Vous pourrez dessiner les rectangles ici, choisir leur classe et vérifier chaque image.</p>${button('Ajouter des images','go-images','primary','arrow')}</div>`;
  const im=currentImage();selectedImageId=im.id;
  return heading('02 / ANNOTATION','Un rectangle, un exemple clair.','Encadrez tous les objets visibles. Les modifications sont sauvegardées automatiquement.',button('Mes images','go-images','ghost','image'))+
    `<div class="annotation-layout"><div class="filmstrip" aria-label="Images du projet">${state.images.map((i,n)=>`<button class="film-item ${i.id===im.id?'selected':''} ${i.reviewed?'reviewed':''}" data-action="annotation-image" data-id="${E(i.id)}" aria-label="Image ${n+1} : ${E(i.name)}"><img src="${E(i.url)}" loading="lazy" alt=""><span>${n+1}</span></button>`).join('')}</div><div><div class="editor-frame"><div class="editor-top"><strong>${E(im.name)}</strong><span>${im.width} × ${im.height} · <span id="canvas-zoom">100%</span></span></div><div class="editor-canvas-wrap"><canvas id="annotation-canvas" tabindex="0" aria-label="Image à annoter. B pour dessiner, V pour sélectionner, Supprimer pour retirer une boîte." role="img"></canvas></div><div class="editor-bottom"><div class="actions">${button('Dessiner','tool-draw',editor.tool==='draw'?'small active':'small','box','title="Dessiner (B)"')}${button('Sélectionner','tool-select',editor.tool==='select'?'small active':'small','cursor','title="Sélectionner ou déplacer (V)"')}</div><div class="actions">${button('','undo','icon-only','undo','title="Annuler (⌘Z)" aria-label="Annuler"')}${button('','redo','icon-only','redo','title="Rétablir (⌘⇧Z)" aria-label="Rétablir"')}${button('Ajuster','zoom-reset','small','zoom')}</div></div></div><div class="editor-nav">${button('Précédente','previous-image','small','left',state.images.indexOf(im)===0?'disabled':'')}<span class="muted">${state.images.indexOf(im)+1} / ${state.images.length}</span>${button('Suivante','next-image','small','chevron',state.images.indexOf(im)===state.images.length-1?'disabled':'')}</div><div class="shortcuts"><span><kbd>B</kbd>Dessiner</span><span><kbd>V</kbd>Déplacer / redimensionner</span><span><kbd>1–9</kbd>Classe</span><span><kbd>Entrée</kbd>Vérifier & suivante</span><span><kbd>Molette</kbd>Zoom · <kbd>Espace</kbd>Déplacer la vue</span></div></div><aside class="annotation-aside aside-stack" id="annotation-aside">${annotationAside(im)}</aside></div>`;
}
function annotationAside(im) {
  return `<section class="card card-pad"><h3>Classe du prochain rectangle</h3><div>${state.project.classes.map((c,n)=>`<button class="class-option ${c.id===activeClassId?'active':''}" data-action="active-class" data-id="${c.id}"><span class="class-color" style="background:${safeColor(c.color)}"></span>${E(c.name)}${n<9?`<kbd>${n+1}</kbd>`:''}</button>`).join('') || `<p style="font-size:11px">Ajoutez une classe pour commencer.</p>${button('Ajouter une classe','project','small gap-top','plus')}`}</div><div class="section-title gap-top"><h3 style="margin:0">Objets de l’image</h3><span class="badge">${im.boxes.length}</span></div><div class="box-list">${im.boxes.map((b,n)=>`<div class="box-item ${editor.selected===n?'selected':''}" data-action="select-box" data-index="${n}"><span style="color:${safeColor(classById(b.class_id)?.color)}">${icon('box')}</span><select data-box-index="${n}" aria-label="Classe du rectangle ${n+1}">${state.project.classes.map(c=>`<option value="${c.id}" ${b.class_id===c.id?'selected':''}>${E(c.name)}</option>`).join('')}</select><button data-action="delete-box" data-index="${n}" aria-label="Supprimer le rectangle ${n+1}">${icon('trash')}</button></div>`).join('') || '<p style="font-size:10px">Aucun rectangle. Dessinez autour d’un objet.</p>'}</div>${button('Proposer avec mon modèle','auto-annotate','full small gap-top','spark',!state.model.available?'disabled title="Disponible après un entraînement réussi"':'')}</section><section class="card card-pad annotation-review"><h3>${im.reviewed?'✓ Image vérifiée':'Dernière étape : vérifier'}</h3><p>${im.reviewed?'Cette image peut être utilisée pour l’apprentissage. Toute modification demandera une nouvelle vérification.':im.boxes.length?'Tous les objets sont-ils encadrés et dans la bonne classe ?':'Une image sans cible est utile aussi. Vérifiez-la pour confirmer qu’elle ne contient aucun objet à apprendre.'}</p>${button(im.reviewed?'Vérifiée · passer à la suivante':'Vérifier l’image','verify','primary full','check')}</section><section class="card card-pad"><h3>Organisation</h3><div class="image-options"><label class="form-field"><span>Usage de la session</span><select id="image-split">${[['train','Apprentissage'],['val','Validation'],['test','Test']].map(([v,l])=>`<option value="${v}" ${im.split===v?'selected':''}>${l}</option>`).join('')}</select></label><label class="form-field"><span>Session de l’image</span><input id="image-group" value="${E(im.group)}" maxlength="100"></label></div><p style="font-size:9px">Changer l’usage répartit toute la session ensemble.</p>${button('Supprimer l’image','delete-image','danger small full gap-top','trash')}</section>`;
}
function refreshAnnotationAside() {const im=currentImage();if(im && $('#annotation-aside')) $('#annotation-aside').innerHTML=annotationAside(im);updateChrome();}
function setSaveStatus(failed=false) {
  const unsaved=failed || saveFailures.size>0;
  const el=$('#save-status');el.innerHTML=`<i style="background:${unsaved?'#c5866b':saveCount?'#c1a56a':'#80a779'}"></i>${unsaved?'Modifications non enregistrées':saveCount?'Enregistrement…':'Enregistré localement'}${unsaved?'<button class="text-button" data-action="retry-saves">Réessayer</button>':''}`;
}
function queueSave(im,payload = {boxes:im.boxes,reviewed:im.reviewed}) {
  const copy=structuredClone({boxes:im.boxes,reviewed:im.reviewed,split:im.split,group:im.group,...payload}), rev=(revisions.get(im.id)||0)+1;revisions.set(im.id,rev);saveCount++;setSaveStatus();
  const previous=saveQueues.get(im.id) || Promise.resolve();
  const pending=previous.catch(()=>{}).then(()=>api(`/api/images/${encodeURIComponent(im.id)}`,'PUT',copy)).then(result=>{
    if(revisions.get(im.id)===rev) {saveFailures.delete(im.id);const current=state.images.find(i=>i.id===im.id);if(current) Object.assign(current,result);}
  }).catch(e=>{if(revisions.get(im.id)===rev)saveFailures.set(im.id,{image:im,payload:copy});setSaveStatus(true);toast(`Image non enregistrée : ${e.message}`,true);throw e;}).finally(()=>{saveCount--;if(saveQueues.get(im.id)===pending) saveQueues.delete(im.id);setSaveStatus();});
  saveQueues.set(im.id,pending);pending.catch(()=>{});return pending;
}
function scheduleGroupSave(input) {const im=currentImage(),value=input.value.trim();if(!im||!value)return;im.group=value;pendingGroups.set(im.id,im);clearTimeout(groupSaveTimer);groupSaveTimer=setTimeout(commitGroupSaves,450);}
function commitGroupSaves() {clearTimeout(groupSaveTimer);for(const im of pendingGroups.values())queueSave(im,{group:im.group}).catch(()=>{});pendingGroups.clear();}
async function flushSaves() {commitGroupSaves();await Promise.all([...saveQueues.values()]);if(saveFailures.size)throw new Error('Des annotations ne sont pas enregistrées. Utilisez « Réessayer » en haut de la page avant de poursuivre.');}
async function retrySaves() {const failures=[...saveFailures.values()];await Promise.all(failures.map(({image,payload})=>queueSave(image,{...payload,boxes:image.boxes,reviewed:image.reviewed})));toast('Modifications enregistrées.');}
function remember(im) {
  const history=editor.history.get(im.id)||[];history.push({boxes:structuredClone(im.boxes),reviewed:im.reviewed});if(history.length>50) history.shift();editor.history.set(im.id,history);editor.redo.set(im.id,[]);
}
function changed(im) {im.reviewed=false;queueSave(im);refreshAnnotationAside();drawEditor();}
function undo(redo=false) {
  const im=currentImage();if(!im)return;const from=redo?editor.redo:editor.history,to=redo?editor.history:editor.redo;
  const list=from.get(im.id)||[],last=list.pop();if(!last)return;
  const target=to.get(im.id)||[];target.push({boxes:structuredClone(im.boxes),reviewed:im.reviewed});to.set(im.id,target);
  Object.assign(im,last);editor.selected=-1;queueSave(im);refreshAnnotationAside();drawEditor();
}
function initEditor() {
  const im=currentImage(),canvas=$('#annotation-canvas');if(!im||!canvas)return;
  const image=new Image();editor.image=null;editor.drag=null;
  image.onload=()=>{if(route==='annotate'&&currentImage()?.id===im.id){editor.image=image;drawEditor();}};
  image.src=im.url;
  canvas.addEventListener('pointerdown',editorDown);canvas.addEventListener('pointermove',editorMove);canvas.addEventListener('pointerup',editorUp);canvas.addEventListener('pointercancel',()=>{editor.drag=null;drawEditor();});
  canvas.addEventListener('wheel',e=>{e.preventDefault();editor.zoom=Math.max(1,Math.min(5,editor.zoom*(e.deltaY<0?1.15:1/1.15)));if(editor.zoom===1)editor.pan={x:0,y:0};drawEditor();},{passive:false});
  canvas.classList.toggle('select-tool',editor.tool==='select');drawEditor();
}
function getCanvasPoint(e) {const r=$('#annotation-canvas').getBoundingClientRect();return {x:e.clientX-r.left,y:e.clientY-r.top};}
const clamp = v=>Math.max(0,Math.min(1,v));
function normalizedPoint(p) {const r=editor.rect;return {x:clamp((p.x-r.x)/r.w),y:clamp((p.y-r.y)/r.h)};}
function drawEditor() {
  const canvas=$('#annotation-canvas'),im=currentImage();if(!canvas||!im)return;
  const rect=canvas.getBoundingClientRect(),dpr=Math.min(window.devicePixelRatio||1,2);canvas.width=Math.round(rect.width*dpr);canvas.height=Math.round(rect.height*dpr);
  const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);ctx.clearRect(0,0,rect.width,rect.height);
  if(!editor.image){ctx.fillStyle='#9db293';ctx.font='12px sans-serif';ctx.textAlign='center';ctx.fillText('Chargement de l’image…',rect.width/2,rect.height/2);return;}
  const fit=Math.min((rect.width-30)/im.width,(rect.height-30)/im.height),scale=fit*editor.zoom,w=im.width*scale,h=im.height*scale;
  const r={x:(rect.width-w)/2+editor.pan.x,y:(rect.height-h)/2+editor.pan.y,w,h};editor.rect=r;
  ctx.drawImage(editor.image,r.x,r.y,w,h);ctx.font='10px -apple-system,sans-serif';ctx.textAlign='left';
  let boxes=im.boxes.map(b=>({...b}));if(editor.drag?.kind==='draw') boxes.push(editor.drag.box);else if(editor.drag?.box) boxes[editor.drag.index]=editor.drag.box;
  boxes.forEach((b,index)=>{
    const c=classById(b.class_id),color=safeColor(c?.color),x=r.x+b.x*r.w,y=r.y+b.y*r.h,bw=b.w*r.w,bh=b.h*r.h;
    ctx.strokeStyle=color;ctx.lineWidth=index===editor.selected?2.2:1.5;ctx.fillStyle=color+'14';ctx.fillRect(x,y,bw,bh);ctx.strokeRect(x,y,bw,bh);
    const text=c?.name||'Classe inconnue',tw=ctx.measureText(text).width+12;ctx.fillStyle=color;const labelY=Math.max(r.y,y-20);ctx.fillRect(x,labelY,tw,19);ctx.fillStyle='#fff';ctx.fillText(text,x+6,labelY+13);
    if(index===editor.selected){ctx.fillStyle='#fff';ctx.strokeStyle=color;[[x,y],[x+bw,y],[x,y+bh],[x+bw,y+bh]].forEach(([hx,hy])=>{ctx.fillRect(hx-3,hy-3,6,6);ctx.strokeRect(hx-3,hy-3,6,6);});}
  });
  $('#canvas-zoom').textContent=`${Math.round(editor.zoom*100)}%`;
}
function editorDown(e) {
  if(e.button!==0||!editor.rect||!editor.image)return;
  const im=currentImage(),p=getCanvasPoint(e),r=editor.rect;
  const canvas=$('#annotation-canvas');canvas.focus();canvas.setPointerCapture(e.pointerId);
  if(editor.space){editor.drag={kind:'pan',start:p,original:{...editor.pan}};return;}
  if(p.x<r.x||p.x>r.x+r.w||p.y<r.y||p.y>r.y+r.h)return;
  const n=normalizedPoint(p);
  if(editor.tool==='draw') {
    if(activeClassId===null)return toast('Ajoutez une classe avant de dessiner.',true);
    editor.selected=-1;editor.drag={kind:'draw',start:n,box:{class_id:activeClassId,x:n.x,y:n.y,w:0,h:0}};
  } else {
    let handle=null,index=-1;
    if(editor.selected>=0){const b=im.boxes[editor.selected];if(b){const corners=[[b.x,b.y],[b.x+b.w,b.y],[b.x,b.y+b.h],[b.x+b.w,b.y+b.h]];const near=corners.findIndex(([x,y])=>Math.hypot(p.x-(r.x+x*r.w),p.y-(r.y+y*r.h))<9);if(near>=0){handle=near;index=editor.selected;}}}
    if(index<0) for(let i=im.boxes.length-1;i>=0;i--){const b=im.boxes[i];if(n.x>=b.x&&n.x<=b.x+b.w&&n.y>=b.y&&n.y<=b.y+b.h){index=i;break;}}
    editor.selected=index;
    if(index>=0) {const b=im.boxes[index];editor.drag={kind:handle!==null?'resize':'move',index,start:n,original:{...b},box:{...b},handle};}
    refreshAnnotationAside();
  }
  drawEditor();
}
function editorMove(e) {
  const d=editor.drag;if(!d||!editor.rect)return;
  const p=getCanvasPoint(e);
  if(d.kind==='pan'){editor.pan={x:d.original.x+p.x-d.start.x,y:d.original.y+p.y-d.start.y};drawEditor();return;}
  const n=normalizedPoint(p);
  if(d.kind==='draw') Object.assign(d.box,{x:Math.min(n.x,d.start.x),y:Math.min(n.y,d.start.y),w:Math.abs(n.x-d.start.x),h:Math.abs(n.y-d.start.y)});
  if(d.kind==='move') Object.assign(d.box,{x:Math.max(0,Math.min(1-d.original.w,d.original.x+n.x-d.start.x)),y:Math.max(0,Math.min(1-d.original.h,d.original.y+n.y-d.start.y))});
  if(d.kind==='resize') {const b=d.original,opposite=[[b.x+b.w,b.y+b.h],[b.x,b.y+b.h],[b.x+b.w,b.y],[b.x,b.y]][d.handle];Object.assign(d.box,{x:Math.min(n.x,opposite[0]),y:Math.min(n.y,opposite[1]),w:Math.abs(n.x-opposite[0]),h:Math.abs(n.y-opposite[1])});}
  drawEditor();
}
function editorUp() {
  const d=editor.drag;if(!d)return;editor.drag=null;
  if(d.kind==='pan')return;
  const im=currentImage();if(d.box.w*im.width>=3&&d.box.h*im.height>=3){if(d.kind==='draw'){remember(im);im.boxes.push(d.box);editor.selected=im.boxes.length-1;changed(im);}else if(JSON.stringify(d.box)!==JSON.stringify(d.original)){remember(im);im.boxes[d.index]=d.box;changed(im);}}
  drawEditor();refreshAnnotationAside();
}
function switchImage(id) {selectedImageId=id;editor.selected=-1;editor.zoom=1;editor.pan={x:0,y:0};render();}
function nextImage(delta=1) {const index=state.images.indexOf(currentImage());const next=state.images[index+delta];if(next)switchImage(next.id);}
async function verifyImage() {const im=currentImage();if(!im||verifyingId)return;verifyingId=im.id;try{im.reviewed=true;await queueSave(im);toast(im.boxes.length?'Image vérifiée.':'Image vérifiée sans objet.');if(route==='annotate'&&currentImage()?.id===im.id){nextImage();if(currentImage()?.id===im.id)refreshAnnotationAside();}}finally{verifyingId=null;}}
async function autoAnnotate() {
  const im=currentImage();if(!im || !state.model.available)return;
  if(im.boxes.length && !await confirmDialog('Remplacer les rectangles ?','Les propositions du modèle remplaceront les rectangles actuels. Vous pourrez annuler cette action.','Remplacer')) return;
  toast('Le modèle analyse cette image…');
  const result=await api('/api/predict','POST',{image_id:im.id,conf:.35});
  const mapped=result.boxes.map(b=>({...b,class_id:classById(b.class_id)?.id ?? state.project.classes.find(c=>c.name===b.name)?.id ?? null})).filter(b=>b.class_id!==null && classById(b.class_id));
  remember(im);im.boxes=mapped.map(({class_id,x,y,w,h})=>({class_id,x,y,w,h}));editor.selected=-1;changed(im);
  toast(`${im.boxes.length} proposition${im.boxes.length>1?'s':''}. Vérifiez-les avant de valider.`);
}
function renderTrain() {
  const job=trainingJob(),active=jobActive(job),last=job?.metrics?.at(-1);
  return heading('03 / APPRENTISSAGE','Vos exemples deviennent un modèle.','L’apprentissage se fait sur votre Mac. Le Raspberry utilisera ensuite le résultat.')+
    `<div class="content-grid"><div><section class="card card-pad"><div class="section-title"><h2>Préparer les données</h2><span id="ready-badge" class="badge">Vérification…</span></div><div id="dataset-check">${check?renderCheck(check):'<div class="loading" style="padding:30px">Vérification des images…</div>'}</div></section><section class="card card-pad gap-top"><div class="section-title"><h2>Apprentissage</h2>${job?jobBadge(job):'<span class="badge">Pas encore lancé</span>'}</div><p style="font-size:11px">${job?`Expérience ${E(job.id.slice(0,8))} · ${dateFmt(job.created_at)}`:'Les mesures apparaîtront après les premières époques. Aucune courbe n’est simulée.'}</p><div class="training-metrics">${[['mAP50–95',last?.map5095],['mAP50',last?.map50],['Précision',last?.precision],['Rappel',last?.recall]].map(([l,v])=>`<div class="metric"><span>${l}</span><strong>${v===undefined?'—':fmt(v)}</strong></div>`).join('')}</div>${job?`<div class="summary-line"><span>${active?'Apprentissage en cours':job.status==='done'?'Apprentissage terminé':'Progression enregistrée'}</span><b>${job.epoch||0} / ${job.epochs||job.config?.epochs||0} époques</b></div><div class="progress"><span style="width:${Math.min(100,(job.epoch||0)/(job.epochs||job.config?.epochs||1)*100)}%"></span></div>`:''}${renderChart(job)}<div class="note gap-top">Le mAP mesure la qualité sur les images de validation. Vérifiez aussi le modèle sur une scène nouvelle avant de l’utiliser sur le robot.</div>${job?.error?`<div class="note red gap-top">${E(job.error)}</div>`:''}<details class="advanced"><summary>Journal de l’expérience</summary><pre class="log">${E((job?.log||['Aucun entraînement lancé.']).join('\n'))}</pre></details>${job?.status==='done'?button('Tester le modèle obtenu','go-test','primary','play'):active?button('Arrêter l’entraînement','stop-training','danger','stop'):''}</section>${state.jobs.length?`<section class="card card-pad gap-top"><h3>Expériences récentes</h3>${jobsOf('train').slice(0,5).map(j=>`<div class="job-item"><span>${icon('spark')}</span><div class="grow"><strong>${E(j.config?.model||'YOLO')}</strong><small>${dateFmt(j.created_at)} · ${j.epoch||0} époques</small></div>${jobBadge(j)}${button('Voir','view-job','small',null,`data-id="${E(j.id)}"`)}</div>`).join('') || '<p style="font-size:11px">Pas encore d’entraînement.</p>'}</section>`:''}</div><aside class="aside-stack"><section class="card card-pad"><h2 style="font-size:15px">Entraînement conseillé</h2><p style="font-size:11px;margin-top:8px">Un petit modèle préentraîné, adapté à une première expérience.</p><label class="form-field"><span>Durée de l’apprentissage</span><select id="train-epochs">${[[10,'Essai rapide · 10 époques'],[30,'Équilibré · 30 époques'],[60,'Plus approfondi · 60 époques']].map(([v,l])=>`<option value="${v}" ${trainingConfig.epochs===v?'selected':''}>${l}</option>`).join('')}</select></label><div class="summary-line"><span>Moteur</span><b>${state.capabilities.yolo?'Disponible':'À installer'}</b></div><div class="summary-line"><span>Calcul</span><b>${E(state.capabilities.device||'Détection automatique')}</b></div><details class="advanced"><summary>Réglages avancés</summary><label class="form-field"><span>Modèle de base</span><select id="train-model"><option value="yolo26n.pt" ${trainingConfig.model==='yolo26n.pt'?'selected':''}>YOLO26 nano</option><option value="yolo11n.pt" ${trainingConfig.model==='yolo11n.pt'?'selected':''}>YOLO11 nano</option></select></label><div class="form-two"><label class="form-field"><span>Taille d’image</span><select id="train-imgsz">${[320,480,640].map(v=>`<option ${trainingConfig.imgsz===v?'selected':''}>${v}</option>`).join('')}</select></label><label class="form-field"><span>Lot de calcul</span><select id="train-batch">${[1,2,4,8,16].map(v=>`<option ${trainingConfig.batch===v?'selected':''}>${v}</option>`).join('')}</select></label></div><label class="form-field"><span>Appareil</span><select id="train-device">${[['auto','Automatique'],['mps','Apple Silicon (MPS)'],['cpu','Processeur (CPU)']].map(([v,l])=>`<option value="${v}" ${trainingConfig.device===v?'selected':''}>${l}</option>`).join('')}</select></label></details>${button(active?'Entraînement en cours…':'Lancer l’entraînement','start-training','primary full','spark',!state.capabilities.yolo || active?'disabled':'')}${!state.capabilities.yolo?`<div class="note amber gap-top">Lancez <strong>Install-YOLO.command</strong> dans le dossier de l’application, puis redémarrez Vision Lab. L’installation nécessite Internet.</div>`:''}<p style="font-size:9px;margin-top:12px">Le premier lancement télécharge les poids préentraînés. Les données sont figées pour chaque expérience.</p></section><section class="card card-pad"><h3>Votre jeu de données</h3><p style="font-size:11px;margin:9px 0 14px">Format standard YOLO, utilisable aussi dans d’autres outils.</p><a class="button full small" href="/api/dataset/download" download>${icon('download')}Télécharger le dataset</a><div class="note gap-top">Une session de validation doit être différente des sessions d’apprentissage. Trois sessions permettent une répartition automatique.</div>${button('Répartir les sessions','split','full small gap-top','layers')}</section></aside></div>`;
}
async function loadCheck() {
  try {check=await api('/api/dataset/check');const area=$('#dataset-check');if(area)area.innerHTML=renderCheck(check);const b=$('#ready-badge');if(b){b.textContent=check.ready?'Prêt à essayer':'À préparer';b.className='badge '+(check.ready?'green':'amber');}const start=$('[data-action="start-training"]');if(start)start.disabled=!state.capabilities.yolo || !check.ready || jobActive(trainingJob());}
  catch(e){if($('#dataset-check'))$('#dataset-check').innerHTML=`<div class="note red">${E(e.message)}</div>`;}
}
function renderCheck(c) {
  const counts=c.counts||{};const total=(counts.train||0)+(counts.val||0)+(counts.test||0);
  return `<div class="split-bar"><i style="width:${(counts.train||0)/Math.max(1,total)*100}%"></i><i style="width:${(counts.val||0)/Math.max(1,total)*100}%"></i><i style="width:${(counts.test||0)/Math.max(1,total)*100}%"></i></div><div class="split-legend"><span><b>${counts.train||0}</b> Apprentissage</span><span><b>${counts.val||0}</b> Validation</span><span><b>${counts.test||0}</b> Test</span></div><div class="readiness-list">${(c.errors||[]).map(err=>`<div class="check-row bad">${icon('alert')}<div>${E(err)}</div></div>`).join('')}${c.ready?`<div class="check-row">${icon('circleCheck')}<div>Les images vérifiées sont prêtes pour une expérience.<p>Le résultat dépendra de leur diversité et de la qualité des rectangles.</p></div></div>`:''}</div>${(c.warnings||[]).length?`<details class="advanced"><summary>${c.warnings.length} conseil${c.warnings.length>1?'s':''} pour un résultat plus fiable</summary>${c.warnings.map(w=>`<p style="margin:8px 0;font-size:10px">${E(w)}</p>`).join('')}</details>`:''}${(c.classes||[]).length?`<table class="class-table"><thead><tr><th>Classe</th><th>Apprent.</th><th>Validation</th><th>Test</th></tr></thead><tbody>${c.classes.map(cl=>`<tr><td>${E(cl.name)}</td><td>${cl.train||0}</td><td>${cl.val||0}</td><td>${cl.test||0}</td></tr>`).join('')}</tbody></table>`:''}${!c.ready?button('Revenir aux images','go-images','small','image'):''}`;
}
function renderChart(j) {
  const metrics=j?.metrics||[];
  if(!metrics.length)return '<div class="chart-empty">Les premières mesures apparaîtront ici après la validation du modèle.</div>';
  const width=620,height=210,left=36,bottom=180,top=15;
  const series=[['map50','var(--chart-primary)'],['map5095','var(--chart-secondary)']];
  return `<svg class="chart" viewBox="0 0 ${width} ${height}" role="img" aria-label="Evolution du mAP50 et du mAP50–95 par époque">${[0,.25,.5,.75,1].map(v=>`<line x1="${left}" x2="600" y1="${bottom-v*(bottom-top)}" y2="${bottom-v*(bottom-top)}" stroke="var(--line)"/><text x="25" y="${bottom-v*(bottom-top)+3}" text-anchor="end" font-size="8" fill="var(--muted)">${Math.round(v*100)}</text>`).join('')}${series.map(([key,color])=>{const points=metrics.filter(m=>Number.isFinite(m[key])).map(m=>`${left+(m.epoch-1)/Math.max(1,(j.epochs||j.config?.epochs||metrics.length)-1)*564},${bottom-Math.max(0,Math.min(1,m[key]))*(bottom-top)}`);return `<polyline points="${points.join(' ')}" fill="none" stroke="${color}" stroke-width="2.2"/>${points.length===1?`<circle cx="${points[0].split(',')[0]}" cy="${points[0].split(',')[1]}" r="3" fill="${color}"/>`:''}`;}).join('')}<text x="${left}" y="200" font-size="8" fill="var(--muted)">Époque 1</text><text x="600" y="200" text-anchor="end" font-size="8" fill="var(--muted)">${j.epochs||j.config?.epochs||metrics.length}</text></svg><div class="chart-labels"><span><i style="background:var(--chart-primary)"></i>mAP50</span><span><i style="background:var(--chart-secondary)"></i>mAP50–95</span></div>`;
}
async function startTraining() {
  await flushSaves();check=await api('/api/dataset/check');if(!check.ready){loadCheck();return toast('Préparez les données avant de lancer l’entraînement.',true);}
  const result=await api('/api/train','POST',trainingConfig);activeJobId=result.id;await refresh();toast('Entraînement démarré. Vous pouvez suivre les mesures ici.');
}
function renderTest() {
  const model=state.model.available,job=jobsOf('train').find(j=>j.id===state.model.job_id)||jobsOf('train').find(j=>j.status==='done');
  return heading('04 / LE RÉSULTAT','Le voir fonctionner, pour de vrai.','Testez une scène nouvelle, puis préparez le modèle pour le Raspberry.',button('Connecter le Raspberry','pi','','cpu'))+
    `<div class="content-grid"><div><section class="card card-pad"><div class="section-title"><h2>Tester mon modèle</h2><span class="badge ${model?'green':'amber'}">${model?'Modèle disponible':'Entraînement nécessaire'}</span></div><p style="font-size:11px">Une image de test doit montrer une scène que le modèle n’a pas apprise.</p><div class="actions gap-top">${button('Choisir une image','test-import','','upload',!model?'disabled':'')}${button('Depuis le Raspberry','test-pi','','camera',!model||!state.project.pi_url?'disabled':'')}${button(predictionBusy?'Analyse en cours…':'Analyser l’image','predict','primary','play',!model||!testImage||predictionBusy?'disabled':'')}</div>${state.images.some(i=>i.split==='test')?`<label class="form-field"><span>Ou une image du jeu de test</span><select id="test-dataset-image"><option value="">Choisir une image…</option>${state.images.filter(i=>i.split==='test').map(i=>`<option value="${E(i.id)}" ${testImage?.id===i.id?'selected':''}>${E(i.name)}</option>`).join('')}</select></label>`:''}<div class="prediction-stage">${testImage?'<canvas id="prediction-canvas" aria-label="Image test et détections du modèle"></canvas>':`<div class="empty">${icon('play')}<h2>${model?'À votre modèle de jouer':'Un modèle est nécessaire'}</h2><p>${model?'Choisissez une photo nouvelle. Les rectangles affichés seront les vraies prédictions de votre modèle.':'Vérifiez vos annotations puis lancez un entraînement pour tester votre robot.'}</p>${!model?button('Préparer l’entraînement','go-train','primary','arrow'):''}</div>`}</div>${testImage?`<div class="prediction-facts"><span><b>${E(testImage.name)}</b></span><span><b>${testResult?.boxes?.length ?? '—'}</b> objets</span><span><b>${testResult?Math.round(testResult.elapsed_ms)+' ms':'—'}</b> sur le Mac</span></div>`:''}<label class="form-field"><span>Seuil de confiance <b id="confidence-value">${Math.round((testImage?.conf||.35)*100)}%</b></span><input id="predict-confidence" type="range" min="0.05" max="0.95" step="0.05" value="${testImage?.conf||.35}" ${!model?'disabled':''}><small>Un seuil plus bas affiche plus de propositions. Relancez l’analyse après un changement.</small></label>${testResult?`<div class="note">${testResult.boxes.length?'Inspectez les objets manqués, les mauvaises classes et les rectangles imprécis. Ces scènes sont de bons prochains exemples à annoter.':'Aucun objet détecté à ce seuil. Essayez une autre scène ou un seuil plus bas.'}</div>`:''}</section><div class="callout"><h3>Le test donne la prochaine étape.</h3><p>Un objet mal reconnu ? Ajoutez des exemples de cette situation, annotez-les, puis entraînez une nouvelle version. Gardez d’autres scènes pour mesurer son progrès.</p>${button('Enrichir mes images','go-images','small','arrow')}</div></div><aside class="aside-stack"><section class="card card-pad"><h2 style="font-size:15px">Préparer le Raspberry Pi</h2><p style="font-size:11px;margin:9px 0">Exportez le modèle, puis transférez-le au Pi connecté.</p><div class="export-option">${icon('cpu')}<div class="grow"><h3>PiVision 8 <span class="badge green">SO-100</span></h3><p>YOLO26 nano · 3 profils NCNN. Téléchargez le ZIP à partager avec le pilote du Pi.</p></div>${button('Exporter','export-pivision8','small',null,!model||state.jobs.some(jobActive)?'disabled':'')}</div><div class="export-option">${icon('cpu')}<div class="grow"><h3>NCNN standard</h3><p>Adapté à l’inférence sur Raspberry Pi.</p></div>${button('Exporter','export-ncnn','small',null,!model||state.jobs.some(jobActive)?'disabled':'')}</div><div class="export-option">${icon('layers')}<div class="grow"><h3>ONNX</h3><p>Pour un autre moteur d’inférence.</p></div>${button('Exporter','export-onnx','small',null,!model||state.jobs.some(jobActive)?'disabled':'')}</div><div class="export-list">${state.exports.map(ex=>`<div><span>${icon('check')}</span><span class="grow" title="${E(ex.name)}">${E(ex.name)}</span><a href="${E(ex.url)}" download class="button small icon-only" aria-label="Télécharger ${E(ex.name)}">${icon('download')}</a>${ex.format==='ncnn'?button('','deploy','small icon-only','upload',`data-id="${E(ex.id)}" ${!state.project.pi_url?'disabled':''} title="Envoyer au Raspberry" aria-label="Envoyer au Raspberry"`):''}</div>`).join('')}</div>${jobsOf('export').slice(0,2).map(j=>`<div class="job-item"><div class="grow"><strong>Export ${E(j.config?.format||'modèle')}</strong><small>${j.error?E(j.error):dateFmt(j.created_at)}</small></div>${jobBadge(j)}</div>`).join('')}<div class="note gap-top">La vitesse réelle dépend du Pi, de la caméra et de la scène. Mesurez-la sur votre robot après le transfert.</div></section><section class="card card-pad"><h3>Le modèle de cette expérience</h3>${model?`<div class="summary-line"><span>Base</span><b>${E(job?.config?.model||'YOLO')}</b></div><div class="summary-line"><span>mAP50–95</span><b>${fmt(job?.metrics?.at(-1)?.map5095)}</b></div>${job?.model_url?`<a class="button full small gap-top" href="${E(job.model_url)}" download>${icon('download')}Télécharger best.pt</a>`:''}<p style="font-size:10px;margin-top:12px">Le modèle conserve les classes et les données de son entraînement.</p>`:'<p style="font-size:11px;margin-top:9px">Aucun entraînement terminé.</p>'}</section><section class="card card-pad"><h3>Connexion au robot</h3><p style="font-size:11px;margin:9px 0">Le transfert sauvegarde le modèle sur le Pi. Le programme du robot choisit quand l’utiliser.</p>${button('Configurer le Raspberry','pi','full small','link')}</section></aside></div>`;
}
function drawPrediction() {
  const canvas=$('#prediction-canvas');if(!canvas||!testImage)return;
  const src=testImage.data_url||testImage.url,image=new Image();
  image.onload=()=>{if(!$('#prediction-canvas')||src!==(testImage?.data_url||testImage?.url))return;canvas.width=image.naturalWidth;canvas.height=image.naturalHeight;const ctx=canvas.getContext('2d');ctx.drawImage(image,0,0);const thickness=Math.max(2,image.width/400),fontSize=Math.max(13,image.width/55);ctx.font=`600 ${fontSize}px sans-serif`;ctx.lineWidth=thickness;(testResult?.boxes||[]).forEach(b=>{const color=safeColor(state.project.classes.find(c=>c.name===b.name)?.color),x=b.x*image.width,y=b.y*image.height,w=b.w*image.width,h=b.h*image.height,text=`${b.name} ${Math.round((b.confidence||0)*100)}%`;ctx.strokeStyle=color;ctx.strokeRect(x,y,w,h);ctx.fillStyle=color;const ly=Math.max(0,y-fontSize-10);ctx.fillRect(x,ly,ctx.measureText(text).width+12,fontSize+10);ctx.fillStyle='#fff';ctx.fillText(text,x+6,ly+fontSize+1);});};image.src=src;
}
async function predict() {
  if(!testImage||predictionBusy)return;const target=testImage;predictionBusy=true;testResult=null;render();
  try {const result=await api('/api/predict','POST',{...(target.id?{image_id:target.id}:{data_url:target.data_url}),conf:target.conf||.35});if(testImage===target)testResult=result;}
  finally {predictionBusy=false;render();}
}
async function exportModel(format) {const result=await api('/api/export','POST',{format,imgsz:trainingConfig.imgsz});await refresh();toast(`Conversion ${format.toUpperCase()} démarrée.`);}

function showDialog(title,body,footer='',className='') {
  const d=$('#dialog');if(d.open)closeDialog();d.className=className;
  $('#dialog-content').innerHTML=`<div class="dialog-head"><h2 id="dialog-title">${title}</h2>${button('','close-dialog','ghost icon-only','x','aria-label="Fermer"')}</div><div class="dialog-body">${body}</div>${footer?`<div class="dialog-footer">${footer}</div>`:''}`;d.showModal();
}
function closeDialog() {stopCamera();$('#dialog').close();}
$('#dialog').addEventListener('cancel',()=>stopCamera());
function confirmDialog(title,description,confirmText='Confirmer') {
  return new Promise(resolve=>{
    showDialog(title,`<p>${E(description)}</p>`,button('Annuler','confirm-cancel')+button(E(confirmText),'confirm-yes','primary'));
    const d=$('#dialog');const done=value=>{d.removeEventListener('close',onClose);d.removeEventListener('click',onClick);closeDialog();resolve(value);};const onClose=()=>done(false);const onClick=e=>{const action=e.target.closest('[data-action]')?.dataset.action;if(action==='confirm-yes')done(true);if(action==='confirm-cancel')done(false);};d.addEventListener('close',onClose,{once:true});d.addEventListener('click',onClick);
  });
}
function projectDialog(start=false) {
  showDialog(start?'Votre robot, vos objets.':'Réglages du projet',`<p>${start?'Donnez un nom à votre projet et choisissez les objets à reconnaître. Vous pourrez ajouter des classes à tout moment.':'Un seul atelier local, avec toutes vos images et expériences.'}</p><label class="form-field"><span>Nom du projet</span><input id="project-name" value="${E(state.project.name)}" maxlength="80" required></label><div class="section-title gap-top"><h3>Objets à reconnaître</h3><span class="badge" id="project-class-count">${state.project.classes.length}</span></div><div id="project-classes">${renderClasses(true)}</div><form class="class-add" id="dialog-class-form"><input id="dialog-class-name" placeholder="Ex. tasse, cube, pince…" maxlength="60" required aria-label="Nom de la classe"><button class="button" type="submit">${icon('plus')}Ajouter</button></form><div class="note">Une classe décrit un type d’objet. Encadrez chaque objet de ce type dans vos images, même s’il y en a plusieurs.</div>${!start?`<div class="actions"><a class="button small" href="/api/backup" download>${icon('download')}Sauvegarder</a>${button('Restaurer une sauvegarde','restore','small','upload')}</div>`:''}`,button('Fermer','close-dialog')+button(start?'Ajouter mes images':'Enregistrer','save-project','primary','arrow',`data-start="${start}"`));
}
async function addClass(name,dialog=false) {
  if(!name.trim())return;
  await api('/api/classes','POST',{name:name.trim()});await refresh(!dialog);
  if(dialog){$('#project-classes').innerHTML=renderClasses(true);$('#project-class-count').textContent=state.project.classes.length;$('#dialog-class-name').value='';$('#dialog-class-name').focus();}
  toast('Classe ajoutée.');
}
function splitDialog() {
  const groups=[...new Set(state.images.map(i=>i.group))];
  showDialog('Des scènes différentes pour chaque usage.',`<p>Le modèle apprend sur les images d’apprentissage. La validation suit son progrès. Le test vérifie le résultat sur des scènes gardées à l’écart.</p><div class="note">Les images d’une même session restent ensemble. Une répartition automatique nécessite au moins trois sessions vérifiées.</div><div class="form-two"><label class="form-field"><span>Validation (%)</span><input id="split-validation" type="number" min="5" max="40" value="20"></label><label class="form-field"><span>Test (%)</span><input id="split-test" type="number" min="5" max="30" value="10"></label></div><h3 class="gap-top">Ou répartissez les sessions vous-même</h3>${groups.map(g=>{const images=state.images.filter(i=>i.group===g);const split=images.every(i=>i.split===images[0].split)?images[0].split:'';return `<label class="form-field"><span>${E(g)} · ${images.length} images</span><select data-session-split="${E(g)}"><option value="" ${!split?'selected':''} disabled>Usages différents (à corriger)</option>${[['train','Apprentissage'],['val','Validation'],['test','Test']].map(([v,l])=>`<option value="${v}" ${split===v?'selected':''}>${l}</option>`).join('')}</select></label>`;}).join('')}`,button('Fermer','close-dialog')+button('Répartir automatiquement','auto-split','primary','layers'));
}
async function assignSession(group,split) {
  const images=state.images.filter(i=>i.group===group);
  for(const im of images){im.split=split;await queueSave(im,{split});}
  toast(`${images.length} image${images.length>1?'s':''} de la session en ${({train:'apprentissage',val:'validation',test:'test'})[split]}.`);
  check=null;if(route==='train')loadCheck();updateChrome();
}
function piDialog() {
  showDialog('Votre Raspberry, connecté à l’atelier.',`<p>Le petit serveur fourni dans le dossier <strong>pi</strong> transmet les images et reçoit les modèles. Le Mac et le Pi doivent être sur le même réseau.</p><label class="form-field"><span>Adresse du Raspberry</span><input id="pi-url" type="url" placeholder="http://raspberrypi.local:8766" value="${E(state.project.pi_url)}"><small>L’adresse affichée par le serveur Vision Lab du Raspberry.</small></label><label class="form-field"><span>Clé de connexion</span><input id="pi-token" type="password" autocomplete="off" placeholder="${state.project.pi_token_set?'Clé déjà enregistrée · laissez vide pour la conserver':'La clé choisie au lancement du serveur Pi'}"><small>La clé permet au laboratoire d’accéder à la caméra et de transférer le modèle.</small></label><div id="pi-result" class="note">${piConnected?'La dernière vérification a réussi.':'Enregistrez l’adresse et la clé, puis vérifiez la connexion.'}</div><details class="advanced"><summary>Comment démarrer le serveur du Pi ?</summary><p style="font-size:11px;margin:10px 0">Ouvrez le guide dans le dossier de l’application : installation de la caméra, lancement du serveur et création de la clé y sont expliqués.</p><p style="font-size:11px">Le transfert de modèle ne déclenche aucun mouvement du robot.</p></details>`,button('Fermer','close-dialog')+button('Enregistrer & vérifier','save-pi','primary','link'));
}
async function savePi() {
  const url=$('#pi-url').value.trim(),token=$('#pi-token').value;
  await api('/api/project','POST',{pi_url:url,...(token?{pi_token:token}:{})});await refresh(false);
  const box=$('#pi-result');box.textContent='Vérification de la connexion…';
  try {const r=await api('/api/pi/status');piConnected=r.ok===true;if(!piConnected)throw new Error(r.error||'Le Pi ne confirme pas la connexion.');box.className='note green';box.textContent='Connexion réussie. La capture et le transfert sont disponibles.';toast('Raspberry connecté.');}
  catch(e){piConnected=false;box.className='note red';box.textContent=e.message;}
  updateChrome();
}
function cameraDialog() {
  cameraCaptured=0;cameraSession=sessionName('Capture');cameraType='mac';
  showDialog('Des exemples depuis la caméra.',`<div class="segmented"><button class="active" data-action="camera-mac">Caméra du Mac</button><button data-action="camera-pi">Raspberry Pi</button></div><div class="camera-preview" id="camera-preview"><div class="camera-placeholder">Démarrez la caméra pour voir la scène.</div></div><div class="form-two"><label class="form-field"><span>Session de capture</span><input id="camera-group" value="${E(cameraSession)}" maxlength="100"></label><label class="form-field"><span>Usage de cette session</span><select id="camera-split"><option value="train">Apprentissage</option><option value="val">Validation</option><option value="test">Test</option></select></label></div><div class="camera-control">${button('Démarrer la caméra','camera-start','','camera')}<small id="capture-count">0 image capturée</small>${button('Capturer','camera-capture','primary','camera','disabled')}</div><div class="note">Changez de scène entre les sessions : angle, éclairage, fond ou distance. Les images capturées seront à annoter ensuite.</div>`,button('Voir mes images','camera-done','primary','arrow'),'camera');
}
function stopCamera() {
  cameraActive=false;clearTimeout(piTimer);piTimer=null;if(cameraStream)cameraStream.getTracks().forEach(t=>t.stop());cameraStream=null;
  if($('#camera-preview'))$('#camera-preview').innerHTML='<div class="camera-placeholder">Démarrez la caméra pour voir la scène.</div>';
}
async function startCamera() {
  stopCamera();
  if(cameraType==='mac') {
    if(!navigator.mediaDevices?.getUserMedia)throw new Error('La caméra doit être ouverte depuis localhost.');
    const stream=await navigator.mediaDevices.getUserMedia({video:{width:{ideal:1280},height:{ideal:720}},audio:false});
    if(!$('#dialog').open||!$('#camera-preview')){stream.getTracks().forEach(t=>t.stop());return;}
    cameraStream=stream;$('#camera-preview').innerHTML='<video autoplay muted playsinline id="camera-video"></video><span class="badge dark">CAMÉRA DU MAC</span>';
    $('#camera-video').srcObject=stream;await $('#camera-video').play();cameraActive=true;
  } else {
    if(!state.project.pi_url)throw new Error('Configurez d’abord l’adresse du Raspberry depuis la barre latérale.');
    const health=await api('/api/pi/status');if(!health.ok)throw new Error('Le Raspberry ne confirme pas sa connexion.');piConnected=true;updateChrome();cameraActive=true;
    $('#camera-preview').innerHTML='<img id="pi-camera-image" alt="Image de la caméra Raspberry"><span class="badge dark">RASPBERRY PI</span>';
    await nextPiFrame();
  }
  const cap=$('[data-action="camera-capture"]');if(cap)cap.disabled=!cameraActive;
}
async function nextPiFrame() {
  if(!cameraActive||cameraType!=='pi'||!$('#pi-camera-image'))return;
  try {const r=await fetch('/api/pi/frame?t='+Date.now());if(!r.ok){const data=await r.json().catch(()=>({}));throw new Error(data.error||'La caméra du Raspberry est indisponible.');}const blob=await r.blob();if(!cameraActive||!$('#pi-camera-image'))return;const el=$('#pi-camera-image'),old=el.dataset.blob;el.src=URL.createObjectURL(blob);el.dataset.blob=el.src;if(old)URL.revokeObjectURL(old);piTimer=setTimeout(nextPiFrame,250);}
  catch(e){cameraActive=false;const cap=$('[data-action="camera-capture"]');if(cap)cap.disabled=true;toast(e.message,true);}
}
async function captureFrame() {
  if(!cameraActive)return;
  const group=$('#camera-group').value.trim()||cameraSession,split=$('#camera-split').value;
  if(cameraType==='pi') await api('/api/pi/capture','POST',{group,split});
  else {const v=$('#camera-video');if(!v?.videoWidth)throw new Error('La caméra n’a pas encore fourni d’image.');const c=document.createElement('canvas');c.width=v.videoWidth;c.height=v.videoHeight;c.getContext('2d').drawImage(v,0,0);await api('/api/images','POST',{name:`capture-${Date.now()}.jpg`,data_url:c.toDataURL('image/jpeg',.93),group,split});}
  cameraCaptured++;$('#capture-count').textContent=`${cameraCaptured} capture${cameraCaptured>1?'s':''}`;await refresh(false);toast('Capture enregistrée. Les images identiques sont conservées une seule fois.');
}
function guideDialog() {
  showDialog('Votre premier modèle, pas à pas.',`<p>Commencez avec un ou deux objets, puis améliorez le modèle à partir de ses erreurs.</p><div class="dialog-guide"><div><section><h3>Préparer des scènes variées</h3><p>Ajoutez vos classes, puis importez ou capturez des images. Créez au moins trois sessions distinctes si vous voulez une répartition automatique.</p></section></div><div><section><h3>Annoter et vérifier</h3><p>Encadrez tous les objets de vos classes. Vous pouvez déplacer et redimensionner les rectangles. Validez aussi les images sans cible.</p></section></div><div><section><h3>Lancer une vraie expérience</h3><p>Installez le moteur avec <strong>Install-YOLO.command</strong>. Répartissez les sessions, puis lancez l’entraînement conseillé. Les mesures et les fichiers proviennent de YOLO.</p></section></div><div><section><h3>Tester, exporter, transférer</h3><p>Analysez une photo nouvelle. Exportez en NCNN, connectez le Pi et transférez le paquet. Le modèle doit ensuite être chargé par votre programme sur le robot.</p></section></div></div><details class="advanced"><summary>Sources et outils qui ont inspiré ce parcours</summary><p style="font-size:11px;margin-top:10px"><a href="https://docs.cvat.ai/docs/manual/advanced/single-shape/" target="_blank" rel="noreferrer">CVAT : annotation</a><br><a href="https://docs.roboflow.com/datasets/versions" target="_blank" rel="noreferrer">Roboflow : versions des données</a><br><a href="https://docs.ultralytics.com/modes/train/" target="_blank" rel="noreferrer">Ultralytics : entraînement YOLO</a><br><a href="https://docs.ultralytics.com/guides/raspberry-pi/" target="_blank" rel="noreferrer">Ultralytics : Raspberry Pi et NCNN</a></p></details>`,button('C’est parti','close-dialog','primary'));
}
async function restoreBackup(file) {
  if(!file)return;if(file.size>250*1024*1024)throw new Error('La sauvegarde dépasse 250 Mo.');
  if(!await confirmDialog('Restaurer ce projet ?','Les images, classes et annotations actuelles seront remplacées par la sauvegarde choisie. Téléchargez d’abord une sauvegarde du projet actuel.','Restaurer'))return;
  await api('/api/restore','POST',{data_url:await readDataURL(file)});selectedImageId=null;check=null;testImage=null;testResult=null;await refresh();toast('Projet restauré.');
}

const actions = {
  'go-overview':()=>navigate('overview'),'go-images':()=>navigate('images'),'go-annotate':()=>navigate('annotate'),'go-train':()=>navigate('train'),'go-test':()=>navigate('test'),
  'project':()=>projectDialog(),'start-project':()=>projectDialog(true),'close-dialog':closeDialog,
  'import':()=>$('#file-input').click(),'camera':cameraDialog,'pi':piDialog,'save-pi':savePi,
  'save-project':async el=>{await api('/api/project','POST',{name:$('#project-name').value.trim()});const start=el.dataset.start==='true';closeDialog();await refresh();if(start)navigate('images');toast('Projet enregistré.');},
  'delete-class':async el=>{await api(`/api/classes/${el.dataset.id}`,'DELETE');await refresh(false);$('#project-classes').innerHTML=renderClasses(true);},
  'filter':el=>{filter=el.dataset.filter;render();},
  'open-image':el=>{selectedImageId=el.dataset.id;editor.selected=-1;editor.zoom=1;editor.pan={x:0,y:0};navigate('annotate');},
  'annotation-image':el=>switchImage(el.dataset.id),
  'previous-image':()=>nextImage(-1),'next-image':()=>nextImage(),
  'active-class':el=>{activeClassId=+el.dataset.id;refreshAnnotationAside();},
  'select-box':el=>{editor.selected=+el.dataset.index;drawEditor();refreshAnnotationAside();},
  'delete-box':el=>{const im=currentImage(),index=+el.dataset.index;if(!im||!im.boxes[index])return;remember(im);im.boxes.splice(index,1);editor.selected=-1;changed(im);},
  'tool-draw':()=>{editor.tool='draw';$('[data-action="tool-draw"]')?.classList.add('active');$('[data-action="tool-select"]')?.classList.remove('active');$('#annotation-canvas')?.classList.remove('select-tool');},
  'tool-select':()=>{editor.tool='select';$('[data-action="tool-select"]')?.classList.add('active');$('[data-action="tool-draw"]')?.classList.remove('active');$('#annotation-canvas')?.classList.add('select-tool');},
  'undo':()=>undo(),'redo':()=>undo(true),'zoom-reset':()=>{editor.zoom=1;editor.pan={x:0,y:0};drawEditor();},
  'verify':verifyImage,'auto-annotate':autoAnnotate,
  'delete-image':async()=>{const im=currentImage();if(!im||!await confirmDialog('Supprimer cette image ?',`« ${im.name} » et ses annotations seront supprimées. Les modèles déjà entraînés conserveront leur jeu de données.`,'Supprimer'))return;await flushSaves();await api(`/api/images/${encodeURIComponent(im.id)}`,'DELETE');selectedImageId=null;editor.selected=-1;await refresh();toast('Image supprimée.');},
  'split':splitDialog,'auto-split':async()=>{await flushSaves();await api('/api/split','POST',{validation:+$('#split-validation').value,test:+$('#split-test').value});closeDialog();check=null;await refresh();toast('Sessions réparties.');},
  'start-training':startTraining,'stop-training':async()=>{const j=trainingJob();if(!j||!await confirmDialog('Arrêter l’entraînement ?','Le calcul s’arrêtera. L’expérience sera marquée comme arrêtée et ne sera pas présentée comme un modèle terminé.','Arrêter'))return;await api(`/api/jobs/${j.id}/stop`,'POST',{});await refresh();toast('Arrêt demandé.');},
  'view-job':el=>{activeJobId=el.dataset.id;render();},
  'test-import':()=>$('#test-file-input').click(),
  'test-pi':async()=>{const r=await fetch('/api/pi/frame');if(!r.ok){const data=await r.json().catch(()=>({}));throw new Error(data.error||'Image du Pi indisponible.');}testImage={name:'Scène du Raspberry',data_url:await readDataURL(await r.blob()),conf:.35};testResult=null;render();},
  'predict':predict,'export-pivision8':()=>exportModel('pivision8'),'export-ncnn':()=>exportModel('ncnn'),'export-onnx':()=>exportModel('onnx'),
  'deploy':async el=>{const result=await api('/api/pi/deploy','POST',{export_id:el.dataset.id});if(!result.ok)throw new Error(result.error||'Le Raspberry ne confirme pas le transfert.');toast('Le Raspberry confirme la réception du modèle.');},
  'camera-mac':el=>{stopCamera();cameraType='mac';$$('.dialog-body .segmented button').forEach(b=>b.classList.toggle('active',b===el));$('[data-action="camera-capture"]').disabled=true;},
  'camera-pi':el=>{stopCamera();cameraType='pi';$$('.dialog-body .segmented button').forEach(b=>b.classList.toggle('active',b===el));$('[data-action="camera-capture"]').disabled=true;},
  'camera-start':startCamera,'camera-capture':captureFrame,'camera-done':async()=>{closeDialog();await refresh(false);navigate('images');},
  'restore':()=>$('#restore-input').click(),
  'retry':()=>boot(),'retry-saves':retrySaves
};
document.addEventListener('click',async e=>{
  const el=e.target.closest('[data-action]');if(!el||el.disabled)return;
  if(e.target.closest('select,input')&&el.dataset.action==='select-box')return;
  const handler=actions[el.dataset.action];if(!handler)return;
  e.preventDefault();const disable=el.tagName==='BUTTON'&&!['active-class','tool-draw','tool-select','select-box','annotation-image'].includes(el.dataset.action);if(disable)el.disabled=true;
  try {await handler(el);}catch(error){toast(error.message || 'Action impossible.',true);}finally{if(disable&&el.isConnected)el.disabled=false;}
});
document.addEventListener('submit',async e=>{
  if(!['class-form','dialog-class-form'].includes(e.target.id))return;e.preventDefault();const dialog=e.target.id==='dialog-class-form',input=$(dialog?'#dialog-class-name':'#class-name');
  const name=input.value;try{await addClass(name,dialog);}catch(error){toast(error.message,true);}
});
document.addEventListener('change',async e=>{
  try {
    const el=e.target;
    if(el.dataset.boxIndex!==undefined){const im=currentImage(),index=+el.dataset.boxIndex;remember(im);im.boxes[index].class_id=+el.value;changed(im);}
    if(el.id==='image-split')await assignSession(currentImage().group,el.value);
    if(el.id==='image-group'){scheduleGroupSave(el);await flushSaves();refreshAnnotationAside();}
    if(el.dataset.sessionSplit!==undefined)await assignSession(el.dataset.sessionSplit,el.value);
    if(el.id==='train-epochs')trainingConfig.epochs=+el.value;
    if(el.id==='train-model')trainingConfig.model=el.value;
    if(el.id==='train-imgsz')trainingConfig.imgsz=+el.value;
    if(el.id==='train-batch')trainingConfig.batch=+el.value;
    if(el.id==='train-device')trainingConfig.device=el.value;
    if(el.id==='test-dataset-image'&&el.value){const im=state.images.find(i=>i.id===el.value);testImage={id:im.id,name:im.name,url:im.url,conf:.35};testResult=null;render();}
  }catch(error){toast(error.message,true);}
});
document.addEventListener('input',e=>{if(e.target.id==='image-group')scheduleGroupSave(e.target);if(e.target.id==='predict-confidence'){const conf=+e.target.value;$('#confidence-value').textContent=Math.round(conf*100)+'%';if(testImage)testImage.conf=conf;}});
$('#file-input').addEventListener('change',async e=>{const files=[...e.target.files];e.target.value='';try{await importFiles(files);}catch(error){toast(error.message,true);}});
$('#test-file-input').addEventListener('change',async e=>{const file=e.target.files[0];e.target.value='';if(!file)return;try{if(file.size>15*1024*1024)throw new Error('Cette image dépasse 15 Mo.');testImage={name:file.name,data_url:await readDataURL(file),conf:.35};testResult=null;render();}catch(error){toast(error.message,true);}});
$('#restore-input').addEventListener('change',async e=>{const file=e.target.files[0];e.target.value='';try{await restoreBackup(file);}catch(error){toast(error.message,true);}});
$('#project-button').addEventListener('click',()=>projectDialog());$('#pi-button').addEventListener('click',piDialog);$('#help-button').addEventListener('click',guideDialog);
document.addEventListener('keydown',e=>{
  if(e.target.closest('#theme-toggle'))return;
  if(e.target.matches('input,textarea,select,[contenteditable]')||$('#dialog').open)return;
  if(e.key==='Enter'&&e.target.matches('[role="button"][data-action]')){e.target.click();return;}
  if(route!=='annotate'||!state.images.length)return;
  const key=e.key.toLowerCase();
  if(key===' '){e.preventDefault();editor.space=true;}
  if((e.metaKey||e.ctrlKey)&&key==='z'){e.preventDefault();undo(e.shiftKey);}
  else if(key==='b')actions['tool-draw']();else if(key==='v')actions['tool-select']();
  else if(/^[1-9]$/.test(key)){const c=state.project.classes[+key-1];if(c){activeClassId=c.id;refreshAnnotationAside();}}
  else if(key==='arrowright'){e.preventDefault();nextImage();}else if(key==='arrowleft'){e.preventDefault();nextImage(-1);}
  else if(key==='enter'){e.preventDefault();verifyImage().catch(error=>toast(error.message,true));}
  else if((key==='delete'||key==='backspace')&&editor.selected>=0){e.preventDefault();actions['delete-box']({dataset:{index:editor.selected}});}
  else if(key==='escape'){editor.drag=null;editor.selected=-1;drawEditor();refreshAnnotationAside();}
});
document.addEventListener('keyup',e=>{if(e.key===' ')editor.space=false;});
window.addEventListener('resize',()=>{if(route==='annotate')drawEditor();});
window.addEventListener('beforeunload',e=>{if(saveCount||saveFailures.size||pendingGroups.size||importBusy){e.preventDefault();e.returnValue='';}});
let polling=false;
setInterval(async()=>{
  if(polling||engineError||importBusy||saveCount||saveFailures.size||$('#dialog').open)return;
  if(!state.jobs.some(jobActive))return;
  polling=true;
  try{const previous=state.jobs.filter(jobActive).map(j=>j.id);const next=await api('/api/state');state.jobs=next.jobs;state.exports=next.exports;state.model=next.model;state.capabilities=next.capabilities;updateChrome();for(const id of previous){const j=state.jobs.find(j=>j.id===id);if(j&&!jobActive(j)){toast(j.status==='done'?(j.type==='train'?'Entraînement terminé. Le modèle peut être testé.':'Export terminé. Le fichier est prêt.'):(j.error||'Expérience arrêtée.'),j.status==='failed');}}if(['train','test'].includes(route)&&!$('#main').contains(document.activeElement))render();else if(route==='train'&&document.activeElement===document.body)render();}
  catch(error){toast('Le serveur local ne répond plus.',true);engineError=true;}finally{polling=false;}
},2000);
async function boot() {
  hydrateIcons();$('#main').innerHTML='<div class="loading"><span class="spinner"></span><p style="margin-top:12px">Ouverture de votre atelier…</p></div>';
  try {await refresh(false);route=['overview','images','annotate','train','test'].includes(location.hash.slice(1))?location.hash.slice(1):'overview';updateChrome();render();}
  catch(error){engineError=true;$('#main').innerHTML=`<div class="card fatal"><h2>L’atelier n’a pas pu s’ouvrir.</h2><p>Lancez <strong>Start.command</strong> dans le dossier de l’application, puis ouvrez l’adresse locale qu’il affiche.</p><div class="note red">${E(error.message)}</div>${button('Réessayer','retry','primary gap-top','arrow')}</div>`;}
}
boot();
