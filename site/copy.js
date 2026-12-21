// One canonical set of IDs, matching app/server.py. All three designs share it.
export const languages = {zh:'中文', en:'EN', ru:'РУ'};
export const lang = Object.keys(languages).includes(new URLSearchParams(location.search).get('lang'))
  ? new URLSearchParams(location.search).get('lang') : 'zh';
export const t = (zh, en, ru) => ({zh,en,ru})[lang];

export const ui = {
  menu:t('菜单','Menu','Меню'), close:t('关闭','Close','Закрыть'),
  prev:t('上一张','Previous','Назад'), next:t('下一张','Next','Далее'),
  trips:t('探索行程','Experiences','Программы'), works:t('水下影像','Photography','Под водой'),
  brand:t('关于山海','Our story','О нас'), guide:t('行前指南','Trip guide','Перед поездкой'),
  book:t('预约咨询','Enquire','Запрос'), check:t('查询档期','Check dates','Уточнить даты'),
  custom:t('定制旅程','Plan a trip','План поездки'), send:t('提交询单','Send enquiry','Отправить запрос'),
  more:t('查看行程','View trip','Подробнее'), enlarge:t('放大照片','View photo','Увеличить'),
  details:t('行前确认','Before you go','Уточните заранее'),
  gallery:t('观看影集','Play photo story','Смотреть серию'),
  original:t('山海之极实拍','Photographed by Shanhai','Снято командой Shanhai'),
  stock:t('目的地示意','Illustrative image','Иллюстрация'),
  previous:t('返回','Back','Назад'), all:t('全部行程','All journeys','Все программы'),
  city:t('泰国普吉岛','Phuket, Thailand','Пхукет, Таиланд'),
  wechat:t('微信咨询','WeChat','WeChat'), date:t('出行日期','Travel date','Дата поездки'),
  people:t('出行人数','Guests','Участники'), trip:t('意向行程','Experience','Программа'),
  contact:t('邮箱、微信号或电话','Email, WeChat ID or phone','Email, WeChat ID или телефон'),
  choose:t('选择日期','Select date','Выбрать дату'),
  intro:t('从普吉岛出发','From Phuket','Из Пхукета'),
  home:t('回到首页','Home','В начало'), lang:t('语言','Language','Язык'),
  info:t('先核对船期、同行人数和费用，再决定是否预订。','Check dates, group size and costs before you commit.','Сначала уточните даты, состав группы и стоимость.'),
  inq:t('告诉我们你想哪一天出发。','When would you like to go?','Когда вы хотите отправиться?'),
  preview:t('私有验收。请使用虚构联系方式。','Private preview. Use fictional contact details.','Закрытый просмотр. Укажите вымышленные контакты.'),
  privacy:t('隐私与影像版权','Privacy & image credits','Конфиденциальность и фото'),
  dataUse:t('联系方式仅用于跟进本次申请。请勿填写证件、健康或付款资料。','We use your contact details to follow up on this enquiry. Omit ID, medical and payment details.','Мы используем контакты для ответа на этот запрос. Не указывайте паспортные, медицинские или платёжные данные.'),
  bookingTerms:t('提交后由团队确认档期和费用。网站不收款。','Our team confirms availability and pricing after you submit. No payment is taken online.','После отправки команда уточнит даты и стоимость. Оплаты на сайте нет.'),
  compare:t('返回三案对比','Compare designs','Сравнить варианты'),
  collected:t('我们收到了你的询单','Enquiry received','Запрос получен'),
  receipt:t('请保存编号。档期和费用仍需人工确认。','Keep this reference. Dates and prices still need confirmation.','Сохраните номер. Даты и цену ещё предстоит подтвердить.'),
  wait:t('正在提交…','Sending…','Отправляем…'),
  fail:t('还没有收到回执。请先联系团队核对，再用原信息重试。','No receipt yet. Check with the team before retrying with the same details.','Ответ не получен. До повторной отправки тех же данных уточните статус у команды.'),
  invalid:t('请核对日期、人数和联系方式。国际号码请加 + 和国家区号。','Check your date, group size and contact details. For international numbers, include + and the country code.','Проверьте дату, число гостей и контакты. Для международного номера укажите + и код страны.'),
  slow:t('请求较多，请稍后再试。','Please wait a little and try again.','Повторите попытку чуть позже.'),
  offline:t('暂时无法读取档期范围，请稍后重试。','Dates unavailable. Please try again later.','Даты недоступны. Попробуйте позже.'),
  about:t('从高原，到深海','From the mountains to the sea','С гор к морю'),
  story:t('在拉萨生活八年后，陈其洋来到普吉岛，教潜水，也拍水下影像。山海之极的旅程从这里开始。','After eight years in Lhasa, Chen Qiyang moved to Phuket to teach diving and photograph life underwater. That is where Shanhai began.','После восьми лет в Лхасе Чэнь Циян переехал на Пхукет, где стал преподавать дайвинг и снимать под водой. Так началась история Shanhai.'),
  mission:t('第一次下水、陪家人出海，或用几天学一门新技能。出发前，我们会和你一项项核对教练、船班、接送和退改条件。','A first dive, a day afloat with family or a few days to learn. We go over the instructor, boat, transfers and cancellation terms with you before you book.','Первое погружение, день на воде с семьёй или несколько дней учёбы. До бронирования обсудим инструктора, судно, трансфер и условия отмены.'),
  portfolio:t('海面的两边','On either side of the surface','По обе стороны воды'),
  team:t('教练与服务方','Instructors & operators','Инструкторы и организаторы'),
  guests:t('客人来信','Guest notes','Отзывы гостей')
};

