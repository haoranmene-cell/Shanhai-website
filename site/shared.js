import {t, lang, languages, ui, trips, portfolio, guide} from './copy.js';

export const $ = (q, root=document) => root.querySelector(q);
export const $$ = (q, root=document) => [...root.querySelectorAll(q)];
export const pad = n => String(n).padStart(2,'0');
export const mode = location.pathname.split('/')[1];
export const reduce = matchMedia('(prefers-reduced-motion: reduce)');
export const arrow = (way='right') => `<svg class="arrow ${way}" viewBox="0 0 32 16" aria-hidden="true"><path d="M1 8H30M23 1l7 7-7 7"/></svg>`;
const symbols = {
  menu:'M1 8h22M1 16h17', close:'M3 3l18 18M21 3L3 21',
  date:'M3 5h18v16H3ZM3 10h18M8 2v6M16 2v6', people:'M8 11a4 4 0 1 0 0-8 4 4 0 1 0 0 8Zm-7 10a7 7 0 0 1 14 0M16 4a4 4 0 0 1 0 7M17 14q6 1 6 7',
  chevron:'M5 9l7 7 7-7', plus:'M4 12h16M12 4v16', play:'M6 3v18l15-9Z', pause:'M8 4v16M16 4v16',
  expand:'M3 9V3h6M15 3h6v6M21 15v6h-6M9 21H3v-6',
  compass:'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18ZM12 0v5M12 19v5M0 12h5M19 12h5M15.5 8.5l-2 5-5 2 2-5Z',
  chat:'M3 4h18v13H9l-5 4v-4H3Z M7 10h10M7 13h7',
  phone:'M5 3h4l2 5-3 2a12 12 0 0 0 6 6l2-3 5 2v4c-6 5-19-8-16-16Z',
  camera:'M3 6h18v14H3Z M8 6l2-3h4l2 3M15 13a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
  globe:'M12 2a10 10 0 1 0 0 20 10 10 0 0 0 0-20ZM2 12h20M12 2a16 16 0 0 0 0 20 16 16 0 0 0 0-20Z'
};
export const icon = key => `<svg class="icon ${key}" viewBox="0 0 24 24" aria-hidden="true"><path d="${symbols[key]}"/></svg>`;
export const mark = `<a href="/?lang=${lang}" class="mark" aria-label="山海之极 SHANHAI"><img src="/media/optimized/logo.webp" alt="山海之极 SHANHAI"></a>`;
export const langPicker = `<label class="language"><span>${languages[lang]}</span>${icon('chevron')}<select aria-label="${ui.lang}">${Object.entries(languages).map(([code])=>`<option ${code===lang?'selected':''} value="${code}">${{zh:'中文',en:'English',ru:'Русский'}[code]}</option>`).join('')}</select></label>`;
export const menu = `<button class="menu-btn" data-menu aria-label="${ui.menu}">${icon('menu')}<span>${ui.menu}</span></button>`;
export const local = (path, options={}) => {
  const query = new URLSearchParams(lang==='zh'?{}:{lang});
  for(const [name,value] of Object.entries(options)) if(value)query.set(name,value);
  return path+(query.size?'?'+query.toString():'');
};
export const bookButton = (label=ui.book,id='',cls='cta')=> `<a class="${cls}" href="${local('/book',{trip:id})}">${label}${arrow('ne')}</a>`;
export const switcher = (key='switch') => `<div class="switcher"><button data-${key}="-1" aria-label="${ui.prev}">${arrow('left')}</button><button data-${key}="1" aria-label="${ui.next}">${arrow()}</button></div>`;
export function photo(key,alt='',cls='',fast=false) {
  const optimized=['free','arc','sun','wave','shoal','between','breathe','lagoon','longtail','resort','course','landforest','yacht','bay','real-hero','railay','shore','solitary','palm'].includes(key);
  const src=optimized?`/media/optimized/${key}-840.webp`:`/media/${key}.jpg`;
  const fullWidth=key==='real-hero'?'(max-width: 760px) 1100px, 100vw':'100vw';
  const responsive=optimized?`srcset="/media/optimized/${key}-480.webp 480w, ${src} 840w, /media/optimized/${key}-1440.webp 1440w" sizes="${cls==='full-bleed'?fullWidth:cls==='small-art'?'(max-width:750px) 31vw, 19vw':'(max-width:750px) 94vw, 58vw'}"`:'';
  return `<img ${responsive} src="${src}" class="${cls}" alt="${alt}" ${fast?'fetchpriority="high"':'loading="lazy"'} decoding="async" draggable="false">`;
}
export function swipe(node,fn) {
  let origin;
  node.addEventListener('touchstart',e=>{origin=e.touches.length===1?e.touches[0]:null},{passive:true});
  node.addEventListener('touchend',e=>{
    if(!origin)return;
    const end=e.changedTouches[0],x=end.clientX-origin.clientX,y=end.clientY-origin.clientY;
    if(Math.abs(x)>45 && Math.abs(x)>Math.abs(y)*1.35)fn(x<0?1:-1);
    origin=null;
  },{passive:true});
}
export const footer = ()=>`
<section class="guide wrap" id="guide" data-in>
  <div><p class="label">BEFORE YOU GO</p><h2>${ui.guide}</h2></div>
  <div>${guide.map(([q,a])=>`<details><summary>${q}${icon('plus')}</summary><p>${a}</p></details>`).join('')}</div>
</section>
<section class="wrap published" hidden></section>
<section class="invitation" data-in><p class="label">PHUKET &nbsp; · &nbsp; THAILAND</p>
  <h2>${ui.inq}</h2>${bookButton(ui.check)}<button class="text-link qr" data-wx hidden>${ui.wechat}${arrow('ne')}</button>
</section>
<footer class="foot wrap">${mark}<span>© SHANHAI DIVE</span><button data-info>${ui.privacy}</button>
<a href="${local('/trips')}">${ui.trips}</a><a href="#top" aria-label="${ui.home}">${arrow('up')}</a></footer>`;

