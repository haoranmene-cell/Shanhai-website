import {t,lang,ui,trips,portfolio,guide} from './copy.js';
import {itinerary,productInfo,rachaDive,cnyPerPerson,certificationCourses} from './products.js';
import {$,$$,photo,menu,langPicker,bookButton,icon,arrow,connect,local,pad,swipe,reduce,inquiryForm,attachInquiry,contactButton,contactLinks} from './shared.js';

const root=$('#root');
const path=location.pathname;
const params=new URLSearchParams(location.search);
const current=trips.find(tr=>path==='/trips/'+tr.id);
const home=path==='/';
const originalMedia=root.hasAttribute('data-originals');
const caption=(text)=>`<p class="label">${text}</p>`;
const link=(url,text,cls='text-link')=>`<a class="${cls}" href="${local(url)}">${text}${arrow('ne')}</a>`;
const languageLabel=t('泰国普吉岛 · 安达曼海','PHUKET, THAILAND · ANDAMAN SEA','ПХУКЕТ, ТАИЛАНД · АНДАМАНСКОЕ МОРЕ');
const storyTitle=t('从高原到海底','From the highlands to the sea','С высокогорья к морю');
const galleryTitle=t('水下的另一种光','A different light','Другой свет');
const tripLabel=t('海岛与潜水行程','Island & dive journeys','Острова и дайвинг');
const navigation=[['/trips',tripLabel],['/gallery',ui.works],['/about',ui.brand]];
const header=`<header class="site-head" id="top"><div class="head-inner wrap">
  <a href="${local('/')}" class="identity" aria-label="山海之极 SHANHAI">
  <img src="/media/optimized/logo.webp" alt="" width="48" height="48"><span>SHANHAI<small>山海之极</small></span></a>
  <nav aria-label="${ui.menu}">${navigation.map(([route,name])=>`<a href="${local(route)}" ${path.startsWith(route)?'aria-current="page"':''}>${name}</a>`).join('')}</nav>
  <div class="head-end">${langPicker}${contactButton()}${bookButton(ui.book,'','nav-book')}${menu}</div>
</div></header>`;
const footer=`<footer class="site-foot">
 <section class="wrap invitation" data-in><div>${caption(languageLabel)}<h2>${t('下一程，你想去哪片海？','Where will the sea take you?','Куда вас приведёт море?')}</h2></div>
 <div class="actions">${bookButton(ui.book)}${contactLinks(true)}</div></section>
 <div class="wrap footer-bar"><a class="foot-brand" href="${local('/')}">SHANHAI</a><a href="${local('/about')}#guide">${ui.guide}</a><button data-info>${ui.privacy}</button><a href="#top">${ui.home}${arrow('up')}</a></div>
</footer>`;