export const trips = [
  {id:'intro', image:'arc', en:'Discover diving', name:t('体验深潜与水下摄影','First dive & photography','Первое погружение и съёмка'),
   short:t('体验深潜','First dive','Пробный дайв'),
   text:t('第一次戴上面镜，先习惯用嘴呼吸。等你的动作慢下来，镜头再靠近，拍下你和鱼群擦肩的瞬间。','Take a moment to get used to breathing through a regulator. Once you feel at ease, let the camera follow you through the blue.','Дайте себе время привыкнуть к дыханию через регулятор. Когда освоитесь, камера последует за вами в синеву.'),
   check:t('教练配比与装备 · 同行者船位 · 拍摄形式及交付','Instructor ratio and gear · Companion seats · Photo or video delivery','Инструктор и снаряжение · Места на судне · Формат съёмки')},
  {id:'ow-aow',image:'course',en:'Dive courses', name:t('OW / AOW 潜水课程','OW / AOW courses','Курсы OW / AOW'),
   short:t('潜水课程','Dive courses','Курсы'),
   text:t('留几天给大海。从第一次练习浮力，到学习在水下辨认方向，按你的经验、已有证书和假期长度选择课程。','Set aside a few days for buoyancy, navigation and time underwater. Choose a course to match your experience, qualifications and schedule.','Выделите несколько дней на плавучесть, навигацию и практику. Выберите курс по опыту, сертификату и свободным дням.'),
   check:t('先修要求 · 授课语言与课时 · 包含的费用','Prerequisites · Language and schedule · Inclusions','Требования · Язык и расписание · Что входит в цену')},
  {id:'ocean',image:'longtail',en:'Island passages', name:t('跳岛与帆船出海','Island hopping & sailing','Острова и паруса'),
   short:t('海岛巡游','Island hopping','По островам'),
   text:t('想在长尾船上看石灰岩海岸，还是在甲板上等日落？告诉我们谁想下水、谁更想留在船上，再一起挑船。','Limestone coves from a longtail, or sunset on deck? Tell us who wants time in the water and who would rather stay aboard.','Скалы с борта длиннохвостой лодки или закат под парусом? Расскажите, кто хочет плавать, а кто останется на палубе.'),
   check:t('船型与目的地 · 随行费与接送 · 天气变更方案','Vessel and route · Transfers and companion fees · Weather changes','Судно и маршрут · Трансфер и доплаты · Погода')},
  {id:'land',image:'landforest',en:'On land',name:t('雨林与陆地体验','Rainforest & land trips','Джунгли и прогулки'),
   short:t('雨林探索','Rainforest','Джунгли'),
   text:t('把两次出海之间的空档留给岛上的树荫。想走林间小径，或尝试丛林飞跃，先核实当天开放的场地。','Between boat days, find shade under the canopy. Ask which trails and zip lines are open for your dates.','Между выходами в море отдохните в тени леса. Уточним, какие тропы и зиплайны открыты в ваши даты.'),
   check:t('实际运营方 · 参与条件 · 交通与保险范围','Operator · Participation requirements · Transfers and cover','Организатор · Требования · Транспорт и страховка')},
  {id:'private',image:'yacht',en:'Private travel',name:t('私人定制旅程','Private journeys','Частные поездки'),
   short:t('私人定制','Private trip','Частный тур'),
   text:t('一家人的步调常常不同。把想去的地方、必须留白的下午和同行人数告诉我们，一起安排包船或陆路接送。','Different people, different rhythms. Tell us which islands are on your list and which afternoons you want to keep free.','У каждого свой ритм. Расскажите, какие острова хотите увидеть и какие дни оставить свободными.'),
   check:t('同行人数 · 船只与车辆 · 报价及退改','Group size · Boats and vehicles · Price and changes','Состав группы · Лодка и машина · Цена и отмена')},
  {id:'island-stay',image:'resort',en:'Island stays',name:t('海岛度假与接送','Island stays & transfers','Отдых и трансфер'),
   short:t('海岛度假','Island stays','Отдых у моря'),
   text:t('想住得离码头近一些，还是从清静的海湾醒来？结合落地时间、酒店区域和出海日程，核对住宿与接送。','Near the pier or tucked away on a quiet bay? Align your stay and transfers with flight times and days at sea.','Рядом с пирсом или у тихой бухты? Сверим время прилёта, район отеля и расписание выхода в море.'),
   check:t('酒店区域 · 可用房型与车辆 · 接送边界及费用','Location · Room and vehicle availability · Transfer limits','Район · Номера и транспорт · Условия трансфера')}
];