const contactTitle=t('联系山海','Contact us','Связаться');
const social = {
  phone:[t('电话咨询','Call us','Позвонить'),'phone'],
  whatsapp:['WhatsApp','chat'],
  xiaohongshu:[t('小红书','REDnote','REDnote'),'camera'],
  douyin:[t('抖音','Douyin','Douyin'),'play'],
  instagram:['Instagram','camera'],
  tiktok:['TikTok','play'],
  other_url:['','globe'],
  xiaohongshu_post:[t('小红书精选','REDnote feature','Подборка REDnote'),'camera'],
  douyin_post:[t('抖音精选','Douyin feature','Ролик Douyin'),'play']
};
let contacts={};
export const contactButton=(product="")=>`<button class="nav-book contact-open" data-contact="${product}" type="button">${icon('chat')}${contactTitle}</button>`;
export function contactLinks(includePosts=false){
  return `<div class="contact-list" aria-label="${contactTitle}">
    <button data-wx hidden type="button">${icon('chat')}${ui.wechat}</button>
    ${Object.entries(social).map(([key,[label,symbol]])=>
      !includePosts && key.endsWith('_post')?'':`<a data-contact-link="${key}" ${key==='whatsapp'?'data-wa':''} hidden target="_blank" rel="noopener noreferrer">${icon(symbol)}<span>${label}</span></a>`
    ).join('')}</div>`;
}
function renderContacts(){
  $$('[data-wx]').forEach(btn=>btn.hidden=!(contacts.wechat||bounds?.wechat));
  $$('[data-contact-link]').forEach(a=>{
    const key=a.dataset.contactLink, value=contacts[key];
    a.hidden=!value;
    if(value){
      a.href=key==='phone'?'tel:'+value:value;
      if(key==='phone')a.removeAttribute('target');
      if(key==='other_url')$('span',a).textContent=contacts.other_name;
    }else a.removeAttribute('href');
  });
}
async function loadContacts(){
  try{
    const response=await fetch('/api/contact-options',{cache:'no-store'});
    if(response.ok){
      contacts=await response.json();
      renderContacts();
    }
  }catch{}
}
function contactDialog(product){
  show(contactTitle,`<h2>${contactTitle}</h2>${contactLinks(true)}${bookButton(ui.book,product)}`,'contact-panel');
  renderContacts();
}