const homeScenes=originalMedia?[
 ['real-hero',t('银色鱼群','Silver shoal','Серебряная стая'),ui.original],
 ['solitary',t('一艘长尾船','A lone longtail boat','Одинокая лодка'),ui.stock],
 ['free',t('鱼群之上','Above the shoal','Над стаей'),ui.original]
]:[
 ['shore',ui.city,ui.stock],
 ['solitary',t('一艘长尾船','A lone longtail boat','Одинокая лодка'),ui.stock],
 ['railay',t('莱利海岸','Railay coast','Берег Рейли'),ui.stock]
];
const names={
  intro:t('体验深潜','First dive','Первый дайв'),
  'ow-aow':t('潜水考证','Certification','Сертификация'),
  ocean:t('跳岛出海','At sea','По островам'),
  private:t('私人定制','Tailor-made','Частные поездки')
};
const tripsArt={ocean:'railay',private:'solitary','island-stay':'palm'};
const travelHeading=t('找到你的行程','Find your journey','Найдите свою поездку');
function homePage(){
  return `<section class="masthead">
   <figure class="mast-main" id="scene-pictures">${photo(homeScenes[0][0],homeScenes[0][1],'full-bleed',true)}</figure>
   <div class="wrap mast-layout">
    <div class="mast-text">${caption(languageLabel)}
      <h1>${t('向海而行','Closer to the sea','Ближе к морю')}</h1>
      <p class="portrait-line">${t('在普吉岛，第一次潜入安达曼海。从水下摄影到海岛私旅，找到自己的节奏。','Dive into the Andaman. Find your own rhythm in Phuket, from a first underwater portrait to a private island journey.','Откройте Андаманское море на Пхукете. От первого подводного портрета до частной поездки по островам.')}</p>
      <div class="actions">${link('/trips/intro',t('探索体验深潜','Explore your first dive','Первое погружение'),'cta')}${link('/gallery',ui.works)}</div>
    </div>
    <div class="mast-caption"><span id="scene-credit">${homeScenes[0][1]} · ${homeScenes[0][2]}</span>
     <div aria-label="${ui.works}" class="scene-tabs">${homeScenes.map(([,title],i)=>`<button data-scene="${i}" aria-label="${title}" aria-pressed="${i===0}"><span>${pad(i+1)}</span></button>`).join('')}</div>
    </div>
   </div>
  </section>
  <section class="wrap featured" data-in><div class="feature-heading">
   <div>${caption(t('安达曼海 · 精选体验','ANDAMAN EXPERIENCES','АНДАМАНСКИЕ МАРШРУТЫ'))}<h2>${travelHeading}</h2></div>${link('/trips',ui.all)}</div>
   <div class="feature-grid" id="featured"></div>
  </section>
  ${originalMedia?`<section class="photo-editorial" data-in><div class="wrap">
   <div class="gallery-heading"><div>${caption(ui.original)}<h2>${galleryTitle}</h2></div><p>${t('鱼群、波光和水下的人。由山海之极拍摄。','Shoals, light and people underwater. Photographed by Shanhai.','Стаи рыб, свет и люди под водой. Снято командой Shanhai.')}</p></div>
   <div class="photo-duet">${plate(0)}${plate(1)}</div><div class="actions">${link('/gallery',ui.works)}<button class="text-link" data-photo="0" data-auto>${ui.gallery}${icon('play')}</button></div>
  </div></section>`:''}
  <section class="wrap field-note" data-in>
   <figure>${photo('palm',ui.stock)}<figcaption>${ui.city} · ${ui.stock}</figcaption></figure>
   <div>${caption('SHANHAI')}<h2>${storyTitle}</h2><p>${ui.story}</p>${link('/about',ui.brand)}</div>
  </section>
  ${trust()}`;
}
function trust(){
  return `<section class="wrap trust" data-in><h2>${t('服务与行前确认','Service & trip preparation','Сервис и подготовка')}</h2>
  <div><strong>${t('谁带你下水','Who’s guiding your dive','Кто ведёт погружение')}</strong><p>${t('确认教练、授课语言和参与条件。','Confirm the instructor, teaching language and prerequisites.','Уточните инструктора, язык и условия участия.')}</p></div>
  <div><strong>${t('这一天怎么安排','What the day includes','Что входит в программу')}</strong><p>${t('确认船、接送和同行者安排。','Confirm the boat, transfers and plans for companions.','Уточните судно, трансфер и места для сопровождающих.')}</p></div>
  <div><strong>${t('天气变化怎么办','What if plans change?','Что при смене погоды?')}</strong><p>${t('付款前核对费用和天气退改条件。','Review costs and weather-related changes before paying.','До оплаты уточните стоимость и условия при непогоде.')}</p></div></section>`;
}
function tripArt(tr){
 return tr.id==='intro'&&!originalMedia?'shore':tripsArt[tr.id]||tr.image;
}
function journey(tr,index){
 const art=tripArt(tr);
 return `<article class="journey">
    <a class="journey-img" href="${local('/trips/'+tr.id)}" aria-label="${tr.name}">${photo(art,'')}<span>${tr.id==='intro'&&originalMedia?ui.original:ui.stock}</span></a>
    <div class="journey-content">${caption(index===undefined?tr.short:names[tr.id]||tr.short)}<h3><a href="${local('/trips/'+tr.id)}">${tr.name}</a></h3>
      <p>${tr.text}</p><div class="journey-next">${leadPrices[tr.id]?`<strong>${fromPrice(leadPrices[tr.id])}</strong>`:''}${link('/trips/'+tr.id,ui.more)}</div></div>
 </article>`;
}
function tripList(){
 return `<section class="wrap page-top trip-list">${caption(languageLabel)}<h1>${tripLabel}</h1><p>${ui.mission}</p>
 <div class="trip-filters" id="filters" role="group" aria-label="${ui.trips}"></div><div id="journeys"></div></section>`;
}
const detailHeadlines=[
 t('适合谁','Who it’s for','Кому подойдёт'),
 t('行程安排','Itinerary','Программа'),
 t('包含项目','Inclusions','Что входит')
];
const quote=t('按日期及人数询价','Quote for your date and group','Цена по запросу на ваши даты и группу');
const price=t('价格','Price','Стоимость');
const fromPrice=amount=>t(
 `人民币 ${amount} 元 / 人起`,
 `From CNY ${amount} per person`,
 `От ${amount} CNY с человека`
);
const leadPrices={
 intro:Math.min(...rachaDive.packages.map(item=>item.price)),
 'ow-aow':Math.min(...certificationCourses.flatMap(course=>course.packages.map(item=>item.price)))
};
function divePackages(packages){
 return `<dl class="dive-rates" aria-label="${price}">
   ${packages.map(({price:amount,label})=>`<div><dt>${label}</dt><dd><strong>${amount}</strong> <span>${cnyPerPerson}</span></dd></div>`).join('')}
 </dl>`;
}
function diveDetails(){
 return `<section><h2>${detailHeadlines[0]}</h2><p>${productInfo.intro[0]}</p></section>
 <section><h2>${detailHeadlines[2]}</h2>
  <ul class="dive-inclusions">${rachaDive.inclusions.map(item=>`<li>${item}</li>`).join('')}</ul>
  <p class="dive-gift">${rachaDive.gift}</p>
 </section>
 <section><h2>${detailHeadlines[1]}</h2><p>${rachaDive.scheduleNote}</p>
  <ol class="dive-schedule">${rachaDive.schedule.map(([start,item])=>`<li><time datetime="${start}">${start}</time><span>${item}</span></li>`).join('')}</ol>
 </section>`;
}
function courseDetails(){
 return certificationCourses.map(course=>`<section class="certification-course">
  <h2>${course.name}</h2><p>${course.audience}</p>
  ${divePackages(course.packages)}
  <ul>${course.skills.map(skill=>`<li>${skill}</li>`).join('')}</ul>
 </section>`).join('');
}
function detail(tr){
 const racha=tr.id==='intro';
 const course=tr.id==='ow-aow';
 const sidebarTitle=racha?t('预约皇帝岛体验','Enquire about Racha Island','Запросить поездку на остров Рача')
  :course?t('咨询开课日期及费用明细','Ask about course dates and fee details','Уточнить даты курса и состав стоимости'):quote;
 return `<article class="wrap page-top detail-page">
  <a class="crumb" href="${local('/trips')}">${arrow('left')}${ui.all}</a>
  <div class="details-lead"><div>${caption(racha?rachaDive.location:tr.short)}<h1>${tr.name}</h1><p>${tr.text}</p>${racha?divePackages(rachaDive.packages):''}${bookButton(ui.check,tr.id)}</div>
  <figure>${photo(tripArt(tr),tr.name,'',true)}<figcaption>${racha&&originalMedia?ui.original:ui.stock+' · Pexels'}</figcaption></figure></div>
  <div class="details-body"><div>${racha?diveDetails():course?courseDetails():productInfo[tr.id].map((text,i)=>`<section><h2>${detailHeadlines[i]}</h2><p>${text}</p>${i===1?`<ol>${itinerary[tr.id].map(step=>`<li>${step}</li>`).join('')}</ol>`:''}</section>`).join('')}</div>
  <aside>${caption(racha?rachaDive.location:course?ui.book:price)}<h2>${sidebarTitle}</h2><p>${tr.check}</p>${bookButton(ui.book,tr.id)}<div class="actions">${contactLinks(true)}</div></aside></div></article>`;
}
function plate(i){
 const [key,title]=portfolio[i];
 return `<figure class="plate"><button class="still" data-photo="${i}" aria-label="${ui.enlarge} · ${title}">${photo(key,title)}<span>${icon('expand')}</span></button><figcaption>${title} <span>${ui.original}</span></figcaption></figure>`;
}
function gallery(){
 if(!originalMedia)return `<section class="wrap page-top gallery-page">
   <h1>${ui.works}</h1><p>${t('影集暂不可用。','The photography collection is currently unavailable.','Фотогалерея временно недоступна.')}</p>${link('/trips',ui.trips)}
 </section>`;
 return `<section class="wrap page-top gallery-page">${caption(ui.original)}<h1>${galleryTitle}</h1><button class="text-link" data-photo="0" data-auto>${ui.gallery}${icon('play')}</button>
  <div class="gallery-grid">${[2,1,0,4,3,6,5].map(plate).join('')}</div></section>`;
}
function about(){
 return `<section class="wrap page-top brand-page">${caption('SHANHAI · PHUKET')}<h1>${storyTitle}</h1>
 <div class="field-note"><figure>${photo(originalMedia?'real-hero':'shore',originalMedia?ui.original:ui.stock,'',true)}<figcaption>${originalMedia?ui.original:ui.stock}</figcaption></figure><div><p>${ui.story}</p><p>${ui.mission}</p><a class="text-link" href="#guide">${ui.guide}${arrow('down')}</a></div></div>
 </section>${trust()}
 <section class="wrap team-intro" id="team"><h2>${ui.team}</h2>
  <p>${t('陈其洋在普吉岛教授潜水、拍摄水下影像。预约体验或课程时，可咨询实际带队教练、授课语言和资质信息。','Chen Qiyang teaches diving and photographs life underwater in Phuket. When you enquire, ask who will guide or teach, in which language, and what qualifications apply.','Чэнь Циян преподаёт дайвинг и снимает под водой на Пхукете. При запросе уточните имя инструктора, язык и квалификацию.')}</p>
  <div class="published" data-team hidden></div>
  ${link('/book',ui.book)}</section>
 <section class="wrap faq" id="guide"><h2>${ui.guide}</h2><div>${guide.map(([q,a])=>`<details><summary>${q}${icon('plus')}</summary><p>${a}</p></details>`).join('')}</div></section>`;
}
function booking(){
 const tr=trips.find(item=>item.id===params.get('trip'))||trips[0];
 const people=Number(params.get('people'));
 return `<section class="wrap page-top book-page">
  <div class="book-intro">${caption(languageLabel)}<h1>${t('安排你的下一程','Plan your journey','Запланируйте поездку')}</h1>
  <p>${t('留下项目、日期和人数。我们会核对档期、费用与实际服务方，再与你确认。','Tell us the trip, date and group size. We’ll check availability, price and the operator with you.','Укажите маршрут, дату и число гостей. Мы уточним наличие мест, стоимость и организатора.')}</p><div class="actions">${contactLinks()}</div>
  <figure>${photo('solitary',ui.stock)}<figcaption>${ui.stock} · Pexels</figcaption></figure></div>
  <div class="booking-card"><h2>${ui.check}</h2>${inquiryForm(tr.id,Number.isInteger(people)&&people>=1&&people<=30?people:2)}</div>
 </section>`;
}