export const guide = [
  [t('第一次潜水，选体验还是课程？','A first dive or a course?','Пробный дайв или курс?'),
   t('想先感受水下呼吸，可以咨询体验深潜。想系统学习，请留出课程时间，先核对 OW 的要求。进阶 AOW 另需核对先修资质。','For a taste of breathing underwater, ask about a first dive. To learn systematically, check the OW schedule. AOW has additional prerequisites.','Для знакомства с подводным миром выберите пробный дайв. Для обучения уточните даты OW. У AOW есть дополнительные требования.')],
  [t('朋友不潜水，能一起出海吗？','Can a friend come without diving?','Можно ли поехать без погружения?'),
   t('有些船班设随行席位。请告诉我们总人数和下水人数，单独核对余位、随行费和接送安排。','Some boats take non-divers. Tell us the group size and the number diving, so we can check companion places, fees and transfers.','Некоторые суда берут сопровождающих. Уточним места, стоимость и трансфер по общему числу гостей и дайверов.')],
  [t('遇到风浪或需要改期怎么办？','What if the weather changes?','А если погода изменится?'),
   t('出海看当天船方和码头的安排。预订前请核对实际服务方的书面条款，包括取消时限、费用和天气备选方案。','Departures depend on the vessel and pier on the day. Ask for written cancellation deadlines, costs and weather alternatives before booking.','Выход зависит от решения капитана и порта. Запросите письменные условия отмены, стоимость и варианты на случай непогоды.')],
  [t('提交询单后，行程就确定了吗？','Is my enquiry a confirmed booking?','Запрос подтверждает бронь?'),
   t('收到编号后，请等待人工核对。我们会与你确认实际服务方、可用档期、费用和包含项目。网页不收款。','Keep your reference. The team still needs to confirm the operator, availability, price and inclusions. There is no online payment.','Сохраните номер. Мы должны подтвердить организатора, даты, цены и услуги. Сайт не принимает оплату.')]
];

export const portfolio = [
  ['arc',t('鱼群的弧线','A silver arc','Серебряная дуга')],
  ['breathe',t('蓝色呼吸','Blue breath','Синее дыхание')],
  ['free',t('向光而游','Towards the light','Навстречу свету')],
  ['sun',t('浮光之间','In the shallows','У поверхности')],
  ['wave',t('潮汐的方向','In the current','По течению')],
  ['shoal',t('一尾一世界','Eye to eye','Глаза в глаза')],
  ['between',t('穿过银幕','A silver passage','Между стаями')]
];