const panel=$('#panel'), viewer=$('#lightbox');
let bounds=null, attempt=null, sending=false, qrURL='', qrRequest, activeTimer;
const config=async()=>{
  try {
    const r=await fetch('/api/inquiry-settings',{cache:'no-store'});
    if(!r.ok)throw Error();
    bounds=await r.json();
    $$('[name=date]').forEach(field=>{field.min=bounds.min;field.max=bounds.max});
    $$('[data-preview]').forEach(note=>note.hidden=!bounds.preview);
    renderContacts();
  } catch { return false }
  return true;
};
async function published(){
  const area=$('.published');
  if (!area) return;

  try {
    const response=await fetch('/api/published?lang='+lang,{cache:'no-store'});
    if(!response.ok)return;
    const {items}=await response.json();
    const frag=document.createDocumentFragment();
    for(const [type,label] of [['team',ui.team],['review',ui.guests]]){
      const rows=items.filter(r=>type==='team'?['provider','coach'].includes(r.kind):r.kind==='review');
      if(!rows.length)continue;
      const section=document.createElement('div'), heading=document.createElement('h2');
      heading.textContent=label;
      if(type!=="team" || !area.hasAttribute("data-team"))section.append(heading);
      for(const row of rows){
        const title=document.createElement('h3'), text=document.createElement('p');
        title.textContent=row.title;text.textContent=row.content;
        const card=document.createElement('article');
        card.className='profile-card';card.append(title,text);section.append(card);
      }
      frag.append(section);
    }
    area.replaceChildren(frag);area.hidden=!area.childElementCount;
  } catch {}
}
function show(title,contents,kind=''){
  if(sending)return;
  panel.className=kind; panel.setAttribute('aria-label',title);
  panel.innerHTML=`<button class="close" data-close aria-label="${ui.close}">${icon('close')}</button>${contents}`;
  if(!panel.open)panel.showModal();panel.scrollTop=0;
}
function navigation(){
  const links=[['/trips',ui.trips],['/gallery',ui.works],['/about',ui.brand],['/book',ui.book]];
  show(ui.menu,`${mark}<nav>${links.map(([k,v])=>`<a href="${local(k)}"><span></span>${v}${arrow()}</a>`).join('')}</nav>
    <div class="actions">${langPicker}</div>${contactLinks()}`,'nav-panel');
  renderContacts();
}
export function options(id='intro',short=false){
  return trips.map(tr=>`<option value="${tr.id}" ${id===tr.id?'selected':''}>${short?tr.short:tr.name}</option>`).join('');
}
export const guests = (size=2) => Array.from({length:30},(_,i)=>`<option value="${i+1}" ${size===i+1?'selected':''}>${i+1}${t(' 人','','')}</option>`).join('');
export function inquiryForm(product,people){
  return `<form id="inquiry"><label>${ui.trip}<select name="product">${options(product)}</select></label>
    <div class="pair"><label>${ui.date}<input type="date" name="date" required></label>
    <label>${ui.people}<select name="people">${guests(people)}</select></label></div>
    <label>${ui.contact}<input name="contact" type="text" minlength="6" maxlength="120" autocapitalize="none" spellcheck="false" aria-describedby="booking-terms" required></label>
    <small id="booking-terms">${ui.dataUse} ${ui.bookingTerms}</small><small class="preview-note" data-preview hidden>${ui.preview}</small>
    <p role="status" aria-live="polite" class="status"></p>
    <button class="cta" type="submit"><span>${ui.send}</span>${arrow()}</button></form>`;
}
export function attachInquiry(date){
  const form=$('#inquiry');
  if(/^\d{4}-\d{2}-\d{2}$/.test(date||''))form.elements.date.value=date;
  form.onsubmit=send;
}
async function api(url,opts={}){
  const controller=new AbortController();
  const stop=setTimeout(()=>controller.abort(),15000);
  try {
    const response=await fetch('/api/'+url,{credentials:'same-origin',cache:'no-store',...opts,signal:controller.signal});
    return [response.status,await response.json()];
  }finally{clearTimeout(stop)}
}
async function send(e){
  e.preventDefault();if(sending)return;
  const form=e.currentTarget,out=$('.status',form),submit=$('button[type=submit]',form);
  const body=Object.fromEntries(new FormData(form));
  body.people=Number(body.people);body.contact=body.contact.trim();
  const key=JSON.stringify(body);
  function lock(state){
    sending=state;$$('button,input,select',form).forEach(el=>el.disabled=state);
    form.setAttribute("aria-busy",state);
    $('span',submit).textContent=state?ui.wait:ui.send;
  }
  lock(true); out.textContent='';
  try {
    if(!bounds && !await config()){out.textContent=ui.offline;return}
    if(attempt?.key!==key){
      const [status,data]=await api('booking-token');
      if(status===429){out.textContent=ui.slow;return}
      if(status!==200||!data.csrf)throw Error();
      attempt={key,csrf:data.csrf};
    }
    const [status,data]=await api('booking',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':attempt.csrf},body:key});
    if([200,201].includes(status)&&data.status==='received'&&/^SH-[0-9A-F]{10}$/.test(data.id)){
      attempt=null;lock(false);
      const box=document.createElement('section');
      box.className='receipt';box.tabIndex=-1;
      box.innerHTML=`<p class="label">SHANHAI &nbsp; / &nbsp; PHUKET</p><h2>${ui.collected}</h2>
        <strong id="receipt">${data.id}</strong><p>${ui.receipt}</p><a class="text-link" href="${local('/trips')}">${ui.trips}${arrow()}</a>`;
      form.replaceWith(box);box.focus();
      return;
    }
    if([400,403,422].includes(status))attempt=null;
    out.textContent=[400,422].includes(status)?ui.invalid:status===429?ui.slow:ui.fail;
  } catch {out.textContent=ui.fail}
  finally{if(sending)lock(false)}
}

async function wechat(){
  if(!(contacts.wechat||bounds?.wechat)||viewer.open)return;
  viewer.className='wechat';viewer.setAttribute('aria-label',ui.wechat);
  viewer.innerHTML=`<button class="close" data-close aria-label="${ui.close}">${icon('close')}</button><h2>${ui.wechat}</h2><p role="status">…</p>`;
  viewer.showModal();
  qrRequest=new AbortController();
  const {signal}=qrRequest;
  try{
    const r=contacts.wechat
      ? await fetch('/api/contact-options/wechat',{signal,cache:'no-store'})
      : await fetch('/api/private/wechat',{signal,method:'POST',cache:'no-store',headers:{'X-Preview-Dialog':'wechat'}});
    if(!r.ok || r.headers.get('Content-Type')!=='image/png')throw Error();
    const data=await r.blob();if(signal.aborted)return;
    qrURL=URL.createObjectURL(data);const img=new Image();img.alt=ui.wechat;img.src=qrURL;
    $('p',viewer).replaceChildren(img);
    const save=document.createElement('a');
    save.className='text-link';save.href=qrURL;save.download='shanhai-wechat.png';
    save.textContent=t('保存二维码','Save QR code','Сохранить QR-код');
    const note=document.createElement('p');
    note.textContent=t('手机可保存图片，在微信扫一扫中从相册识别。','Save the image and open it from your photo library in WeChat’s scanner.','Сохраните изображение и откройте его из галереи в сканере WeChat.');
    viewer.append(save,note);
  }catch{if(!signal.aborted)$('p',viewer).textContent=t('暂时无法加载，请关闭后重试。','Close and retry.','Закройте и повторите.')}
}
function gallery(index,autoplay){
  viewer.className='gallery';viewer.setAttribute('aria-label',ui.works);
  viewer.innerHTML=`<button class="close" data-close aria-label="${ui.close}">${icon('close')}</button>
    <div class="frame"></div><div class="light-controls"><button data-play></button><span aria-live="polite"></span>${switcher('move')}</div>`;
  viewer.showModal();
  const frame=$('.frame',viewer),play=$('[data-play]',viewer);
  function go(offset){
    index=(index+offset+portfolio.length)%portfolio.length;
    const [name,caption]=portfolio[index];
    frame.innerHTML=photo(name,caption,'full-bleed',true);
    $('.light-controls span',viewer).textContent=`${pad(index+1)} / ${pad(portfolio.length)}　${caption}`;
  }
  function toggle(on){
    clearInterval(activeTimer);activeTimer=on?setInterval(()=>go(1),4800):null;
    frame.classList.toggle('playing',on);
    play.innerHTML=icon(on?'pause':'play');play.setAttribute('aria-label',on?t('暂停','Pause','Пауза'):ui.gallery);
  }
  function manual(offset){toggle(false);go(offset)}
  play.onclick=()=>toggle(!activeTimer);
  $$('[data-move]',viewer).forEach(b=>b.onclick=()=>manual(+b.dataset.move));
  swipe(frame,manual);
  viewer.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key))manual(e.key==='ArrowLeft'?-1:1)};
  go(0);toggle(autoplay&&!reduce.matches);
}
function credits(){
  show(ui.privacy,`<h2>${ui.privacy}</h2><p>${ui.dataUse}</p><p>${ui.bookingTerms}</p><h3>${ui.original}</h3>
  <p>${t('水下人像和鱼群照片使用品牌授权作品。海况与鱼群随季节变化。','Underwater portraits and shoals are from the authorised collection. Conditions and wildlife vary.','Портреты под водой и косяки рыб сняты для бренда. Условия и встречи с рыбами могут меняться.')}</p>
  <h3>${ui.stock} · Pexels</h3>
  <p>${t('海岛、船只、酒店、雨林与课程配图仅供参考，具体行程与服务方另行确认。','Island, boat, resort, forest and course photos are illustrative. Confirm the itinerary and operator separately.','Фото островов, лодок, отелей, леса и обучения даны для примера. Уточните программу и организатора.')}</p>
  <p>Aditya Addanki · Ethan Brooke · Mihai Vlasceanu · Ali Kazal · Mo Tawil · Optical Chemist · Siarhei Nester · Margo Evardson</p>`);
}
export function connect(){
  config();published();loadContacts();
  document.addEventListener('visibilitychange',()=>{if(!document.hidden){config();published();loadContacts()}});
  window.addEventListener('pageshow',e=>{if(e.persisted){config();published();loadContacts()}});
  document.addEventListener('change',e=>{
    if(!e.target.matches('.language select'))return;
    const url=new URL(location.href);url.searchParams.set('lang',e.target.value);
    location.assign(url);
  });
  document.addEventListener('click',e=>{
    const b=e.target.closest('button,a');if(!b||b.disabled)return;
    const d=b.dataset;
    if('close' in d)b.closest('dialog').close();
    else if('menu' in d)navigation();
    else if('photo' in d)gallery(+d.photo,'auto' in d);
    else if('contact' in d)contactDialog(d.contact);
    else if('wx' in d)wechat();
    else if('info' in d)credits();
    else if(b.hash && panel.open)panel.close();
  });
  for(const dlg of [panel,viewer]){
    dlg.addEventListener('click',e=>{
      const box=dlg.getBoundingClientRect();
      if(e.target===dlg&&!sending&&(e.clientX<box.left||e.clientX>box.right||e.clientY<box.top||e.clientY>box.bottom))dlg.close();
    });
  }
  panel.addEventListener('cancel',e=>{if(sending)e.preventDefault()});
  viewer.addEventListener('close',()=>{
    clearInterval(activeTimer);qrRequest?.abort();viewer.onkeydown=null;
    viewer.replaceChildren();if(qrURL)URL.revokeObjectURL(qrURL);qrURL='';
  });
  panel.addEventListener('close',()=>{if(!panel.open)panel.replaceChildren()});
  const watch=new IntersectionObserver(entries=>{
    for(const e of entries)if(e.isIntersecting){e.target.classList.add('seen');watch.unobserve(e.target)}
  },{rootMargin:'0px 0px -4%'});
  $$('[data-in]').forEach(n=>watch.observe(n));
  if(location.hash)document.getElementById(location.hash.slice(1))?.scrollIntoView({behavior:'instant'});
}