function notFound(){
 return `<section class="wrap page-top missing-page"><h1>${t('页面未找到','Page not found','Страница не найдена')}</h1>
 <p>${t('浏览全部体验，找到你的下一程。','Browse all experiences to find your next trip.','Посмотрите все программы и выберите следующую поездку.')}</p>
 ${link('/trips',ui.trips,'cta')}</section>`;
}
const pages={'/trips':tripList,'/gallery':gallery,'/about':about,'/book':booking};
const page=home?homePage():current?detail(current):(pages[path]||notFound)();
document.documentElement.lang=lang==='zh'?'zh-Hans':lang;
root.innerHTML=`<a href="#main" class="skip">${t('跳到正文','Skip to content','К содержанию')}</a>${header}<main id="main">
 ${page}
 ${path!=='/about'?'<section class="wrap published" hidden></section>':''}</main>${footer}
 ${path==='/book'?'':`<div class="mobile-book">${bookButton(ui.check,current?.id)}${contactButton(current?.id)}</div>`}`;
document.title=$('h1').textContent+' · SHANHAI';
$('meta[name=description]').content=current?.text||t(
 '山海之极 · 普吉岛体验深潜、水下摄影、潜水考证与海岛旅行。',
 'Shanhai · Introductory scuba diving, underwater photography, dive courses and island journeys in Phuket.',
 'Shanhai · Пробные погружения, подводная съёмка, курсы дайвинга и островные поездки на Пхукете.'
);
if(path==='/book')attachInquiry(params.get('date'));

if(home){
 $('#featured').innerHTML=[trips[0],trips[1],trips[2]].map(journey).join('');
 let selected=0,request=0;
 function scene(index){
   const next=(index+homeScenes.length)%homeScenes.length;
   const sequence=++request;
   const [key,title,credit]=homeScenes[next];
   const picture=document.createElement('div');
   picture.innerHTML=photo(key,title,'full-bleed',true);
   const img=picture.firstElementChild;
   img.decode().then(()=>{
     if(sequence!==request)return;
     selected=next;
     $('#scene-pictures').replaceChildren(img);
     $('#scene-credit').textContent=title+' · '+credit;
     $$('[data-scene]').forEach(b=>b.setAttribute('aria-pressed',Number(b.dataset.scene)===selected));
     if(!reduce.matches)img.animate([{opacity:.25},{opacity:1}],{duration:490});
   }).catch(()=>{});
 }
 $$('[data-scene]').forEach(b=>b.onclick=()=>scene(Number(b.dataset.scene)));
 swipe($('.masthead'),delta=>scene(selected+delta));
}
if($('#journeys')){
 const groups=[trips,[trips[0],trips[1]],[trips[2],trips[5]],[trips[3],trips[4]]];
 const cats=[ui.all,t('潜水','Diving','Дайвинг'),t('海岛','Islands','Острова'),t('陆地与定制','Land & private','Суша и частные туры')];
 $('#filters').innerHTML=cats.map((name,index)=>`<button data-filter="${index}">${name}</button>`).join('');
 function select(i){
   $('#journeys').innerHTML=groups[i].map(tr=>journey(tr)).join('');
   $$('[data-filter]').forEach(b=>b.setAttribute('aria-pressed',Number(b.dataset.filter)===i));
 }
 $$('[data-filter]').forEach(b=>b.onclick=()=>select(Number(b.dataset.filter)));
 select(0);
}
connect();

