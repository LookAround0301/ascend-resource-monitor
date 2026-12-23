"""Queue controls mounted in the Grafana homepage, inside an isolated shadow DOM."""
import json

QUEUE_UI_VERSION = 'a3-103-resources-20261223-v3'

HOME_FRAGMENT = '''<style>
:host{display:block;height:100%;overflow:auto;color:#d8d9da;font:14px system-ui,sans-serif}*{box-sizing:border-box}.row{display:flex;gap:10px;align-items:end;flex-wrap:wrap}section{padding:10px 4px;border-bottom:1px solid #34383f}h3{font-size:15px;margin:0 0 10px}label{display:grid;gap:5px}input,select{background:#111217;color:#eee;border:1px solid #555b66;border-radius:4px;padding:7px;font:inherit;min-width:110px}input[type=password]{max-width:200px}button{font:inherit;border:0;border-radius:4px;padding:8px 12px;background:#316bd6;color:#fff;cursor:pointer}.secondary{background:#343f51}button:disabled{opacity:.45;cursor:not-allowed}.hidden{display:none!important}p{margin:8px 0;line-height:1.5;color:#adb9cb}.good{color:#7ed9a9}.error{color:#ff7886}.warning{color:#ffb457}.scroll{overflow:auto}table{width:100%;border-collapse:collapse}th,td{text-align:left;border-bottom:1px solid #34383f;padding:9px 7px;vertical-align:top;white-space:nowrap}tr[data-job]>td{vertical-align:middle}th{color:#adb9cb;font-weight:500}small{color:#a4b1c4}.allowed-users{white-space:normal;max-width:320px;overflow-wrap:anywhere;line-height:1.5;margin:6px 0;color:#c6d2e0}td button{padding:6px 9px;margin:0 5px 4px 0}#message:empty{display:none}
.allowed-editor{white-space:normal;width:210px;margin:7px 0}.allowed-chips{display:flex;flex-wrap:wrap;gap:4px;margin-bottom:5px}.allowed-chips .allowed-chip{margin:0;padding:4px 7px;background:#343f51;font-size:12px}.allowed-input{width:100%;min-width:0;padding:6px}.allowed-results{display:grid;gap:3px;margin-top:4px}.allowed-results button{margin:0;text-align:left;background:#343f51;font-size:12px}.allowed-hint{display:block;margin-top:4px;white-space:normal;font-size:12px;color:#a4b1c4}
.booking-captcha{width:380px;max-width:calc(100vw - 32px);padding:20px;border:1px solid #526277;border-radius:8px;background:#202832;color:#d8d9da;margin:auto;box-shadow:0 12px 40px #0009}.booking-captcha:not([open]){display:none}.booking-captcha::backdrop{background:#0009}.booking-captcha[open]{display:grid;gap:12px}.booking-captcha h3{font-size:17px;margin:0}.booking-captcha label{gap:5px}.booking-captcha input{width:100%;min-width:0;letter-spacing:2px}.booking-captcha img{display:block;border-radius:4px;max-width:100%;height:auto}.captcha-picture,.captcha-actions{display:flex;gap:10px;flex-wrap:wrap;align-items:center}.captcha-actions{justify-content:flex-end}.booking-captcha small{min-height:19px;line-height:1.4}
.task-avoid{white-space:nowrap}
.standby-status{white-space:normal;min-width:200px;max-width:220px;line-height:1.45;overflow-wrap:anywhere}
.bottleneck{color:#f2d66d}
.urgent-badge{display:inline-block;padding:3px 8px;margin-right:6px;border-radius:5px;background:#a62b3d;color:#fff;font-size:12px;font-weight:700}.urgent-choice{display:flex;align-items:center;gap:6px;color:#ff9eab;font-weight:600;min-height:37px}.urgent-choice input{min-width:0;width:17px;height:17px;accent-color:#c33148}.backfill-choice{display:flex;align-items:center;gap:6px;min-height:37px;color:#d8e5f5}.backfill-choice input{min-width:0;width:17px;height:17px;accent-color:#316bd6}
.join-actions{display:flex;gap:10px;align-items:center}#avoid-toggle{background:#b9af6b;color:#24220f;border:1px solid #d1c78a;font-weight:600;padding:8px 12px}.avoid-toolbar{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:12px 0}.avoid-toolbar button{background:#b9af6b;color:#24220f;border:1px solid #d1c78a;font-weight:600}.avoid-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:8px;margin:10px 0}.avoid-grid button{padding:10px 8px;margin:0;background:#313b4a;font-size:14px;white-space:nowrap}.avoid-grid button.selected{background:#b9af6b;color:#24220f;font-weight:600;box-shadow:inset 0 0 0 1px #d1c78a}.avoid-panel{white-space:normal;width:100%;max-width:1100px}.avoid-row td{white-space:normal;background:#1b222c;padding:12px 14px}.avoid-panel small{font-size:13px;line-height:1.5}.meal-start{color:#ffbb65;font-weight:600}
.queue-group td{padding:12px 8px;background:#202832;color:#d4e0ed;font-weight:600}.queue-group.night td{background:#242b42;color:#d8ddff}.queue-group small{margin-left:12px;font-weight:400}.night-task{background:rgba(95,105,176,.08)}.night-badge{display:inline-block;margin-right:7px;padding:2px 6px;border-radius:4px;background:#434e80;color:#e7eaff;font-size:12px;line-height:1.3}.queue-empty td{color:#a4b1c4}
.card-grid{display:grid;gap:8px}.card-node{display:grid;grid-template-columns:85px minmax(0,1fr);gap:10px;align-items:center}.card-list{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:8px}.card-tile{border:1px solid #466174;border-radius:8px;padding:9px 6px;background:#1b3038;min-width:0;text-align:center;white-space:normal;overflow-wrap:anywhere}.card-tile.occupied{background:#433332;border-color:#86594e}.card-tile.buffer{background:#423b28;border-color:#8d7949}.card-tile strong,.card-tile span{display:block}.card-tile span{font-size:12px;margin-top:4px;color:#c1cbd5}@media(max-width:700px){.card-node{grid-template-columns:1fr}.card-list{grid-template-columns:repeat(4,minmax(0,1fr))}}
.card-tile.reserved-user{background:#193b32;border-color:#3f866a}.card-tile.reserved-empty{background:#1d324b;border-color:#4d729a}.card-tile.reserved-other,.card-tile.reserved-mixed{background:#492e32;border-color:#aa5960}.card-tile.unreserved-used{background:#483923;border-color:#ac8748}.card-tile.unreserved-empty{background:#26332d;border-color:#617866}.card-tile.uncertain{background:#30323a;border-color:#757b89}.card-tile .card-reservation{color:#e0e6ef}.card-tile .card-observation{color:#f0f2f6}.card-tile .card-forecast{color:#b6c7df}
.queue-resource-editor{white-space:normal;padding:12px;background:#1b222c}
</style>
<section><label>语言 / Часовой пояс<select id="locale-choice"><option value="zh">中文 · 北京时间</option><option value="ru">Русский · Москва</option></select></label><small id="locale-note"></small></section>
<section><h3>个人账号与桌面通知</h3><p id="account-status"></p><p id="account-message" role="alert" class="error"></p>
<form id="account-form" class="row"><label>工号<input id="employee" autocomplete="username" pattern="([A-Za-z][0-9]{8}|[A-Za-z]wx[0-9]{7}|p_[a-z][a-z0-9_]{0,31})" required></label><label>姓名<input id="name" autocomplete="name" maxlength="60" required></label><button type="submit">登录</button></form>
<div class="row"><button id="logout" class="secondary hidden" type="button">退出个人账号</button><button id="enable-notifications" type="button" disabled>开启并验证桌面通知</button></div><p id="notification-status" role="status">登录后开启并验证桌面通知，才能加入队列。</p></section>
<section><h3>卡预约占用情况</h3><p id="card-capacity-hint">预约与 NPU 进程状态分开显示。</p><p>使用情况来自 NPU 进程采样；“未检出进程”不代表容器或机器已释放。预约人包含登记的共同使用人，采集或归属不明时显示待核实。</p><div id="card-grid" class="card-grid"></div></section>
<section><h3>提交预约</h3><form id="join-form" class="row"><label>机器<select id="machine" required></select></label><label>卡数（合计）<select id="cards" required></select></label><label>预约类型<select id="kind"><option value="normal">普通任务</option><option value="night">夜间长任务</option></select></label><label id="duration-hour-label">预计时长（小时）<select id="hours" required></select></label><label id="duration-minute-label">分钟<select id="minutes" aria-label="预计时长（分钟）"></select></label><label id="start-date-label" class="hidden">预约开始日期<select id="start-date"><option value="">选择日期</option></select></label><label id="start-hour-label" class="hidden">开始时间（小时）<select id="start-hour"><option value="">选择小时</option></select></label><label id="start-minute-label" class="hidden">开始时间（分钟）<select id="start-minute"></select></label><label id="urgent-option" class="urgent-choice hidden"><input id="urgent" type="checkbox">紧急任务</label><label id="backfill-option" class="backfill-choice hidden"><input id="backfill-enabled" type="checkbox" checked>愿意缩短本任务，提前使用空档</label><label id="backfill-min-label" class="hidden">本任务最短使用时长<select id="backfill-min"></select></label><div class="join-actions"><span id="avoid-area" class="hidden"><button id="avoid-toggle" type="button" aria-expanded="false" aria-controls="avoid-form">避开时段</button></span><button id="join" disabled>加入队列</button></div><span id="message" role="status"></span><dialog id="booking-captcha" class="booking-captcha" aria-labelledby="booking-captcha-title"><h3 id="booking-captcha-title">预约验证码</h3><div class="captcha-picture"><img id="booking-captcha-image" alt="预约验证码图片" width="224" height="70"><button id="booking-captcha-refresh" class="secondary" type="button">换一张</button></div><label>输入图片字符<input id="booking-captcha-answer" maxlength="5" autocomplete="off" autocapitalize="characters" placeholder="5 位字符" autofocus></label><small id="booking-captcha-message" role="status"></small><div class="captcha-actions"><button id="booking-captcha-cancel" class="secondary" type="button">取消</button><button id="booking-captcha-submit" type="submit">验证并预约</button></div></dialog></form><div id="avoid-panel-area" class="hidden"><div id="avoid-form" class="avoid-panel hidden"></div></div><p id="resource-hint"></p><p id="reservation-window"></p><p id="queue-rules">普通任务最长 2 小时，分配后最多 10 分钟内点击“开始使用”，最迟须在凌晨 2 点前开始。夜间任务按排程自动开始登记，由本人设置的 agent 启动；夜间交接不检查进程，其他情况可在卡连续空闲后自动结束。每日 9 点清空普通任务登记并取消未开始的夜间预约；已开始的夜间任务保留原时间，用完后自行结束登记。实际任务不会被停止。</p></section>
<div id="queue-alerts" class="hidden" role="status"></div><section><div class="scroll"><table><thead><tr><th>状态</th><th>工号 / 姓名</th><th>资源需求</th><th>机器与卡号</th><th>申请时间</th><th>开始时间</th><th>占用时长</th><th>结束时间</th><th>避开时段</th><th>操作</th></tr></thead><tbody id="tasks"></tbody></table></div></section>'''

HOME_JS = r'''"use strict";
(()=>{
 if(window.__a5QueueHomeLoaded)return;window.__a5QueueHomeLoaded=true;
 const fragment=__FRAGMENT__;
 let currentHost=null,dispose=null;
 function mount(host){
  const root=host.attachShadow({mode:'open'});root.innerHTML=fragment;
  const $=id=>root.getElementById(id);
  let locale='zh';try{if(localStorage.getItem('a3-101-locale-v1')==='ru')locale='ru';}catch(e){}
  const translations={"全选": "Выбрать все", "全不选": "Снять все", "仅避开饭点": "Только обед и ужин", "只避开午休 12:00–14:00 和晚饭 17:30–19:30，清除其他避开选择": "Исключить только 07:00–09:00 и 12:30–14:30 по Москве, сняв остальные интервалы", "北京时间 09:00–次日 02:00，每天重复；黄色时段不开始分配，蓝灰色时段可以开始。默认避开午休 12:00–14:00 和晚饭 17:30–19:30。": "Москва, 04:00–21:00, ежедневно. Жёлтые интервалы исключают начало; сине-серые разрешают. По умолчанию исключены 07:00–09:00 и 12:30–14:30.","预计开始时间暂无法确定，候补中":"Время начала пока не определено; ожидание свободных ресурсов","结束夜间预约只释放登记，不停止容器，确认结束？":"Завершить запись о ночном бронировании? Контейнеры останутся работать.","夜间预约已到期 · 正在释放登记":"Время ночного бронирования истекло · запись освобождается","正在结束登记":"Завершение записи","普通任务须在凌晨 2 点前开始，最晚凌晨 3 点自动结束登记，无需手动操作；超时最多宽限 10 分钟。普通任务优先，未开始的夜间预约可能顺延，机器和卡位保持不变；已进入接管或运行的夜间任务不会被新普通任务中断。本部署不会停止容器，夜间任务需等待实际使用人自行释放资源。夜间预约结束只释放登记，容器继续运行。":"Обычные задачи должны начаться до 21:00 и завершаются в 22:00 по Москве. Обычные задачи имеют приоритет; ночное бронирование может быть отложено. Система не останавливает контейнеры: перед началом дождитесь освобождения ресурсов. Окончание ночного бронирования освобождает запись, контейнеры продолжают работу.","正在验证通知…":"Проверка уведомлений…","重新验证桌面通知":"Проверить уведомления ещё раз","开启并验证桌面通知":"Включить и проверить уведомления","登录后开启并验证桌面通知，才能加入队列。":"Войдите и проверьте уведомления перед подачей заявки.","当前浏览器或访问地址不支持桌面通知，请使用本机隧道或受信任的 HTTPS。":"Этот браузер или адрес не поддерживает уведомления. Используйте локальный туннель или доверенный HTTPS.","正在发送测试桌面通知，请稍候。":"Отправка тестового уведомления…","桌面通知已验证，可以预约。请保持主页打开并登录。":"Уведомления проверены. Оставьте страницу открытой и оставайтесь в системе.","通知已被阻止，请在浏览器站点设置中允许通知，再重新验证。":"Уведомления заблокированы. Разрешите их в настройках сайта и повторите проверку.","请先点击“开启并验证桌面通知”；验证通过后才可加入队列。":"Сначала включите и проверьте уведомления.","操作失败":"Операция не выполнена","通知未开启，请在浏览器站点设置中允许通知。":"Разрешите уведомления в настройках сайта браузера.","A3 排队通知测试":"A3: проверка уведомлений очереди","桌面通知已显示，可返回主页加入队列。":"Тестовое уведомление показано. Можно подать заявку.","未确认测试通知显示成功，请检查浏览器和系统通知设置后重试。":"Проверьте уведомления браузера и системы и повторите попытку.","测试通知发送失败，请开启浏览器和系统通知后重试。":"Не удалось отправить уведомление. Проверьте настройки и повторите попытку.","单机任意机器":"Любая машина","单机 ":"Одна машина: ","双机":"Две машины"," 卡":" карт","双机合计 ":"Всего на двух машинах: "," 卡，每台 ":" карт, на каждой: "," 卡；具体卡号按队列可用情况分配。":" карт; номера назначаются по доступности.","自动选择可用单机，按队列分配机器和卡号。":"Машина и номера карт назначаются очередью автоматически.","使用 ":"Машина: ","，具体卡号按队列可用情况分配。":"; номера карт назначаются по доступности."," 小时":" ч"," 分钟":" мин","0 分钟":"0 мин","不足 1 分钟":"менее 1 мин","明天":"Завтра","今天":"Сегодня"," 点":" ч","选择小时":"Выберите час"," 分":" мин","预计时长至少 5 分钟":"Минимальная длительность — 5 минут","夜间任务最长 13 小时":"Ночная задача: не более 13 часов","普通任务最长 2 小时":"Обычная задача: не более 2 часов","预计结束时间不能超过次日上午 9 点":"Расчётное окончание не может быть позже 04:00 следующего дня по Москве","夜间任务开始时间须在晚上 20:00 至次日 09:00 前":"Ночная задача должна начинаться с 15:00 до 04:00 по Москве","所选开始时间已过，请重新选择。":"Выбранное время уже прошло. Выберите другое.","当前日期没有可选的开始时间，请选择其他日期。":"На выбранную дату нет доступного времени. Выберите другую дату.","夜间任务开始时间为 20:00 至次日 09:00 前，最长 13 小时；分钟按 5 分钟选择；后来的预约需避开已有排程。":"Ночные задачи начинаются с 15:00 до 04:00 по Москве, длительность — до 13 часов, шаг — 5 минут. Новые заявки не должны пересекаться с существующими.","预计结束时间超出次日 9 点，仍可预约。":"Окончание после 04:00 по Москве; заявку всё ещё можно подать.","普通任务预计结束时间不晚于 ":"Расчётное окончание обычной задачи не позднее ","机器和卡号固定；普通任务优先，夜间开始时间可能顺延。":"Машина и карты закреплены; обычные задачи имеют приоритет, поэтому ночное начало может сдвинуться.","提交成功后机器和卡号固定；所选时段冲突时请调整预约。":"После подачи машина и карты закреплены. При пересечении измените заявку.","普通任务须在凌晨 2 点前开始，超过凌晨 3 点的时长会自动截短。":"Обычную задачу нужно начать до 21:00 по Москве; длительность после 22:00 сокращается.","待分配":"Ожидает распределения","A3 超时任务共同阻塞":"A3: несколько просроченных задач блокируют очередь","A3 超时任务阻塞后续预约":"A3: просроченная задача блокирует очередь","A3 超时任务已转为瓶颈":"A3: просроченная задача стала узким местом","A3 插队提醒":"A3: предупреждение о незарегистрированном использовании","A3 预约资源占用提醒":"A3: заняты зарезервированные ресурсы","A3 预约清空通知":"A3: очистка регистраций","A3 夜间预约顺延提醒":"A3: ночная заявка перенесена","A3 排队延长提醒":"A3: время использования продлено","A3 预约登记已释放":"A3: регистрация освобождена","A3 使用超时提醒":"A3: время использования истекло","你的超时预约与其他超时任务共同影响后续预约，请尽快处理。":"Ваша просроченная задача вместе с другими задерживает очередь. Пожалуйста, завершите её.","你的超时预约占用后续预约所需资源，请尽快处理。":"Ваша просроченная задача занимает ресурсы следующих заявок. Пожалуйста, завершите её.","你的超时预约已由非瓶颈转为瓶颈，正在阻挡后续预约，请尽快处理。":"Ваша просроченная задача стала узким местом и блокирует очередь.","通知发送失败，请重新验证桌面通知。":"Не удалось отправить уведомление. Повторите проверку.","A3 预约已重新排程":"A3: очередь пересчитана","超过 10 分钟未开始，这次分配已释放，预约按资源阻挡关系重新排程。请查看新的排队状态。":"Начало не подтверждено в течение 10 минут. Выделение освобождено, очередь пересчитана с учетом зависимостей ресурсов.","A3 资源已分配":"A3: ресурсы выделены","A3 提醒：请及时开始使用":"A3: подтвердите начало использования","，剩余 ":", осталось "," 分钟。请点击“开始使用”，超时预约会让位给其阻挡的首个后续任务。":" мин. Нажмите «Начать». При пропуске срока заявка уступит первой следующей, которой нужны ее ресурсы.","登记释放不会停止实际进程，请先查看卡使用情况。":"Освобождение регистрации не останавливает процессы. Проверьте карты.","A3 已开始使用":"A3: использование началось","当前是瓶颈任务，预计结束时间会影响等待中的预约，请按时释放。":"Задача влияет на ожидающие заявки. Освободите ресурсы вовремя.","请留意预计结束时间。":"Следите за ожидаемым временем окончания.","A3 预约已到预计结束时间":"A3: достигнуто ожидаемое окончание","请自行停止服务，并在主页结束登记。":"Остановите сервис и завершите регистрацию на главной странице.","A3 瓶颈任务即将到期":"A3: скоро истечёт срок задачи, блокирующей очередь","预计剩余 ":"Осталось примерно "," 分钟；预计结束时间会影响等待中的预约。":" мин; окончание влияет на ожидающие заявки.","桌面通知发送失败，请重新验证通知后再提交预约。":"Не удалось отправить уведомление. Повторите проверку перед подачей заявки.","桌面通知发送失败，请重新开启并验证。":"Не удалось отправить уведомление. Повторите проверку.","每台 ":"На каждой машине "," 个卡位（0–":" карт (0–","），双机合计 ":"), всего на двух машинах "," 卡。预约与 NPU 进程状态分开显示。":" карт. Бронирование и процессы NPU показаны отдельно.","已预约":"Зарезервировано","预约人使用":"Использует владелец","其他人使用":"Использует другой пользователь","预约人及其他人使用":"Используют владелец и другие","未检出进程":"Процессы не обнаружены","使用人待核实":"Пользователь не определён","使用情况待核实":"Использование не определено","未预约":"Не зарезервировано","检测到进程":"Обнаружен процесс","预约冲突":"Конфликт бронирований","待核实":"Требуется проверка"," 号卡":" карта","已分配":"Выделено","检测到预约申请人或已登记共同使用人的 NPU 进程":"Обнаружен процесс NPU владельца или совместного пользователя","检测到不属于此卡预约人或共同使用人的 NPU 进程，请核对进程归属":"Обнаружен процесс другого пользователя; проверьте владельца","采集、卡号或进程归属不完整，无法确认该卡的完整使用情况":"Неполные данные о процессе или карте; требуется проверка","开始缓冲中":"Буфер перед началом","预约空档 ":"Свободно примерно ","预约空档待确认":"Свободный интервал уточняется","暂无后续预约":"Следующих заявок нет","已登录：":"Вошёл: ","未登录":"Вход не выполнен","普通任务须在凌晨 2 点前开始，最晚凌晨 3 点自动结束登记，无需手动操作；超时最多宽限 10 分钟。普通任务优先，未开始的夜间预约可能顺延，机器和卡位保持不变；已进入接管或运行的夜间任务不会被新普通任务中断。本部署不会停止容器，夜间任务需等待实际使用人自行释放资源。":"Обычные задачи должны начинаться до 21:00 по Москве; регистрация автоматически заканчивается не позднее 22:00. После просрочки даётся до 10 минут. Обычные задачи имеют приоритет; не начавшаяся ночная задача может быть перенесена. Система не останавливает контейнеры: пользователи должны сами освободить ресурсы.","普通任务超时后有 10 分钟可延长，未延长则自动释放登记，容器和任务不会被停止。":"После просрочки есть 10 минут на продление. Иначе регистрация освобождается; процессы не останавливаются.","夜间任务":"Ночные задачи","普通任务":"Обычные задачи","卡位固定；未开始的夜间任务可能顺延":"Карты закреплены; не начавшиеся ночные задачи могут быть перенесены","已确认的机器、卡位和时段固定":"Машина, карты и период подтверждены","顺位按类型分别显示，实际分配以排程为准":"Позиции показаны отдельно по типам; распределение определяется расписанием","暂无夜间任务":"Нет ночных задач","暂无普通任务":"Нет обычных задач","夜间预约已到期 · 等待资源释放":"Ночная заявка истекла · ожидание освобождения","使用中 · 已超时 ":"Используется · просрочено на "," 分钟 · ":" мин · ","阻塞后续预约":"Блокирует следующие заявки","与其他超时任务共同阻塞":"Блокирует вместе с другими просроченными задачами","阻塞后续预约（尚有其他占用）":"Блокирует заявки (есть другие занятые ресурсы)","当前非瓶颈":"Пока не является узким местом","使用中 · 瓶颈任务":"Используется · узкое место","旧预约冲突 · 待处理":"Конфликт старой заявки · требуется проверка","资源释放待确认":"Ожидается подтверждение освобождения","已预约 · 接管中":"Зарезервировано · ожидание передачи","等待中 · 组内第 ":"Ожидает · позиция в группе: "," 位":"","已分配，待开始":"Выделено, ожидает начала","使用中":"Используется","夜间":"Ночь","预计无法在凌晨 2 点前开始，候补中":"Вероятно, не начнётся до 21:00 по Москве; резерв","资源提前释放时可替补；可考虑申请夜间任务，并自行设置自己的 agent 定时拉起任务。":"Задача может начаться при досрочном освобождении. Можно подать ночную заявку и настроить запуск через агента.","⚠ 预约卡仍检测到其他人的进程，请先核实实际使用情况":"⚠ На зарезервированных картах обнаружены чужие процессы. Проверьте использование.","紧急":"Срочно","正在结束：等待使用人释放资源":"Завершение: ожидается освобождение ресурсов пользователем","夜间接管已回收部分卡位":"При ночной передаче часть карт возвращена","已延长 ":"Продлено на ","超时处理剩余 ":"До освобождения регистрации осталось ","预计还可超时 ":"Расчётный запас просрочки: ","可超时余量待确认":"Запас просрочки уточняется","按争用同一批等待资源的任务预计结束时间计算，不含确认缓冲；实际结束时间可能变化。":"Оценка по времени окончания конкурирующих задач, без буфера подтверждения; фактическое время может измениться.","共同：":"Совместно: ","双机共 ":"Две машины, всего "," 卡（各 ":" карт (по "," 卡）":" карт)","单机":"Одна машина","预计 ":"Прогноз: ","预计可能变化，以实际分配为准":"Прогноз может измениться","指定双机（待分配）":"Две выбранные машины (ожидают распределения)","指定 ":"Выбрано: ","（待分配）":" (ожидает распределения)","请在 ":"Начните в течение ","分":" мин ","秒内开始":" сек","超时顺延 ":"Переносов из-за просрочки: "," 次":" раз","时段已过，请取消后重新预约":"Период прошёл; отмените и подайте заявку снова","可立即开始":"Можно начать сейчас","预约 ":"Заявлено: ","候补：凌晨 2 点前未排到":"Резерв: начало до 21:00 по Москве не ожидается","预计时间待确认":"Время начала уточняется","结束时间超出次日 9 点":"Окончание после 04:00 по Москве","已按凌晨 3 点截止时间截短":"Длительность сокращена до 22:00 по Москве","已按夜间预约和截止时间截短":"Длительность сокращена по ограничению","原预约 ":"Первоначально: ","🍴 饭点开始":"🍴 Начало во время приёма пищи","结束夜间预约需要先自行停止占用预约卡的任务并释放资源，确认结束？":"Для завершения ночной заявки самостоятельно остановите задачи и освободите ресурсы. Завершить?","确认已自行停止服务并释放这些卡，结束登记？":"Вы остановили сервис и освободили карты. Завершить регистрацию?","开始使用":"Начать использование","取消预约":"Отменить заявку","夜间资源接管中，请待开始后结束登记":"Ожидается передача ресурсов; завершите после начала","结束登记":"Завершить регистрацию","延长时长":"Длительность продления","延长使用":"Продлить использование","置顶":"В начало очереди","↑ 调高":"↑ Выше","↓ 调低":"↓ Ниже","取消紧急":"Отменить срочность","设为紧急":"Сделать срочной","收起避开时段":"Скрыть исключаемые интервалы","修改避开时段":"Изменить исключаемые интервалы","保存后会移除旧的 02:00–09:00 避开选项。":"При сохранении старые исключения с 21:00 до 04:00 следующего дня по Москве будут удалены.","保存避开时段":"Сохранить интервалы","点击移除 ":"Нажмите для удаления: ","移除允许用户 ":"Удалить пользователя: ","允许用户（点击移除）":"Разрешённые пользователи (нажмите для удаления)","收起共同使用人":"Скрыть совместных пользователей","登记共同使用人":"Добавить совместного пользователя","搜索工号或姓名":"Поиск по табельному номеру или имени","搜索允许用户工号或姓名":"Поиск разрешённого пользователя","请输入姓名或至少 3 位工号":"Введите имя или не менее 3 цифр табельного номера","请输入有效的工号或姓名":"Введите корректный табельный номер или имя","未找到匹配用户":"Пользователь не найден","正在查询…":"Поиск…","请先开启桌面通知并通过测试，才能加入队列。":"Сначала включите и проверьте уведомления.","按北京时间每天重复；点亮表示该时间范围内不会开始分配，例如 12:00–12:30 包含 12:00，不包含 12:30。灰色表示可以开始。":"Повторяется ежедневно по московскому времени; выбранные интервалы исключают начало. Начало включено, конец не включён.","夜间预约卡位仍有其他进程；本部署不停止容器，请使用人自行释放。":"На картах ночной заявки ещё есть процессы. Система не останавливает контейнеры; пользователи должны освободить ресурсы.","已加入统一队列":"Заявка добавлена в очередь","已提交夜间预约；普通任务优先，开始时间可能顺延":"Ночная заявка принята; начало может сдвинуться из-за приоритета обычных задач","已登记开始，请自行启动任务":"Начало зарегистрировано; запустите задачу самостоятельно","已结束登记，预约资源已释放":"Регистрация завершена; ресурсы освобождены","已取消预约":"Заявка отменена","已延长使用时间，队列预计时间已更新":"Время использования продлено, прогноз очереди обновлён","已更新避开时段，预计开始时间已重新计算":"Исключаемые интервалы сохранены; прогноз пересчитан","已更新该预约的允许用户":"Совместные пользователи обновлены","夜间预约正在结束，请自行停止任务，确认资源释放后完成。":"Ночная заявка завершается. Остановите задачу и освободите ресурсы."},staticTranslations={"个人账号与桌面通知":"Личная учётная запись и уведомления","工号":"Табельный номер","姓名":"Имя","登录":"Войти","退出个人账号":"Выйти","开启并验证桌面通知":"Включить и проверить уведомления","卡预约占用情况":"Бронирование и использование карт","预约与 NPU 进程状态分开显示。":"Бронирование и процессы NPU показаны отдельно.","使用情况来自 NPU 进程采样；“未检出进程”不代表容器或机器已释放。预约人包含登记的共同使用人，采集或归属不明时显示待核实。":"Данные основаны на процессах NPU. Отсутствие процесса не означает, что контейнер или машина освобождены. Совместные пользователи считаются разрешёнными; неполные данные требуют проверки.","提交预约":"Подать заявку","机器":"Машина","卡数（合计）":"Количество карт (всего)","预约类型":"Тип задачи","普通任务":"Обычная задача","夜间长任务":"Длительная ночная задача","预计时长（小时）":"Длительность (часы)","分钟":"Минуты","预约开始日期":"Дата начала","开始时间（小时）":"Время начала (часы)","开始时间（分钟）":"Время начала (минуты)","选择日期":"Выберите дату","选择小时":"Выберите час","紧急任务":"Срочная задача","加入队列":"Встать в очередь","选择避开时段":"Выбрать исключаемые интервалы","默认避开午休 12:00–14:00 和晚饭 17:30–19:30；饭点可工作的用户可以取消选择。":"По умолчанию исключены 07:00–09:00 и 12:30–14:30 по Москве. Если вы можете работать в это время, снимите выбор.","状态":"Статус","工号 / 姓名":"Табельный номер / имя","资源需求":"Требуемые ресурсы","机器与卡号":"Машина и карты","申请时间":"Время заявки","开始时间":"Начало","占用时长":"Длительность","结束时间":"Окончание","操作":"Действия","预计时长（分钟）":"Длительность (минуты)"};
  Object.assign(translations,{"愿意缩短本任务，提前使用空档": "Готов сократить эту задачу и использовать свободный интервал раньше", "本任务最短使用时长": "Минимальная длительность этой задачи", "修改提前使用设置": "Настроить ранний запуск", "收起提前使用设置": "Скрыть настройки раннего запуска", "保存提前使用设置": "Сохранить настройки раннего запуска", "短时插空最低时长": "Минимальная длительность раннего запуска", "可缩短至至少 ": "Можно сократить минимум до ", "不缩短本任务": "Не сокращать эту задачу", "短时插空，剩余时间会随开始时间缩短": "Ранний запуск: доступное время уменьшается до начала", "这是短时插空，当前最多使用约 ": "Ранний запуск: сейчас доступно до ", " 分钟；确认后可用时长会继续减少。请按时自行停止任务，确认开始？": " мин; время продолжит сокращаться. Остановите задачу вовремя. Начать?", " 勾选“愿意缩短本任务”后，当前序任务暂不能开始时，系统可在不低于最短使用时长的前提下，让本任务提前使用空档。请按时自行停止任务，不能延长影响前序预约。": " Если разрешить сокращение задачи, она может занять свободный интервал раньше без задержки предыдущей заявки. Остановите задачу вовремя; продление не должно задерживать очередь.", "已更新短时插空设置，队列已重新计算": "Настройки раннего запуска сохранены; очередь пересчитана.", "最短插空时长须为 5 分钟的整数倍，且不超过预约时长": "Минимальная длительность должна быть кратна 5 минутам и не превышать срок заявки.", "插空任务不能延长到影响前序预约，请按时结束登记并自行停止任务": "Продление задержит предыдущую заявку. Завершите регистрацию и остановите задачу вовремя.", "插空剩余时间不足最低接受时长，请继续等待": "Оставшееся время меньше выбранного минимума. Продолжайте ожидание."});Object.assign(staticTranslations,{"愿意缩短本任务，提前使用空档": "Готов сократить эту задачу и использовать свободный интервал раньше", "本任务最短使用时长": "Минимальная длительность этой задачи"});
  Object.assign(translations,{"紧急任务不受延长次数限制，确认延长 ": "Для срочной заявки число продлений не ограничено. Продлить на "});
  const translateUi=s=>locale==='ru'?(translations[s]??s):s;
  Object.assign(translations,{"每条预约最多延长一次，这是唯一一次延长机会。确认延长 ": "Каждую заявку можно продлить только один раз. Это единственная возможность продления. Продлить на ", " 分钟？": " мин?", "；本预约的唯一一次延长已使用": "; единственное продление этой заявки использовано", "延长次数已用完（最多 1 次）": "Продление использовано (не более 1 раза)", " 普通预约最多延长一次，紧急任务不限制延长次数；每次可选 10、20 或 30 分钟，申请失败不占用次数。": " Обычную заявку можно продлить один раз, срочную — многократно. Каждое продление на 10, 20 или 30 минут. Отклонённая попытка не расходует продление."});
  const displayZone=()=>locale==='ru'?'Europe/Moscow':'Asia/Shanghai';
  const dashboardWords={"101 / 103 · NPU 资源监控":"101 / 103 · Мониторинг NPU","主机":"Хост","未登录 · 管理员登录":"Вход администратора","在线主机":"Хосты в сети","健康 NPU":"Исправные NPU","NPU 平均利用率":"Средняя загрузка NPU","HBM 总使用量":"Использование HBM","共享盘剩余容量":"Свободное место в общем хранилище","共享盘使用率":"Использование общего хранилища","容器管控 · 持续拦截":"Управление контейнерами · журнал","工号":"Табельный номер","容器":"Контейнер","管控标记":"Метка управления","最近结果":"Последний результат","白名单管理":"Белый список","持续拦截":"Постоянная блокировка","已自动停止":"Автоматически остановлен","管理白名单":"Управление белым списком","NPU 进程归属与工作目录":"Владельцы и рабочие каталоги процессов NPU","排队状态":"Статус очереди","姓名":"Имя","归属依据":"Источник определения владельца","运行用户":"Пользователь процесса","进程":"Процесс","已登记使用":"Использование зарегистрировано","目录/容器线索":"Каталог / контейнер","待核实":"Требуется проверка","排队与资源分配":"Очередь и распределение ресурсов","正在加载预约功能…":"Загрузка очереди…","按工号与目录汇总 · 仅 NPU 进程":"По табельному номеру и каталогу · только процессы NPU","NPU 利用率 · 每张卡":"Загрузка NPU · по картам","HBM 使用率 · 每张卡":"Использование HBM · по картам","NPU 温度":"Температура NPU","NPU 功耗":"Потребление энергии NPU","CPU 使用率":"Загрузка CPU","主机内存使用率":"Использование памяти хоста","业务与数据网卡 · 接收带宽":"Сетевой трафик · приём","业务与数据网卡 · 发送带宽":"Сетевой трафик · передача","本地磁盘使用率":"Использование локального диска","共享存储可用容量":"Свободное место общего хранилища","指标采集状态":"Состояние сбора метрик","NPU 进程数":"Количество процессов NPU","未登记使用（疑似插队）":"Использование без регистрации","超时释放后仍有进程":"Процесс остался после освобождения по просрочке","到时释放后仍有进程":"Процесс остался после окончания заявки","跨日继续使用":"Продолжение использования после смены дня","Dashboards":"Панели","Starred":"Избранное","Sign in":"Войти","Refresh":"Обновить","No data":"Нет данных","All":"Все","Last 30 minutes":"Последние 30 минут","Last 5 minutes":"Последние 5 минут","Last 15 minutes":"Последние 15 минут","Last 1 hour":"Последний час","Last 3 hours":"Последние 3 часа","Last 6 hours":"Последние 6 часов","Last 12 hours":"Последние 12 часов","Last 24 hours":"Последние 24 часа","Last 2 days":"Последние 2 дня","Last 7 days":"Последние 7 дней","Last 30 days":"Последние 30 дней","Last 90 days":"Последние 90 дней","Last 6 months":"Последние 6 месяцев","Last 1 year":"Последний год","Last 2 years":"Последние 2 года","Last 5 years":"Последние 5 лет","Yesterday":"Вчера","Day before yesterday":"Позавчера","This day last week":"Этот день на прошлой неделе","Previous week":"Предыдущая неделя","Previous month":"Предыдущий месяц","Previous fiscal quarter":"Предыдущий финансовый квартал","Previous year":"Предыдущий год","Previous fiscal year":"Предыдущий финансовый год","Today":"Сегодня","Today so far":"Сегодня до текущего момента","This week":"Эта неделя","This week so far":"Эта неделя до текущего момента","This month":"Этот месяц","This month so far":"Этот месяц до текущего момента","This year":"Этот год","This year so far":"Этот год до текущего момента","This fiscal quarter so far":"Этот финансовый квартал до текущего момента","This fiscal quarter":"Этот финансовый квартал","This fiscal year so far":"Этот финансовый год до текущего момента","This fiscal year":"Этот финансовый год","Absolute time range":"Абсолютный диапазон времени","From":"С","To":"До","Apply time range":"Применить диапазон","Change time settings":"Изменить настройки времени","Moscow":"Москва","It looks like you haven't used this time picker before. As soon as you enter some time intervals, recently used intervals will appear here.":"Недавно использованные интервалы появятся здесь.","Read the documentation to find out more about how to enter custom time ranges.":"Подробнее о вводе произвольных интервалов см. в документации.","近期超时释放（待核实）":"Недавно освобождено по просрочке (требуется проверка)","近期到时释放（待核实）":"Недавно освобождено по сроку (требуется проверка)"},dashboardNodes=new Map(),dashboardInputs=new Map();let dashboardFrame=0,dashboardObserver=null;
  function translateDashboard(){
   dashboardFrame=0;
   if(locale!=='ru'){for(const [node,entry] of dashboardNodes){if(node.isConnected&&node.nodeValue===entry.translated)node.nodeValue=entry.original;}dashboardNodes.clear();for(const [el,original] of dashboardInputs){if(el.isConnected&&el.getAttribute('placeholder')==='Поиск...')el.setAttribute('placeholder',original);}dashboardInputs.clear();return;}
   const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);while(walker.nextNode()){
    const node=walker.currentNode,parent=node.parentElement;if(!parent||parent.closest('script,style,textarea,input'))continue;
    const original=node.nodeValue,trimmed=original.trim();if(!dashboardWords[trimmed])continue;
    const translated=original.replace(trimmed,dashboardWords[trimmed]);dashboardNodes.set(node,{original,translated});node.nodeValue=translated;
   }
   for(const el of document.querySelectorAll('input[placeholder="Search..."]')){dashboardInputs.set(el,'Search...');el.setAttribute('placeholder','Поиск...');}
   for(const node of dashboardNodes.keys())if(!node.isConnected)dashboardNodes.delete(node);
   for(const el of dashboardInputs.keys())if(!el.isConnected)dashboardInputs.delete(el);
  }
  function scheduleDashboardTranslation(){if(!dashboardFrame)dashboardFrame=requestAnimationFrame(translateDashboard);}
  function applyDashboardTimezone(){
   if(!location.pathname.startsWith('/d/'))return;
   const next=new URL(location.href),zone=displayZone();if(next.searchParams.get('timezone')===zone)return;
   next.searchParams.set('timezone',zone);history.replaceState(history.state,'',next);window.dispatchEvent(new PopStateEvent('popstate',{state:history.state}));
  }
  dashboardObserver=new MutationObserver(scheduleDashboardTranslation);dashboardObserver.observe(document.body,{subtree:true,childList:true,characterData:true});scheduleDashboardTranslation();

  function translateAlert(alert){
   if(locale!=='ru')return alert;
   const text=alert.message||'',who=(text.match(/^(.+?（[^）]+）)/)||[])[1]||'',mins=(text.match(/已超时 (\d+) 分钟/)||[])[1];let message;
   switch(alert.kind){
    case 'reset':message='В 04:00 по Москве обычные регистрации очищены; ночные заявки выполняются по расписанию.';break;
    case 'night-rescheduled':message='Ночная заявка ожидает освобождения ресурсов или перенесена из-за приоритета обычных задач. Проверьте актуальное время на странице.';break;
    case 'extended-next':message=who+' продлил использование. Проверьте обновлённый прогноз начала.';break;
    case 'overdue':case 'overdue-joint':case 'overdue-dependent':case 'overdue-nonblocking':message=who+' использует ресурсы сверх срока. Завершите регистрацию или продлите её в течение 10 минут; крайний срок — 22:00 по Москве.';break;
    case 'overdue-next':message=who+' просрочил заявку'+(mins?' на '+mins+' мин':'')+'. После освобождения ресурсов ваша заявка может начаться.';break;
    case 'overdue-joint-next':case 'overdue-dependent-next':message=who+' просрочил заявку'+(mins?' на '+mins+' мин':'')+'. Это может повлиять на очередь; другие ресурсы тоже могут быть заняты. Следите за прогнозом на странице.';break;
    case 'overtime-release':message='Ваша регистрация автоматически освобождена из-за просрочки или достижения 22:00 по Москве. Система не останавливает контейнеры; остановите задачу самостоятельно.';break;
    case 'over-allocation':message=who+' использует карты сверх своей заявки и занимает ваши зарезервированные ресурсы. Проверьте ситуацию.';break;
    case 'unregistered':message='Обнаружен незарегистрированный процесс на зарезервированной карте. Проверьте владельца и использование ресурсов.';break;
    default:message=translateUi(text);
   }
   return {...alert,message};
  }
  function translateMonitorError(text){if(locale!=='ru')return text;const node=(text.match(/^(node-[\w-]+)/)||[])[1];if(node)return 'Сбор процессов на '+node+' недоступен; проверка использования приостановлена.';return translateUi(text);}

  Object.assign(translations,{'机器外借':'Сервер временно передан','修改预约':'Изменить заявку','保存预约':'Сохранить заявку','修改预约资源':'Изменить ресурсы','整段任务避开':'Исключить на всё время работы','只避开开始时间':'Исключить только для начала','保存个人偏好':'Сохранить настройки','保存为默认':'По умолчанию','避开饭点':'Обед и ужин','避开深夜':'Поздний вечер','外借中':'Передан','暂停预约':'Бронь приостановлена','暂不可分配':'Недоступно',});
  Object.assign(staticTranslations,translations);
  const staticNodes=[];const walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT);while(walker.nextNode()){const node=walker.currentNode,original=node.nodeValue;if(staticTranslations[original]!==undefined)staticNodes.push([node,original]);}
  const staticAttrs=[];for(const node of root.querySelectorAll('[aria-label],[placeholder]'))for(const name of ['aria-label','placeholder']){const value=node.getAttribute(name);if(value&&staticTranslations[value])staticAttrs.push([node,name,value]);}
  function applyLocale(){for(const [node,original] of staticNodes)node.nodeValue=locale==='ru'?staticTranslations[original]:original;for(const [node,name,value] of staticAttrs)node.setAttribute(name,locale==='ru'?staticTranslations[value]:value);$('locale-choice').value=locale;$('locale-note').textContent=locale==='ru'?'Отображение и ввод: Москва (UTC+3). Правила очереди не меняются; выберите время начала заново.':'显示与输入：北京时间（UTC+8）；切换不改变排队规则，请重新选择开始时间。';}
  applyLocale();
  let machineNodes='',state=null,polling=false,stopped=false,submitting=false,verifiedUser=null,verifying=false,version=0,lastRefreshAt=0,composingAllowed=false,autoCheckUser=null;
  let failure='';const delivered=new Map(),openNotices=new Set(),alertSeen=new Set(),overdueNotices=new Map(),bottleneckStates=new Map(),allowedEditors=new Map(),avoidEditors=new Map(),backfillEditors=new Map(),resourceEditors=new Map(),extendChoices=new Map(),extending=new Set();
  const mealAvoid=[24,25,26,27,35,36,37,38],lateAvoid=[44,45,46,47],defaultAvoid=[...mealAvoid],initialAvoid=new Set(defaultAvoid);
  const avoidSlots=[...Array.from({length:30},(_,index)=>18+index),0,1,2,3];
  const availableAvoidSlots=new Set(avoidSlots);
  let initialWhole=false,personalWhole=false;
  let personalAvoid=[...defaultAvoid],avoidAccount=undefined,avoidDefaultKey="",initialAvoidDirty=false,savingInitialAvoid=false;
  function resetInitialAvoid(){initialAvoid.clear();for(const slot of personalAvoid)initialAvoid.add(slot);initialWhole=personalWhole;initialAvoidDirty=false;renderAvoidGrid($("avoid-form"),initialAvoid);}
  function syncAvoidDefaults(next){
   const account=next.user&&next.user.id||null,slots=Array.isArray(next.default_avoid_slots)?next.default_avoid_slots.filter(slot=>Number.isInteger(slot)&&availableAvoidSlots.has(slot)):defaultAvoid,whole=next.default_avoid_full_duration===true,key=JSON.stringify([slots,whole]),changed=account!==avoidAccount;
   personalAvoid=[...slots];personalWhole=whole;if(changed){avoidEditors.clear();resourceEditors.clear();initialAvoidDirty=false;}if(changed||(key!==avoidDefaultKey&&!initialAvoidDirty))resetInitialAvoid();avoidAccount=account;avoidDefaultKey=key;
  }
  function clearAllowedEditors(){for(const editor of allowedEditors.values())clearTimeout(editor.timer);allowedEditors.clear();}
  function expandPanel(){
   const item=host.closest('.react-grid-item'),grid=item&&item.parentElement,panel=host.closest('section[data-testid]');
   if(!item||!grid||!panel||!item.contains(panel))return {update:()=>{},dispose:()=>{}};
   const originals=new Map();let baseItem=parseFloat(item.style.height)||0,baseGrid=parseFloat(grid.style.height)||0,lastItem=0,lastGrid=0,frame=0;
   function set(el,prop,value){let saved=originals.get(el);if(!saved){saved=new Map();originals.set(el,saved);}if(!saved.has(prop))saved.set(prop,[el.style.getPropertyValue(prop),el.style.getPropertyPriority(prop)]);if(el.style.getPropertyValue(prop)!==value||el.style.getPropertyPriority(prop)!=='important')el.style.setProperty(prop,value,'important');}
   set(host,'height','auto');for(let el=host;el&&el!==panel;el=el.parentElement)set(el,'overflow','visible');
   function layout(){
    frame=0;if(stopped||!item.isConnected)return;
    const height=parseFloat(item.style.height)||0,gridHeight=parseFloat(grid.style.height)||0;
    if(height&&height!==lastItem)baseItem=height;if(gridHeight&&gridHeight!==lastGrid)baseGrid=gridHeight;
    const content=host.getBoundingClientRect(),container=panel.getBoundingClientRect(),needed=Math.ceil(content.height+content.top-container.top+12);
    const expanded=Math.max(baseItem,needed),extra=Math.max(0,expanded-baseItem);lastItem=expanded;lastGrid=baseGrid+extra;
    set(item,'height',expanded+'px');set(panel,'height',expanded+'px');set(grid,'height',lastGrid+'px');
    const y=el=>{const match=(el.style.transform||'').match(/translate\(\s*[-\d.]+px\s*,\s*([-\d.]+)px\s*\)/);return match?Number(match[1]):null;};
    const top=y(item);if(top!==null)for(const sibling of grid.children){if(sibling===item||!sibling.classList.contains('react-grid-item'))continue;const position=y(sibling);if(position!==null&&position>=top+baseItem-1)set(sibling,'translate','0px '+extra+'px');}
   }
   function schedule(){if(!frame)frame=requestAnimationFrame(layout);}
   const observer=typeof ResizeObserver==='function'?new ResizeObserver(schedule):null;if(observer)observer.observe(host);window.addEventListener('resize',schedule);schedule();
   return {update:layout,dispose:()=>{if(observer)observer.disconnect();window.removeEventListener('resize',schedule);if(frame)cancelAnimationFrame(frame);for(const [el,values] of originals)for(const [prop,[value,priority]] of values){if(value)el.style.setProperty(prop,value,priority);else el.style.removeProperty(prop);}}};
  }
  const expansion=expandPanel();
  const registered=()=>!!(state&&state.user&&state.user.registered);
  const supported=()=>window.isSecureContext&&('Notification' in window);
  const permission=()=>supported()?Notification.permission:'unsupported';
  const desktopNotifications=window.__resourcePoolDesktopVerified===true&&!!window.chrome?.webview;
  const ready=()=>registered()&&state.reservation_allowed!==false&&(desktopNotifications||verifiedUser===state.user.id&&permission()==='granted');
  function verificationSaved(user){try{return localStorage.getItem('a5-notification-verified-v1:'+user)==='1';}catch(e){return false;}}
  function saveVerification(user,valid){if(!user)return;try{const key='a5-notification-verified-v1:'+user;if(valid)localStorage.setItem(key,'1');else localStorage.removeItem(key);}catch(e){}}
  function element(tag,text){const el=document.createElement(tag);el.textContent=typeof text==='string'&&tag!=='td'?translateUi(text):text;return el;}
  function report(text,error=false){$('message').textContent=text;$('message').className=error?'error':'good';if($('booking-captcha').open){$('booking-captcha-message').textContent=text;$('booking-captcha-message').className=error?'error':'good';}}
  function normalEnqueueClosed(){
   return $('kind').value!=='night'&&(state?.reservation_window?.normal_enqueue_after??0)>(state?.server_time??0);
  }
  function gate(){
   if(!desktopNotifications){
    if(permission()!=='granted'){if(registered())saveVerification(state.user.id,false);verifiedUser=null;autoCheckUser=null;}
    else if(registered()&&!verifying&&!failure&&verificationSaved(state.user.id))verifiedUser=state.user.id;
   }
   $('join').disabled=!ready()||submitting||normalEnqueueClosed();
   $('booking-captcha-submit').disabled=$('join').disabled;
   $('booking-captcha-refresh').disabled=submitting;
   $('booking-captcha-cancel').disabled=submitting;
   const saveDefault=$('save-avoid-default');if(saveDefault)saveDefault.disabled=!registered()||savingInitialAvoid;
   $('enable-notifications').classList.toggle('hidden',desktopNotifications);
   $('enable-notifications').disabled=desktopNotifications||!registered()||verifying||!supported();
   $('enable-notifications').textContent=verifying?'正在验证通知…':ready()?'重新验证桌面通知':'开启并验证桌面通知';
   const note=$('notification-status');note.className=ready()?'good':'error';
   note.textContent=registered()&&state.reservation_allowed===false?(state.reservation_block_reason||'当前账号无法预约，请联系管理员核实白名单'):desktopNotifications?(!registered()?'登录预约账号后即可接收客户端通知。':permission()!=='granted'||failure?'客户端通知暂不可用。':'客户端桌面通知已启用，可以预约。'):!registered()?'登录后开启并验证桌面通知，才能加入队列。':!supported()?'当前浏览器或访问地址不支持桌面通知，请使用本机隧道或受信任的 HTTPS。':verifying?'正在发送测试桌面通知，请稍候。':ready()?'桌面通知已验证，可以预约。请保持主页打开并登录。':failure|| (permission()==='denied'?'通知已被阻止，请在浏览器站点设置中允许通知，再重新验证。':'请先点击“开启并验证桌面通知”；验证通过后才可加入队列。');
  }
  async function api(name,data){
   const response=await fetch('/a5-queue/api/'+name,{method:data===undefined?'GET':'POST',credentials:'same-origin',cache:'no-store',headers:data===undefined?{'X-A5-Queue-UI-Version':__QUEUE_UI_VERSION__}:{'Content-Type':'application/json','X-A5-Queue':'queue-v1','X-A5-Queue-UI-Version':__QUEUE_UI_VERSION__},body:data===undefined?undefined:JSON.stringify(data)});
   const body=await response.json();if(!response.ok){const error=new Error(body.message||'操作失败');error.status=response.status;throw error;}return body;
  }
  function invalidate(text){if(!desktopNotifications&&registered())saveVerification(state.user.id,false);verifiedUser=null;failure=desktopNotifications?'客户端通知发送失败。':text;gate();}
  function closeNotices(){for(const n of openNotices)n.close();openNotices.clear();}
  $('enable-notifications').onclick=async()=>{
   if(desktopNotifications||!registered()||verifying||!supported())return;
   const user=state.user.id,check=++version;verifying=true;verifiedUser=null;saveVerification(user,false);failure='';gate();
   try{
    if(Notification.permission!=='granted')await Notification.requestPermission();
    if(Notification.permission!=='granted')throw new Error('通知未开启，请在浏览器站点设置中允许通知。');
    await new Promise((resolve,reject)=>{
     const n=new Notification('A3 排队通知测试',{body:'桌面通知已显示，可返回主页加入队列。',tag:'a5-queue-notification-check'});openNotices.add(n);
     const timer=setTimeout(()=>{n.close();openNotices.delete(n);reject(new Error('未确认测试通知显示成功，请检查浏览器和系统通知设置后重试。'));},8000);
     n.onshow=()=>{clearTimeout(timer);setTimeout(()=>{n.close();openNotices.delete(n);},2000);resolve();};
     n.onerror=()=>{clearTimeout(timer);n.close();openNotices.delete(n);reject(new Error('测试通知发送失败，请开启浏览器和系统通知后重试。'));};
    });
    if(!stopped&&check===version&&registered()&&state.user.id===user){verifiedUser=user;saveVerification(user,true);}
   }catch(e){if(check===version)failure=e.message;}
   finally{if(check===version){verifying=false;gate();if(state)notify();}}
  };
  function date(value){return value?new Date(value*1000).toLocaleString(locale==='ru'?'ru-RU':'zh-CN',{timeZone:displayZone()}):'—';}
  function dateMinute(value){return value?new Intl.DateTimeFormat(locale==='ru'?'ru-RU':'zh-CN',{timeZone:displayZone(),year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).format(new Date(value*1000)):'—';}















  function taskAvoidCell(row){
   if(row.not_before)return element('td','—');
   const slots=[...new Set((row.avoid_slots||[]).filter(slot=>Number.isInteger(slot)&&slot>=0&&slot<48))].sort((a,b)=>a-b);
   if(!slots.length)return element('td','不避开');
   const ranges=[];
   for(const slot of slots){
    const last=ranges[ranges.length-1];
    if(last&&last[1]===slot)last[1]=slot+1;
    else ranges.push([slot,slot+1]);
   }
   const format=slot=>{const n=locale==='ru'?(slot+38)%48:slot;return pad(Math.floor(n/2))+':'+pad(n%2*30);};
   const cell=element('td','');cell.className='task-avoid';
   for(const [start,end] of ranges)cell.append(element('div',format(start)+'–'+format(end)));
   cell.append(element('small',row.avoid_full_duration?'整段任务避开':'只避开开始时间'));
   return cell;
  }
  function avoidSummary(){const count=[...initialAvoid].filter(slot=>availableAvoidSlots.has(slot)).length;$('avoid-toggle').textContent=locale==='ru'?'Исключено: '+count:'避开时段 · '+count+' 段';}
  function renderAvoidGrid(container,selected,editor=null){
   container.replaceChildren();const toolbar=element('div','');toolbar.className='avoid-toolbar';
   for(const [label,mode] of [['全选','all'],['全不选','none'],['避开饭点','meals'],['避开深夜','late']]){
    const button=element('button',label);button.type='button';
    if(mode==='meals')button.title='加上午休 12:00–14:00 和晚饭 17:30–19:00';
    if(mode==='late')button.title='加上 22:00–24:00';
    button.onclick=()=>{
     if(selected===initialAvoid)initialAvoidDirty=true;
     if(mode==='none')selected.clear();
     else for(const slot of mode==='meals'?mealAvoid:mode==='late'?lateAvoid:avoidSlots)selected.add(slot);
     renderAvoidGrid(container,selected,editor);expansion.update();
    };toolbar.append(button);
   }container.append(toolbar);
   const rangeLabel=element('label','避开范围'),range=element('select','');
   range.setAttribute('aria-label','避开范围');
   for(const [value,label] of [['start','只避开开始时间'],['whole','整段任务避开']]){
    const option=element('option',label);option.value=value;range.append(option);
   }
   range.value=(editor?editor.whole:initialWhole)?'whole':'start';
   range.onchange=()=>{if(editor)editor.whole=range.value==='whole';else{initialWhole=range.value==='whole';initialAvoidDirty=true;}};
   rangeLabel.append(range);container.append(rangeLabel);
   if(selected===initialAvoid){
    const saveDefault=element('button',savingInitialAvoid?'保存中…':'保存个人偏好');saveDefault.id='save-avoid-default';saveDefault.type='button';saveDefault.disabled=!registered()||savingInitialAvoid;saveDefault.title='按当前账号保存，不需要先提交预约';
    saveDefault.onclick=async()=>{
     if(!registered()||savingInitialAvoid)return;const account=state.user.id,slots=[...initialAvoid].sort((a,b)=>a-b),whole=initialWhole;savingInitialAvoid=true;renderAvoidGrid(container,selected);
     try{const result=await api('unified-avoid-default',{avoid_slots:slots,avoid_full_duration:whole,confirmed:true});if(!stopped&&registered()&&state.user.id===account){personalAvoid=[...result.default_avoid_slots];personalWhole=result.default_avoid_full_duration===true;avoidDefaultKey=JSON.stringify([personalAvoid,personalWhole]);state.default_avoid_slots=[...personalAvoid];state.default_avoid_full_duration=personalWhole;initialAvoidDirty=JSON.stringify([[...initialAvoid].sort((a,b)=>a-b),initialWhole])!==avoidDefaultKey;report(result.message);await refresh();}}
     catch(e){if(!stopped&&registered()&&state.user.id===account)report(e.message,true);}
     finally{savingInitialAvoid=false;if(!stopped)renderAvoidGrid($('avoid-form'),initialAvoid);}
    };toolbar.append(saveDefault);
   }
   container.append(element('small','北京时间 09:00–次日 02:00，每天重复。黄色为选中的避开时段。选择“整段任务避开”后，预约期间及延长时段都须避开所选时段。'));
   const grid=element('div','');grid.className='avoid-grid';
   for(const i of avoidSlots){const time=n=>String(Math.floor((locale==="ru"?(n+38)%48:n)/2)).padStart(2,'0')+':'+(n%2?'30':'00'),label=time(i)+'–'+time(i+1),b=element('button',label);b.type='button';b.className=selected.has(i)?'selected':'';b.setAttribute('aria-pressed',String(selected.has(i)));b.onclick=()=>{if(selected===initialAvoid)initialAvoidDirty=true;if(selected.has(i))selected.delete(i);else selected.add(i);b.classList.toggle('selected',selected.has(i));b.setAttribute('aria-pressed',String(selected.has(i)));avoidSummary();};grid.append(b);}container.append(grid);avoidSummary();
  }
  renderAvoidGrid($('avoid-form'),initialAvoid);
  $('avoid-toggle').onclick=()=>{$('avoid-form').classList.toggle('hidden');$('avoid-toggle').setAttribute('aria-expanded',String(!$('avoid-form').classList.contains('hidden')));expansion.update();};
  function mealStart(value){if(!value)return false;const zone=(state&&state.reservation_window&&state.reservation_window.timezone)||'Asia/Shanghai';const parts=new Intl.DateTimeFormat('en-GB',{timeZone:zone,hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date(value*1000));const h=Number(parts.find(p=>p.type==='hour').value),m=Number(parts.find(p=>p.type==='minute').value),minute=h*60+m;return (minute>=720&&minute<840)||(minute>=1050&&minute<1170);}
  function resourceFields(){
   const nodes=(state&&state.nodes)||[],signature=JSON.stringify(nodes),machine=$('machine'),cards=$('cards');
   if(signature!==machineNodes){const selected=machine.value;machine.replaceChildren();const auto=element('option','单机任意机器');auto.value='auto';machine.append(auto);for(const node of nodes){const option=element('option','单机 '+node.replace(/^A5-/,'') );option.value=node;machine.append(option);}const dual=element('option','双机');dual.value='dual';machine.append(dual);if([...machine.options].some(o=>o.value===selected))machine.value=selected;machineNodes=signature;}
   markLoans(machine);if(loanBlocks(machine.value))machine.value='auto';
   const capacity=state.cards_per_node||8,dual=machine.value==='dual',sizes=dual?[2,4,8,16,32].filter(n=>n<=2*capacity):Array.from({length:capacity},(_,i)=>i+1),selected=Number(cards.value);
   if([...cards.options].map(o=>Number(o.value)).join()!==sizes.join()){cards.replaceChildren();for(const count of sizes){const option=element('option',count+' 卡');option.value=String(count);cards.append(option);}if(sizes.includes(selected))cards.value=String(selected);}
   $('resource-hint').textContent=dual?'双机合计 '+cards.value+' 卡，每台 '+Number(cards.value)/2+' 卡；具体卡号按队列可用情况分配。':machine.value==='auto'?'自动选择可用单机，按队列分配机器和卡号。':'使用 '+machine.value+'，具体卡号按队列可用情况分配。';
  }
  function canEditResources(row){
   return state.user&&(!state.user.registered||state.reservation_allowed!==false)&&(row.mine||state.user.admin)&&['queued','ready'].includes(row.state)
      &&!row.night_takeover&&(!row.not_before||row.not_before>state.server_time);
  }
  function resourceEditor(row,editor){
   const form=element('form','');form.className='row queue-resource-editor';form.dataset.resourceFor=row.id;
   const machine=element('select',''),cards=element('select','');
   const machineLabel=element('label','机器选择'),cardLabel=element('label','卡数（合计）');
   machineLabel.append(machine);cardLabel.append(cards);
   const nodes=state.nodes,capacity=state.cards_per_node||8;
   for(const [value,label] of [['auto','单机任意机器'],...nodes.map(node=>[node,node]),['dual','双机']]){
    const option=element('option',label);option.value=value;machine.append(option);
   }
   markLoans(machine);   machine.value=editor.machine;
   const hours=element('select',''),minutes=element('select','');
   const hoursLabel=element('label','占用时长（小时）'),minutesLabel=element('label','分钟');
   hours.required=minutes.required=true;
   minutes.setAttribute('aria-label','占用时长（分钟）');
   const limit=row.not_before?(state.midnight_separation?540:780):Math.floor((state.normal_max_seconds||7200)/60);
   const maxMinutes=Math.max(limit,editor.originalMinutes),maxHours=Math.floor(maxMinutes/60);
   setOptions(hours,Array.from({length:maxHours+1},(_,h)=>[String(h),h+' 小时']),
              String(Math.floor(Number(editor.minutes)/60)),null);
   function updateMinutes(){
    const elapsed=Number(hours.value)*60;
    const options=Array.from({length:60},(_,minute)=>minute)
       .filter(minute=>elapsed+minute>0&&elapsed+minute<=maxMinutes);
    setOptions(minutes,options.map(minute=>[String(minute),minute+' 分钟']),
               String(Number(editor.minutes)%60),null);
    editor.minutes=String(elapsed+Number(minutes.value));
   }
   updateMinutes();
   hoursLabel.append(hours);minutesLabel.append(minutes);
   const save=element('button','保存预约');save.type='submit';
   const status=element('span',editor.error);status.className='error';status.setAttribute('role','status');
   function clearError(){editor.error='';status.textContent='';}
   function updateFields(reset=false){
    const count=editor.machine==='dual'?2:1;
    const values=count===2?[2,4,8,16,32].filter(n=>n<=2*capacity):Array.from({length:capacity},(_,i)=>i+1);
    if(!values.includes(editor.cards))editor.cards=values[0];
    if(reset){editor.resourcesChanged=true;clearError();}
    cards.replaceChildren();
    for(const size of values){const option=element('option',size+' 卡');option.value=String(size);cards.append(option);}
    cards.value=String(editor.cards);
    machine.disabled=hours.disabled=minutes.disabled=editor.saving;
    cards.disabled=!count||editor.saving;save.disabled=cards.disabled;
   }
   machine.onchange=()=>{editor.machine=machine.value;updateFields(true);};
   cards.onchange=()=>{editor.cards=Number(cards.value);editor.resourcesChanged=true;clearError();};
   hours.onchange=()=>{updateMinutes();clearError();};
   minutes.onchange=()=>{editor.minutes=String(Number(hours.value)*60+Number(minutes.value));clearError();};
   form.onsubmit=async event=>{
    event.preventDefault();
    if(save.disabled||editor.saving||!form.reportValidity())return;
    const data={job:row.id,offer_id:row.state==='ready'?row.offer_id:'',confirmed:true};
    if(editor.resourcesChanged){
     Object.assign(data,{cards_per_node:capacity,machine:editor.machine,cards:editor.cards});
    }
    const newMinutes=Number(hours.value)*60+Number(minutes.value);
    if(newMinutes!==editor.originalMinutes)data.requested_seconds=newMinutes*60;
    if(!editor.resourcesChanged&&!('requested_seconds' in data)){
     resourceEditors.delete(row.id);render();return;
    }
    editor.saving=true;updateFields();
    try{
     const result=await api('unified-resources',data);
     if(stopped||resourceEditors.get(row.id)!==editor)return;
     resourceEditors.delete(row.id);report(result.message);await refresh();
     if(!stopped)render();
    }catch(error){
     editor.error=error.message;status.textContent=editor.error;
    }finally{editor.saving=false;updateFields();}
   };
   form.append(machineLabel,cardLabel,hoursLabel,minutesLabel,save,status);updateFields();return form;
  }
  function loanBlocks(machine){
   if(!state||!machine||machine==='auto')return false;
   const now=state.server_time,end=state.reservation_window?.end||now+86400;
   return (state.unavailability_windows||[]).some(w=>(machine==='dual'||machine===w.node)&&w.start<=now&&w.end>=Math.max(end,now+86400));
  }
  function markLoans(select){
   for(const option of select.options){
    const blocked=loanBlocks(option.value);
    if(!option.dataset)continue;if(!option.dataset.base)option.dataset.base=option.textContent;
    option.textContent=option.dataset.base+(blocked?' · 外借中':'');
    option.disabled=blocked;
   }
  }

  function duration(seconds){const minutes=Math.round(seconds/60),hours=Math.floor(minutes/60),rest=minutes%60;return (hours?hours+' 小时':'')+(hours&&rest?' ':'')+(rest?rest+' 分钟':'')||'0 分钟';}
  function overtimeDuration(seconds){return seconds>0&&seconds<60?'不足 1 分钟':duration(Math.floor(Math.max(0,seconds)/60)*60);}
  function localDate(value){const d=new Date(value*1000);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');}
  let timestampZone='',timestampFormatter=null;const timestampCache=new Map();
  function zonedTimestamp(day,hour,minute){if(!day||hour===''||minute==='')return NaN;const zone=displayZone();if(zone!==timestampZone){timestampZone=zone;timestampFormatter=new Intl.DateTimeFormat('en-CA',{timeZone:zone,year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});timestampCache.clear();}const key=day+'T'+hour+':'+minute;if(timestampCache.has(key))return timestampCache.get(key);const utc=Date.parse(key+':00Z');let guess=utc;for(let i=0;i<2;i++){const parts=timestampFormatter.formatToParts(new Date(guess));const get=type=>parts.find(p=>p.type===type).value;guess=utc-(Date.UTC(+get('year'),+get('month')-1,+get('day'),+get('hour'),+get('minute'),+get('second'))-guess);}if(timestampCache.size>3000)timestampCache.clear();timestampCache.set(key,guess/1000);return guess/1000;}
  const pad=n=>String(n).padStart(2,'0');
  function selectedStart(){return zonedTimestamp($('start-date').value,$('start-hour').value,$('start-minute').value);}
  function setOptions(select,items,preferred,placeholder){const signature=JSON.stringify([items,placeholder]);if(select.dataset.options===signature){if(!select.value&&!placeholder&&items.length)select.value=items.some(item=>item[0]===preferred)?preferred:items[0][0];return;}const old=select.value;select.replaceChildren();if(placeholder){const option=element('option',placeholder);option.value='';select.append(option);}for(const [value,label] of items){const option=element('option',label);option.value=value;select.append(option);}const values=items.map(item=>item[0]);select.value=values.includes(old)?old:values.includes(preferred)?preferred:placeholder?'':values[0]||'';select.dataset.options=signature;}
  function updateDates(){if(!state||!state.reservation_window)return;const parts=new Intl.DateTimeFormat('en-CA',{timeZone:displayZone(),year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date(state.server_time*1000)),get=k=>parts.find(p=>p.type===k).value,today=get('year')+'-'+get('month')+'-'+get('day'),tomorrow=new Date(Date.parse(today+'T00:00:00Z')+86400000).toISOString().slice(0,10),days=[today,tomorrow];const w=state.reservation_window,available=days.map((day,i)=>[day,(i?translateUi('明天'):translateUi('今天'))+'（'+day+'）']).filter(([day])=>!state.midnight_separation||Array.from({length:288},(_,n)=>zonedTimestamp(day,pad(Math.floor(n/12)),pad((n%12)*5))).some(value=>value>state.server_time&&(w.night_windows||[]).some(range=>value>=range.start&&value<range.end)));setOptions($('start-date'),available,available[0]?.[0],null);}
  let lastStartChoice=null,startExpired=false;
  function updateNightOptions(){
   const w=state&&state.reservation_window;if(!w)return;const day=$('start-date').value,valid={},previousHour=$('start-hour').value,previousMinute=$('start-minute').value;
   for(let hour=0;hour<24;hour++)for(let minute=0;minute<60;minute+=5){const value=zonedTimestamp(day,pad(hour),pad(minute));if(value>state.server_time&&(w.night_windows||[]).some(range=>value>=range.start&&value<range.end))(valid[pad(hour)]||=([])).push(pad(minute));}
   const hours=Object.keys(valid);setOptions($('start-hour'),hours.map(h=>[h,h+translateUi(' 点')]),'',translateUi('选择小时'));let selectedHour=$('start-hour').value;
   const changed=!!lastStartChoice&&(day!==lastStartChoice.day||previousHour!==lastStartChoice.hour);
   if(changed){startExpired=false;$('start-minute').value='';}
   else if(lastStartChoice&&lastStartChoice.hour&&(selectedHour!==previousHour||!(valid[selectedHour]||[]).includes(previousMinute))){$('start-hour').value='';selectedHour='';startExpired=true;}
   const minutes=selectedHour?(valid[selectedHour]||[]):['00'];setOptions($('start-minute'),minutes.map(m=>[m,m+translateUi(' 分')]),'00',null);lastStartChoice={day,hour:selectedHour};
  }
















  const defaultBackfillMinimum=50*60;
  let backfillMinimum=defaultBackfillMinimum;
  function timeLimits(){
   updateDates();const night=$('kind').value==='night',window=state&&state.reservation_window;
   $('avoid-area').classList.toggle('hidden',!state||!state.strict_nights||night);
   $('avoid-panel-area').classList.toggle('hidden',!state||!state.strict_nights||night);
   $('urgent-option').classList.toggle('hidden',!state||!state.can_urgent||night);if(!state||!state.can_urgent||night)$('urgent').checked=false;
   for(const part of ['date','hour','minute']){const el=$('start-'+part);$('start-'+part+'-label').classList.toggle('hidden',!night);el.required=night;el.disabled=!night;}
   const maxSeconds=night?(state&&state.midnight_separation?9:13)*3600:(state&&state.normal_max_seconds)||7200,maxHours=Math.floor(maxSeconds/3600);setOptions($('hours'),Array.from({length:maxHours+1},(_,h)=>[String(h),h+' 小时']),'1',null);
   const hours=Number($('hours').value),minuteValues=Array.from({length:12},(_,i)=>i*5).filter(m=>(hours!==0||m>0)&&hours*3600+m*60<=maxSeconds);
   setOptions($('minutes'),minuteValues.map(m=>[String(m),m+' 分钟']),hours?'0':'30',null);
   if(night)updateNightOptions();const start=night?selectedStart():state&&state.server_time,seconds=hours*3600+Number($('minutes').value)*60;
   const backfillAvailable=!!state&&state.strict_nights&&!night,backfillSelect=$('backfill-min');
   $('backfill-option').classList.toggle('hidden',!backfillAvailable);
   $('backfill-min-label').classList.toggle('hidden',!backfillAvailable||!$('backfill-enabled').checked);
   const backfillItems=Array.from({length:Math.max(0,Math.floor(seconds/300))},(_,i)=>[String((i+1)*300),((i+1)*5)+' 分钟']);
   const backfillValue=String(Math.min(backfillMinimum,seconds));
   setOptions(backfillSelect,backfillItems,backfillValue,null);
   if(backfillItems.length&&backfillSelect.value!==backfillValue)backfillSelect.value=backfillValue;
   let error=!Number.isInteger(seconds)||seconds<300?'预计时长至少 5 分钟':seconds>maxSeconds?(night?'夜间任务最长 '+duration(maxSeconds):'普通任务最长 '+duration(maxSeconds)):'';
   if(!error&&!night&&window&&Number.isFinite(start)&&start+seconds>window.end&&!(state&&state.midnight_separation))error='预计结束时间不能超过次日上午 9 点';
   $('minutes').setCustomValidity(error);
   const selected=night&&window&&Number.isFinite(start)?(window.night_windows||[]).find(w=>start>=w.start&&start<w.end):null;
   $('start-date').setCustomValidity(night&&Number.isFinite(start)&&!selected?(state&&state.midnight_separation?'夜间任务开始时间须在 02:00 至 09:00 前':'夜间任务开始时间须在晚上 20:00 至次日 09:00 前'):'');
   if(window){$('reservation-window').textContent=night?(startExpired?'所选开始时间已过，请重新选择。':$('start-hour').options.length===1?'当前日期没有可选的开始时间，请选择其他日期。':'')+'夜间任务开始时间为 20:00 至次日 09:00 前，最长 13 小时；分钟按 5 分钟选择；后来的预约需避开已有排程。'+(selected&&start+seconds>selected.end?(state.night_carryover_cutoff_hour?(start+seconds>selected.end+(state.night_carryover_cutoff_hour-9)*3600?'超过次日北京时间 09:30 的部分将自动截短。':'可延续到次日，最晚北京时间 09:30 结束登记。'):'预计结束时间超出次日 9 点，仍可预约。'):''):'普通任务预计结束时间不晚于 '+date(window.end)+'。';}
   if(state&&state.strict_nights){
    if(night){$('resource-hint').textContent=state.normal_priority?'机器和卡号固定；普通任务优先，夜间开始时间可能顺延。':'开始前可修改预约资源。修改后重新核对卡位与时段。';}
    else $('reservation-window').textContent=state.normal_priority?'普通任务须在午夜 0 点前开始，超过凌晨 1 点的时长会自动截短。':'普通任务须在凌晨 1 点前开始，时长超过凌晨 2 点的部分会自动截短。';
   }
   if(state&&state.midnight_separation)$('reservation-window').textContent=locale==='ru'?(night?'Ночная бронь: начало 21:00–04:00 по Москве; окончание не позднее 04:00.':'Обычная бронь не начинается с 21:00 до 04:00 по Москве; время обрезается в 21:00.'):(night?'夜间预约可提前提交，北京时间 02:00–09:00 前开始；最长 9 小时，超过 09:00 自动截短。'+(selected&&start+seconds>selected.end?'本次预计截短至 09:00。':''):'普通预约北京时间 02:00–09:00 不开始，跨 02:00 的时长自动截短。');
  }

  function resource(allocation){return Object.entries(allocation||{}).map(([node,cards])=>node+'：'+cards.join('、')).join('；')||'待分配';}
  function notifyAlerts(){
   const alerts=state.alerts||[],live=new Set(alerts.map(a=>a.id));for(const id of alertSeen)if(!live.has(id))alertSeen.delete(id);
   const jobs=new Set(state.tasks.map(row=>row.id));for(const id of overdueNotices.keys())if(!jobs.has(id))overdueNotices.delete(id);
   if(!registered()||permission()!=='granted'||failure)return;
   for(const alert of alerts){const repeating=!!(alert.job&&alert.repeat_seconds),previous=repeating&&overdueNotices.get(alert.job),noticeUser=state.user.id,escalated=!!(previous&&previous.kind==='overdue-nonblocking'&&['overdue','overdue-joint','overdue-dependent'].includes(alert.kind));if(repeating){if(previous&&state.server_time-previous.at<alert.repeat_seconds&&!escalated)continue;}else if(alertSeen.has(alert.id))continue;try{const n=new Notification(escalated?(alert.kind==='overdue-joint'?'A3 超时任务共同阻塞':alert.kind==='overdue-dependent'?'A3 超时任务阻塞后续预约':'A3 超时任务已转为瓶颈'):alert.kind==='unregistered'?'A3 插队提醒':alert.kind==='over-allocation'?'A3 预约资源占用提醒':alert.kind==='reset'?'A3 预约清空通知':alert.kind==='night-rescheduled'?'A3 夜间预约顺延提醒':alert.kind==='extended-next'?'A3 排队延长提醒':alert.kind==='overtime-release'?'A3 预约登记已释放':alert.kind==='missed-cancel'?'A3 预约已自动取消':'A3 使用超时提醒',{body:escalated?(alert.kind==='overdue-joint'?'你的超时预约与其他超时任务共同影响后续预约，请尽快处理。':alert.kind==='overdue-dependent'?'你的超时预约占用后续预约所需资源，请尽快处理。':'你的超时预约已由非瓶颈转为瓶颈，正在阻挡后续预约，请尽快处理。'):alert.message,tag:'a5-alert:'+alert.id});if(repeating)overdueNotices.set(alert.job,{at:state.server_time,kind:alert.kind});else alertSeen.add(alert.id);openNotices.add(n);n.onerror=()=>{if(repeating)overdueNotices.delete(alert.job);else alertSeen.delete(alert.id);if(registered()&&state.user.id===noticeUser)invalidate('通知发送失败，请重新验证桌面通知。');};n.onclose=()=>openNotices.delete(n);n.onclick=()=>{window.focus();host.scrollIntoView({block:'center'});n.close();};}catch(e){invalidate('通知发送失败，请重新验证桌面通知。');break;}}
  }
  function notify(){
   if(desktopNotifications&&window.__resourcePoolNotificationsV1===true)return;
   notifyAlerts();
   if(!ready()||permission()!=='granted')return;
   const live=new Set(state.tasks.map(row=>row.id));for(const id of delivered.keys())if(!live.has(id))delivered.delete(id);for(const id of bottleneckStates.keys())if(!live.has(id))bottleneckStates.delete(id);
   for(const row of state.tasks){
    if(!row.mine&&!row.collaborator)continue;
    let event='',title='',body='';
    const seen=delivered.get(row.id)||new Set();
    if(row.state==='active'&&row.activated&&row.requested_seconds){const remaining=row.activated+row.requested_seconds-state.server_time,previous=bottleneckStates.get(row.id);if(row.bottleneck&&previous===false){if(remaining<=600)seen.add('bottleneck-ending:10');if(remaining<=300)seen.add('bottleneck-ending:5');delivered.set(row.id,seen);}bottleneckStates.set(row.id,!!row.bottleneck);}
    if(row.missed_claims&&!seen.has('deferred:'+row.missed_claims)){event='deferred:'+row.missed_claims;title='A3 预约已重新排程';body='超过 10 分钟未开始，预约已重新排程。'+(state.missed_claim_limit?'累计 '+state.missed_claim_limit+' 次未开始将自动取消。':'')+'请查看新的排队状态。';}
    else if(row.state==='ready'&&row.can_claim){const remaining=Math.max(0,row.claim_before-state.server_time),elapsed=Math.max(0,state.server_time-(row.ready_since||state.server_time));const phase=remaining<=60?'last-minute':Math.floor(elapsed/60);event='ready:'+(row.offer_id||row.ready_since||row.claim_before)+':'+phase;title=phase===0?'A3 资源已分配':'A3 提醒：请及时开始使用';body=resource(row.allocations)+'，剩余 '+Math.ceil(remaining/60)+' 分钟内开始。'+(row.backfill_planned?'短时插空当前最多可用 '+Math.floor((row.effective_requested_seconds||0)/60)+' 分钟，请按时自行停止任务。':'')+(state.missed_claim_limit?'累计 '+state.missed_claim_limit+' 次分配后 10 分钟未开始将取消预约。':'超时未开始预约会让位给其阻挡的首个后续任务。')+(state.overtime_control?'登记释放不会停止实际进程，请先查看卡使用情况。':'');}
    else if(row.state==='active'&&row.activated&&row.requested_seconds){const remaining=row.activated+row.requested_seconds-state.server_time,elapsed=state.server_time-row.activated,started='started:'+row.activated;if(elapsed>=0&&elapsed<30&&!seen.has(started)){event=started;title='A3 已开始使用';body=resource(row.allocations)+'。'+(row.bottleneck?'当前是瓶颈任务，预计结束时间会影响等待中的预约，请按时释放。':'请留意预计结束时间。');}else if(remaining<=0){if(!state.alerts){event='overdue';title='A3 预约已到预计结束时间';body='请自行停止服务，并在主页结束登记。';}}else if(row.backfill_planned&&remaining<=300&&row.requested_seconds>300){event='backfill-ending:5';title='A3 插空任务即将结束';body='请在剩余 '+Math.ceil(remaining/60)+' 分钟内自行停止任务并结束登记，以免影响前序预约。';}else if(!row.not_before&&row.bottleneck&&remaining<=300&&row.requested_seconds>300){event='bottleneck-ending:5';title='A3 瓶颈任务即将到期';body='预计剩余 '+Math.ceil(remaining/60)+' 分钟；预计结束时间会影响等待中的预约。';}else if(!row.not_before&&row.bottleneck&&remaining>300&&remaining<=600&&row.requested_seconds>600){event='bottleneck-ending:10';title='A3 瓶颈任务即将到期';body='预计剩余 '+Math.ceil(remaining/60)+' 分钟；预计结束时间会影响等待中的预约。';}}
    if(!event||(delivered.get(row.id)||new Set()).has(event))continue;
    try{const noticeUser=state.user.id,n=new Notification(title,{body,tag:'a5-queue:'+row.id+':'+event});openNotices.add(n);const seen=delivered.get(row.id)||new Set();seen.add(event);delivered.set(row.id,seen);n.onerror=()=>{seen.delete(event);if(registered()&&state.user.id===noticeUser)invalidate('桌面通知发送失败，请重新验证通知后再提交预约。');};n.onclose=()=>openNotices.delete(n);n.onclick=()=>{window.focus();host.scrollIntoView({block:'center'});n.close();};}catch(e){invalidate('桌面通知发送失败，请重新开启并验证。');break;}
   }
  }
  function unreservedCardForecast(state,node,card){
   const now=state.server_time,buffer=state.reservation_buffer_seconds??600;
   const queued=state.tasks.filter(row=>row.state==='queued');
   const starts=queued.filter(row=>Number.isFinite(row.estimated_start)&&row.planned_allocations?.[node]?.includes(card)).map(row=>row.estimated_start);
   starts.push(...(state.unavailability_windows||[]).filter(window=>window.node===node&&window.start>now).map(window=>window.start));
   if(starts.length){
    const until=Math.min(...starts)-buffer;
    return until<=now?'开始缓冲中':'预约空档 '+overtimeDuration(until-now);
   }
   const unknown=queued.some(row=>{
    if(row.estimated_start!=null||row.window_expired)return false;
    if(row.not_before&&Object.keys(row.allocations||{}).length)return row.allocations[node]?.includes(card);
    return !row.fixed_node||row.fixed_node===node;
   });
   return unknown?'预约空档待确认':'暂无后续预约';
  }
  function allocationLabel(cards){
   if(cards.length===(state.cards_per_node||8))return '整机';
   const ids=[...cards].sort((a,b)=>a-b),parts=[];
   for(let i=0;i<ids.length;i++){
    const start=ids[i];
    while(i+1<ids.length&&ids[i+1]===ids[i]+1)i++;
    parts.push(ids[i]===start?String(start):start+'-'+ids[i]);
   }
   return parts.join('、')+(parts.length<ids.length&&locale!=='ru'?'卡':'');
  }
  function renderCards(){
   const grid=$('card-grid');grid.replaceChildren();const capacity=state.cards_per_node||8;$('card-capacity-hint').textContent='每台 '+capacity+' 个卡位（0–'+(capacity-1)+'），双机合计 '+2*capacity+' 卡。预约与 NPU 进程状态分开显示。';
   const labels={unavailable:['uncertain','外借中','暂停预约'],reserved_user:['reserved-user','已预约','预约人使用'],reserved_other:['reserved-other','已预约','其他人使用'],reserved_mixed:['reserved-mixed','已预约','预约人及其他人使用'],reserved_empty:['reserved-empty','已预约','未检出进程'],reserved_unverified:['uncertain','已预约','使用人待核实'],reserved_unknown:['uncertain','已预约','使用情况待核实'],unreserved_used:['unreserved-used','未预约','检测到进程'],unreserved_empty:['unreserved-empty','未预约','未检出进程'],unreserved_unknown:['uncertain','未预约','使用情况待核实'],reservation_conflict:['uncertain','预约冲突','待核实']};
   for(const node of state.nodes||[]){const line=element('div','');line.className='card-node';line.append(element('strong',node));const list=element('div','');list.className='card-list';
    for(let card=0;card<capacity;card++){const tile=element('div','');tile.className='card-tile';tile.append(element('strong',card+' 号卡'));const occupied=state.tasks.find(row=>['ready','active'].includes(row.state)&&((row.allocations||{})[node]||[]).includes(card));
     const reported=((state.card_usage||{})[node]||[])[card],status=Object.prototype.hasOwnProperty.call(labels,reported)?reported:(occupied?'reserved_unknown':'unreserved_unknown'),[color,reservation,observation]=labels[status];tile.classList.add(color);
     const reservationText=element('span',occupied&&occupied.state==='ready'&&reservation==='已预约'?'已分配':reservation),observedText=element('span',observation);reservationText.className='card-reservation';observedText.className='card-observation';tile.append(reservationText,observedText);
     if(status==='reserved_user')tile.title='检测到预约申请人或已登记共同使用人的 NPU 进程';else if(status==='reserved_other'||status==='reserved_mixed')tile.title='检测到不属于此卡预约人或共同使用人的 NPU 进程，请核对进程归属';else if(status.includes('unknown')||status==='reserved_unverified'||status==='reservation_conflict')tile.title='采集、卡号或进程归属不完整，无法确认该卡的完整使用情况';
     if(status==='unreserved_empty'){
      const hint=element('span',unreservedCardForecast(state,node,card));
      hint.className='card-forecast';tile.append(hint);
     }list.append(tile);}line.append(list);grid.append(line);}
  }
  function extensionExhausted(row){return !row.urgent&&!!(row.extension_count||row.extension_at||row.extension_minutes);}
  function render(){
   if(composingAllowed)return;
   $('account-status').textContent=state.user?'已登录：'+(state.user.employee||'')+' '+state.user.name:'未登录';
   $('account-form').classList.toggle('hidden',registered());$('logout').classList.toggle('hidden',!registered());gate();notify();resourceFields();timeLimits();renderCards();
   if(state.strict_nights)$('queue-rules').textContent='普通任务单次申请最长 '+duration(state.normal_max_seconds||7200)+'。'+(state.normal_priority?'普通任务须在午夜 0 点前开始，最晚凌晨 1 点自动结束登记，无需手动操作；超时最多宽限 10 分钟。普通任务优先，未开始的夜间预约可能顺延，机器和卡位保持不变；已进入接管或运行的夜间任务不会被新普通任务中断。仅在新夜间预约开始接管时清理其预约卡位上的非预约容器；预约结束只释放登记，容器继续运行。':'普通任务须在凌晨 1 点前开始，时长超过凌晨 2 点的部分会自动截短。'+(state.overtime_control?'普通任务超时后有 10 分钟可延长，未延长则自动释放登记，容器和任务不会被停止。':'')+'夜间预约提交后机器、卡位和时段固定；仅在新预约开始接管时停止占用预约卡的非预约容器；预约结束只释放登记，容器继续运行。异常时资源接管待核实。');
   if(state.midnight_separation)$('queue-rules').textContent=locale==='ru'?'Обычная бронь до 2 часов, прерывается в 21:00 по Москве; с 21:00 до 04:00 обычные брони ждут. Ночная бронь: 21:00–04:00, окончание не позднее 04:00. Передача ожидает освобождения ресурсов.':'普通预约最长 2 小时，跨北京时间 02:00 自动截短；02:00–09:00 不开始普通预约。夜间预约从 02:00 开始，最晚 09:00 结束，机器和卡位固定。夜间交接等待使用人释放资源。';
   if(state.strict_nights)$('queue-rules').textContent+=' 勾选“愿意缩短本任务”后，当前序任务暂不能开始时，系统可在不低于最短使用时长的前提下，让本任务提前使用空档。请按时自行停止任务，不能延长影响前序预约。';
   if(state.missed_claim_limit)$('queue-rules').textContent+=' 到号后 10 分钟未登记开始会顺延，并优先让位给同队列中等待相同资源的其他用户。累计 '+state.missed_claim_limit+' 次未开始时自动取消预约。';
   if(state.strict_nights&&!state.midnight_separation&&state.night_carryover_cutoff_hour!=null){const cutoff=state.night_carryover_cutoff_hour,h=String(Math.floor(cutoff)).padStart(2,'0'),m=String(Math.round(cutoff*60)%60).padStart(2,'0');$('queue-rules').textContent+=' 夜间任务延续至次日时，最晚 '+h+':'+m+' 结束登记，容器继续运行。';}
   const loans=(state.node_unavailability||[]).filter(w=>w.from_date!==w.through_date||(state.unavailability_windows||[]).some(item=>item.node===w.node&&item.reason===w.reason));let loanNotice=$('node-unavailability');
   if(!loanNotice){loanNotice=element('p','');loanNotice.id='node-unavailability';loanNotice.className='warning';$('resource-hint').before(loanNotice);}
   loanNotice.textContent=loans.map(w=>w.continuous?
      w.node+' · '+w.reason+'（北京时间 '+w.from_date+' '+w.start+' 至 '+w.through_date+' 24:00）。外借期间暂停分配该节点，单机自动分配将使用其他可用节点。':
      w.node+' 自 '+w.from_date+' 起每天 '+w.start+'–'+w.end+'（'+w.timezone+'）'+w.reason+'，'+(w.through_date?'截至 '+w.through_date:'持续至通知取消')+'。涉及该机器的夜间预约最晚 '+w.start+' 结束登记，请提前停止实际任务。').join(' ');
   loanNotice.classList.toggle('hidden',!loans.length);
   const alerts=$('queue-alerts');alerts.replaceChildren();for(const alert of state.alerts||[]){if(alert.kind==='unregistered')continue;const p=element('p',translateAlert(alert).message);p.className=alert.kind==='reset'?'good':alert.kind==='overdue-nonblocking'?'warning':'error';alerts.append(p);}for(const text of state.process_monitor_errors||[])alerts.append(element('p',translateMonitorError(text)));alerts.classList.toggle('hidden',!alerts.children.length);
   if(state.overtime_control)$('queue-rules').textContent+=' 普通预约最多延长一次，紧急任务不限制延长次数；每次可选 10、20 或 30 分钟，申请失败不占用次数。';
   if(state.normal_reservation_limit)$('queue-rules').textContent+=' 每人最多保留 '+state.normal_reservation_limit+' 条未结束普通预约（含排队、待开始和使用中）。';
   const body=$('tasks'),active=root.activeElement,focusJob=active&&active.dataset.allowedFor,selection=focusJob?[active.selectionStart,active.selectionEnd]:null;
   for(const id of resourceEditors.keys())if(!state.tasks.some(row=>row.id===id&&canEditResources(row)))resourceEditors.delete(id);
   const resourceForm=active&&active.closest('form[data-resource-for]');
   if(resourceForm&&resourceEditors.has(resourceForm.dataset.resourceFor)){expansion.update();return;}
   const editingBackfill=active&&active.dataset.backfillFor,backfillRow=editingBackfill&&state.tasks.find(row=>row.id===editingBackfill);
   if(backfillRow&&state.strict_nights&&!backfillRow.not_before&&['queued','ready'].includes(backfillRow.state)&&state.user&&(backfillRow.mine||state.user.admin)&&backfillEditors.has(editingBackfill)&&backfillRow.requested_seconds===Number(active.dataset.backfillDuration)){expansion.update();return;}
   const extendingJob=active&&active.dataset.extendFor,editingRow=extendingJob&&state.tasks.find(row=>row.id===extendingJob);
   if(editingRow&&state.overtime_control&&!editingRow.not_before&&editingRow.state==='active'&&editingRow.overdue&&editingRow.overdue_seconds<600&&!extensionExhausted(editingRow)&&state.user&&(editingRow.mine||editingRow.collaborator||state.user.admin)){expansion.update();return;}
   body.replaceChildren();
   const visible=state.tasks.filter(row=>['queued','ready','active'].includes(row.state)),groupPositions=new Map(),counts=[0,0];
   for(const row of visible)if(row.state==='queued'||row.state==='ready'){const group=Number(!!row.not_before);groupPositions.set(row.id,++counts[group]);}
   for(const night of [false,true]){
    const group=element('tr',''),heading=element('td',night?'夜间任务':'普通任务');group.className='queue-group'+(night?' night':'');heading.colSpan=10;heading.append(element('small',state.strict_nights&&night?(state.normal_priority?'卡位固定；未开始的夜间任务可能顺延':'已确认的机器、卡位和时段固定'):'顺位按类型分别显示，实际分配以排程为准'));group.append(heading);body.append(group);
    const rows=visible.filter(row=>!!row.not_before===night).sort((a,b)=>Number(b.state==='active')-Number(a.state==='active'));
    if(!rows.length){const empty=element('tr',''),cell=element('td',night?'暂无夜间任务':'暂无普通任务');empty.className='queue-empty';cell.colSpan=10;empty.append(cell);body.append(empty);}
    for(const row of rows){
    const normalStartUnknown=!night&&row.state==='queued'&&!row.window_expired&&row.estimated_start==null&&!row.normal_start_after_two;
    const tr=document.createElement('tr');tr.dataset.job=row.id;if(night)tr.className='night-task';
    const status=element('td',row.overdue&&night&&state.strict_nights?'夜间预约已到期 · 正在释放登记':row.overdue?'使用中 · 已超时 '+Math.max(1,Math.ceil(row.overdue_seconds/60))+' 分钟 · '+(row.overdue_bottleneck?'阻塞后续预约':row.overdue_joint_blocker?'与其他超时任务共同阻塞':row.overdue_pending_blocker?'阻塞后续预约（尚有其他占用）':'当前非瓶颈'):row.state==='active'&&row.bottleneck?'使用中 · 瓶颈任务':({queued:row.night_unconfirmed?'旧预约冲突 · 待处理':row.night_schedule_blocked?'资源释放待确认':row.night_fixed?(state.server_time>=row.not_before?'已预约 · 接管中':'已预约'):'等待中 · 组内第 '+groupPositions.get(row.id)+' 位',ready:'已分配，待开始',active:'使用中'})[row.state]);if(night){const badge=element('span','夜间');badge.className='night-badge';status.prepend(badge);}if(row.overdue)status.className=row.overdue_bottleneck||row.overdue_joint_blocker||row.overdue_pending_blocker?'error':'warning';else if(row.state==='active'&&row.bottleneck)status.className='bottleneck';if(row.mine&&(normalStartUnknown||row.normal_start_after_two)){status.classList.add('standby-status');status.append(document.createElement('br'),element('strong',normalStartUnknown?'预计开始时间暂无法确定，候补中':row.normal_start_after_midnight?'预计无法在午夜 0 点前开始，候补中':row.normal_start_after_one?'预计无法在凌晨 1 点前开始，候补中':'预计无法在凌晨 2 点前开始，候补中'));status.append(document.createElement('br'),element('span','资源提前释放时可替补；可考虑申请夜间任务，并自行设置自己的 agent 定时拉起任务。'));}
    if(state.overtime_control&&row.state==='ready'){const warnings=[];for(const [node,cards] of Object.entries(row.allocations||{}))for(const card of cards){const value=((state.card_usage||{})[node]||[])[card];if(['reserved_other','reserved_mixed'].includes(value))warnings.push(card);}if(warnings.length){status.append(document.createElement('br'),element('small','⚠ 预约卡仍检测到其他人的进程，请先核实实际使用情况'));}}
    if(row.urgent){const badge=element('span','紧急');badge.className='urgent-badge';status.prepend(badge);}
    if(row.night_end_requested)status.append(document.createElement('br'),element('small','正在结束登记'));
    if(row.night_reclaimed)status.append(document.createElement('br'),element('small','夜间接管已回收部分卡位'));
    if(state.overtime_control&&(row.extension_total_minutes||row.extension_minutes)){const total=row.extension_total_minutes??row.extension_minutes;status.append(document.createElement('br'),element('small',row.extension_total_complete===0?'累计延长至少 '+total+' 分钟（历史记录不完整）':'累计延长 '+total+' 分钟'));}
    if(state.overtime_control&&!night&&extensionExhausted(row))status.append(document.createElement('br'),element('small','延长次数已用完（最多 1 次）'));
    if(state.overtime_control&&!night&&row.overdue&&row.overdue_seconds<600)status.append(document.createElement('br'),element('small','超时处理剩余 '+Math.ceil(Math.max(0,(row.overtime_release_at||state.server_time+600-row.overdue_seconds)-state.server_time)/60)+' 分钟'));
    if(row.state==='active'&&!row.bottleneck&&!row.overdue_joint_blocker&&!row.overdue_pending_blocker){const remaining=row.overtime_remaining_seconds,info=element('small',typeof remaining==='number'&&Number.isFinite(remaining)?'预计还可超时 '+overtimeDuration(remaining):'可超时余量待确认');info.title='按争用同一批等待资源的任务预计结束时间计算，不含确认缓冲；实际结束时间可能变化。';status.append(document.createElement('br'),info);}
    const people=element('td',row.employee+' / '+row.name);for(const person of row.allowed_people||[]){people.append(document.createElement('br'),element('small','共同：'+person.employee+(person.name?' / '+person.name:'')));}
    tr.append(status,people,element('td',row.dual?'双机共 '+(row.total_cards||row.cards*2)+' 卡（各 '+row.cards+' 卡）':(row.fixed_node||'单机')+' · '+row.cards+' 卡'));
    const allocation=element('td','');const allocations=Object.entries(row.allocations||{}),predicted=row.state==='queued'&&row.estimated_start!=null?Object.entries(row.planned_allocations||{}):[];if(allocations.length||predicted.length){const display=allocations.length?allocations:predicted;for(const [node,cards] of display){if(allocation.childNodes.length)allocation.append(document.createElement('br'));allocation.append(document.createTextNode((!allocations.length?'预计 ':'')+node+'：'+allocationLabel(cards)));}}else if(row.state==='queued'&&(row.dual||row.fixed_node)){allocation.textContent=row.dual?'指定双机（待分配）':'指定 '+row.fixed_node+'（待分配）';}else allocation.textContent='待分配';if(row.claim_before&&row.state==='ready'){const remaining=Math.max(0,Math.ceil(row.claim_before-state.server_time));allocation.append(document.createElement('br'),element('small','请在 '+Math.floor(remaining/60)+'分'+remaining%60+'秒内开始'));}if(row.missed_claims)allocation.append(document.createElement('br'),element('small','超时顺延 '+row.missed_claims+' 次'));tr.append(allocation);
    tr.append(element('td',dateMinute(row.created)));
    const start=row.activated?dateMinute(row.activated):row.window_expired?'时段已过，请取消后重新预约':row.state==='ready'?'可立即开始':row.estimated_start?(row.night_fixed&&!state.normal_priority?'预约 ':'预计 ')+dateMinute(row.estimated_start):row.mine&&row.normal_start_after_two?(row.normal_start_after_midnight?'候补：午夜 0 点前未排到':row.normal_start_after_one?'候补：凌晨 1 点前未排到':'候补：凌晨 2 点前未排到'):'预计时间待确认';const end=element('td',row.activated&&row.requested_seconds?dateMinute(row.activated+row.requested_seconds):row.state==='ready'?dateMinute(state.server_time+(row.effective_requested_seconds??row.requested_seconds)):row.estimated_start?dateMinute(row.estimated_start+(row.effective_requested_seconds??row.requested_seconds)):'—');if(row.night_end_overdue)end.append(document.createElement('br'),element('strong',state.night_carryover_cutoff_hour?'延续至次日，最晚北京时间 09:30 结束登记':'结束时间超出次日 9 点'));const length=element('td',duration(row.effective_requested_seconds??row.requested_seconds));if(row.backfill_planned)length.append(document.createElement('br'),element('small','短时插空'));else if(row.effective_requested_seconds<row.requested_seconds)length.append(document.createElement('br'),element('small','按截止时间截短'));const startCell=element('td',start),startValue=row.activated||(row.state==='ready'?state.server_time:row.estimated_start);if(night&&state.normal_priority&&row.night_requested_start&&row.not_before>row.night_requested_start){startCell.append(document.createElement('br'),element('small','原预约 '+dateMinute(row.night_requested_start)));}if(!night&&mealStart(startValue)){const mark=element('small','🍴 饭点开始');mark.className='meal-start';startCell.append(document.createElement('br'),mark);}tr.append(startCell,length,end,taskAvoidCell(row));
    const actions=element('td','');function button(label,action){const b=element('button',label);b.onclick=async()=>{if(action==='claim'&&row.backfill_planned&&!window.confirm('这是短时插空，当前最多使用约 '+Math.floor((row.effective_requested_seconds||0)/60)+' 分钟；确认后可用时长会继续减少。请按时自行停止任务，确认开始？'))return;if((action==='finish'||action==='cancel')&&!window.confirm(action==='finish'?(state.strict_nights&&row.not_before?'结束夜间预约只释放登记，不停止容器，确认结束？':'确认已自行停止服务并释放这些卡，结束登记？'):label+'？'))return;b.disabled=true;try{report((await api('unified-action',{job:row.id,action,offer_id:row.offer_id,confirmed:true})).message);await refresh();}catch(e){report(e.message,true);}finally{b.disabled=false;}};actions.append(b);}
    if(state.user&&(row.mine||row.collaborator||state.user.admin)){if(row.state==='ready')button('开始使用','claim');if((row.mine||state.user.admin)&&(row.state==='queued'||row.state==='ready')){button('取消预约','cancel');if(state.normal_priority&&night&&row.night_takeover){actions.lastElementChild.disabled=true;actions.lastElementChild.title='夜间资源接管中，请待开始后结束登记';}}if(row.state==='active'&&!row.night_end_requested&&(!row.not_before||row.morning_carryover||!state.night_auto_finish_enabled))button('结束登记','finish');}tr.append(actions);body.append(tr);
    if(canEditResources(row)){
     const editor=resourceEditors.get(row.id),edit=element('button',editor?'收起编辑':'修改预约');
     edit.type='button';edit.className='secondary';edit.disabled=!!editor?.saving;
     edit.onclick=()=>{
      if(editor)resourceEditors.delete(row.id);
      else{const minutes=Math.ceil(row.requested_seconds/60);
       resourceEditors.set(row.id,{machine:row.dual?'dual':row.fixed_node||'auto',cards:row.total_cards||row.cards,
         resourcesChanged:false,minutes:String(minutes),originalMinutes:minutes,saving:false,error:''});}
      render();
     };
     actions.append(edit);
     if(editor){const editRow=element('tr',''),cell=element('td','');cell.colSpan=10;
      cell.append(resourceEditor(row,editor));editRow.append(cell);body.append(editRow);}
    }
    if(state.overtime_control&&!night&&!extensionExhausted(row)&&row.state==='active'&&row.overdue&&row.overdue_seconds<600&&state.user&&(row.mine||row.collaborator||state.user.admin)){
     const select=element('select','');select.dataset.extendFor=row.id;select.setAttribute('aria-label','延长时长');for(const minutes of [10,20,30]){const option=element('option',minutes+' 分钟');option.value=String(minutes);select.append(option);}select.value=extendChoices.get(row.id)||'10';select.onchange=()=>extendChoices.set(row.id,select.value);const extend=element('button','延长使用');extend.type='button';extend.disabled=extending.has(row.id);extend.onclick=async()=>{if(extending.has(row.id))return;const minutes=Number(select.value);if(!confirm((row.urgent?'紧急任务不受延长次数限制，确认延长 ':'每条预约最多延长一次，这是唯一一次延长机会。确认延长 ')+minutes+' 分钟？'))return;extending.add(row.id);extend.disabled=true;try{const result=await api('unified-action',{job:row.id,action:'extend',extension_minutes:minutes,confirmed:true});extendChoices.delete(row.id);report(result.message+(row.urgent?'':'；本预约的唯一一次延长已使用'));await refresh();}catch(e){report(e.message,true);}finally{extending.delete(row.id);extend.disabled=false;}};actions.append(select,extend);
    }
    if(state.user&&state.user.admin&&row.state==='queued'){button('置顶','priority-top');actions.lastElementChild.disabled=!row.can_raise_priority;button('↑ 调高','priority-up');actions.lastElementChild.disabled=!row.can_raise_priority;}
    if(state.user&&(row.mine||state.user.admin)&&['queued','ready'].includes(row.state)){button('↓ 调低','priority-down');actions.lastElementChild.disabled=!row.can_lower_priority;}
    if(!night&&row.mine&&['queued','ready'].includes(row.state)&&(state.can_urgent||row.urgent)){const urgent=element('button',row.urgent?'取消紧急':'设为紧急');urgent.type='button';urgent.className='secondary';urgent.onclick=async()=>{urgent.disabled=true;try{const result=await api('unified-urgent',{job:row.id,enabled:!row.urgent,confirmed:true});report(result.message);await refresh();}catch(e){report(e.message,true);}finally{urgent.disabled=false;}};actions.append(urgent);}
    if(state.strict_nights&&!night&&state.user&&(row.mine||state.user.admin)&&['queued','ready'].includes(row.state)){
     const edit=element('button',backfillEditors.has(row.id)?'收起提前使用设置':'修改提前使用设置');edit.type='button';edit.className='secondary';edit.onclick=()=>{if(backfillEditors.has(row.id))backfillEditors.delete(row.id);else backfillEditors.set(row.id,row.backfill_min_seconds||0);render();};actions.append(edit);
     if(backfillEditors.has(row.id)){const select=element('select','');select.dataset.backfillFor=row.id;select.dataset.backfillDuration=String(row.requested_seconds);select.setAttribute('aria-label','短时插空最低时长');for(let minutes=0;minutes*60<=row.requested_seconds;minutes+=5){if(minutes&&minutes<5)continue;const option=element('option',minutes?'可缩短至至少 '+minutes+' 分钟':'不缩短本任务');option.value=String(minutes*60);select.append(option);}select.value=String(backfillEditors.get(row.id));select.onchange=()=>backfillEditors.set(row.id,Number(select.value));const save=element('button','保存提前使用设置');save.type='button';save.onclick=async()=>{save.disabled=true;try{const result=await api('unified-backfill',{job:row.id,backfill_min_seconds:backfillEditors.get(row.id),confirmed:true});backfillEditors.delete(row.id);report(result.message);await refresh();}catch(e){report(e.message,true);}finally{save.disabled=false;}};actions.append(select,save);}
    }
    if(state.strict_nights&&!night&&state.user&&(row.mine||state.user.admin)&&['queued','ready'].includes(row.state)){
     const edit=element('button',avoidEditors.has(row.id)?'收起避开时段':'修改避开时段');edit.type='button';edit.className='secondary';edit.onclick=()=>{if(avoidEditors.has(row.id))avoidEditors.delete(row.id);else avoidEditors.set(row.id,{slots:new Set((row.avoid_slots||[]).filter(slot=>slot>=18)),whole:!!row.avoid_full_duration,saveAsDefault:false,saving:false});render();};actions.append(edit);
     if(avoidEditors.has(row.id)){
      const editor=avoidEditors.get(row.id),panel=element('div',''),grid=element('fieldset','');panel.className='avoid-panel';grid.style.cssText='border:0;padding:0;margin:0;min-width:0';grid.disabled=editor.saving;renderAvoidGrid(grid,editor.slots,editor);panel.append(grid);
      if((row.avoid_slots||[]).some(slot=>slot<18))panel.append(element('small','保存后会移除旧的 00:00–09:00 避开选项。'));
      const controls=element('div','');controls.className='avoid-toolbar';
      if(row.mine){const label=element('label',''),checkbox=element('input','');label.style.cssText='display:inline-flex;align-items:center;gap:7px';checkbox.type='checkbox';checkbox.style.cssText='min-width:0;width:auto';checkbox.checked=editor.saveAsDefault;checkbox.disabled=editor.saving;checkbox.onchange=()=>{editor.saveAsDefault=checkbox.checked;};label.append(checkbox,document.createTextNode('保存个人偏好'));label.title='按当前账号保存，新建普通预约时自动使用';controls.append(label);}
      const save=element('button',editor.saving?'保存中…':'保存避开时段');save.type='button';save.disabled=editor.saving;save.onclick=async()=>{if(editor.saving)return;editor.saving=true;render();try{const result=await api('unified-avoid',{job:row.id,avoid_slots:[...editor.slots],avoid_full_duration:editor.whole,save_as_default:editor.saveAsDefault,confirmed:true});if(avoidEditors.get(row.id)===editor)avoidEditors.delete(row.id);report(result.message);await refresh();}catch(e){report(e.message,true);}finally{editor.saving=false;if(!stopped&&avoidEditors.get(row.id)===editor)render();}};controls.append(save);panel.append(controls);
      const editRow=element('tr',''),editCell=element('td','');editRow.className='avoid-row';editCell.colSpan=10;editCell.append(panel);editRow.append(editCell);body.append(editRow);
     }
    }
    if(state.user&&row.mine){
     const allowed=row.allowed_employees||[];let editor=allowedEditors.get(row.id);if(!editor){editor={query:'',matches:[],loading:false,saving:false,error:'',seq:0,timer:null,open:false,names:{},namesKey:'',namesLoading:false,namesNext:0};allowedEditors.set(row.id,editor);}
     const namesKey=allowed.join(',');if(!allowed.length)editor.namesKey='';if(allowed.length&&!editor.namesLoading&&(editor.namesKey!==namesKey||Date.now()>=editor.namesNext)){
      editor.namesKey=namesKey;editor.namesNext=Date.now()+60000;editor.namesLoading=true;
      api('unified-allowed-names',{job:row.id}).then(result=>{if(!stopped&&allowedEditors.get(row.id)===editor&&editor.namesKey===namesKey)editor.names=result.names||{};}).catch(()=>{}).finally(()=>{editor.namesLoading=false;if(!stopped&&allowedEditors.get(row.id)===editor)render();});
     }
     const box=element('div','');box.className='allowed-editor';const chips=element('div','');chips.className='allowed-chips';
     async function changeAllowed(employee,change,name){if(editor.saving)return;editor.saving=true;editor.seq++;clearTimeout(editor.timer);editor.loading=false;editor.matches=[];editor.error='';render();try{const result=await api('unified-allowed',{job:row.id,employee,change,confirmed:true,confirmed_name:name});if(change==='add'&&name)editor.names[employee]=name;editor.query='';report(result.message);await refresh();}catch(e){editor.error=e.message;}finally{editor.saving=false;if(!stopped&&allowedEditors.get(row.id)===editor)render();}}
     for(const employee of allowed){const label=editor.names[employee]?editor.names[employee]+' · '+employee:employee;const chip=element('button',label+' ×');chip.type='button';chip.className='allowed-chip';chip.title='点击移除 '+label;chip.setAttribute('aria-label','移除允许用户 '+label);chip.disabled=editor.saving;chip.onclick=()=>changeAllowed(employee,'remove');chips.append(chip);}if(allowed.length){box.append(element('small','允许用户（点击移除）'),chips);}
     const toggle=element('button',editor.open?'收起共同使用人':'登记共同使用人');toggle.type='button';toggle.className='secondary';toggle.onclick=()=>{editor.open=!editor.open;editor.seq++;clearTimeout(editor.timer);editor.query='';editor.matches=[];editor.loading=false;editor.error='';render();};box.append(toggle);if(editor.open){
     const input=document.createElement('input');input.className='allowed-input';input.dataset.allowedFor=row.id;input.placeholder='搜索工号或姓名';input.setAttribute('aria-label','搜索允许用户工号或姓名');input.autocomplete='off';input.maxLength=120;input.value=editor.query;input.disabled=editor.saving;
     function search(value){editor.query=value;editor.seq++;clearTimeout(editor.timer);editor.matches=[];editor.error='';editor.loading=false;const query=editor.query.trim();if(query&&/^[\x00-\x7f]+$/.test(query)&&query.length<(/[0-9]/.test(query)?3:2))editor.error='请输入姓名或至少 3 位工号';else if(query&&!/^[\p{L}\p{N} ·.'-]+$/u.test(query))editor.error='请输入有效的工号或姓名';else if(query){const seq=editor.seq;editor.loading=true;editor.timer=setTimeout(async()=>{try{const result=await api('unified-allowed-search',{job:row.id,query});if(stopped||allowedEditors.get(row.id)!==editor||editor.seq!==seq)return;editor.matches=result.people;editor.error=result.people.length?'':'未找到匹配用户';}catch(err){if(!stopped&&allowedEditors.get(row.id)===editor&&editor.seq===seq)editor.error=err.message;}finally{if(!stopped&&allowedEditors.get(row.id)===editor&&editor.seq===seq){editor.loading=false;render();}}},300);}render();}
     input.addEventListener('compositionstart',()=>{composingAllowed=true;editor.seq++;clearTimeout(editor.timer);editor.loading=false;editor.matches=[];});input.addEventListener('compositionend',()=>{composingAllowed=false;search(input.value);});input.oninput=e=>{if(!e.isComposing&&!composingAllowed)search(input.value);};
     box.append(input);const results=element('div','');results.className='allowed-results';for(const person of editor.matches){if(allowed.includes(person.employee))continue;const item=element('button',person.name+' · '+person.employee);item.type='button';item.disabled=editor.saving;item.onclick=()=>changeAllowed(person.employee,'add',person.name);results.append(item);}box.append(results);if(editor.loading||editor.error){const hint=element('small',editor.loading?'正在查询…':editor.error);hint.className='allowed-hint';box.append(hint);}}actions.append(box);
    }
   }
   }
   if(focusJob){const input=[...body.querySelectorAll('input[data-allowed-for]')].find(el=>el.dataset.allowedFor===focusJob);if(input&&!input.disabled){input.focus({preventScroll:true});input.setSelectionRange(...selection);}}
   expansion.update();
  }
  async function refresh(){
   if(polling||stopped)return;polling=true;lastRefreshAt=Date.now();
   try{const next=await api('state');if(stopped)return;if((state&&state.user&&state.user.id)!==(next.user&&next.user.id)){version++;clearBookingCaptcha();verifiedUser=null;verifying=false;autoCheckUser=null;composingAllowed=false;failure='';delivered.clear();alertSeen.clear();overdueNotices.clear();bottleneckStates.clear();clearAllowedEditors();closeNotices();}state=next;syncAvoidDefaults(next);const live=new Set(state.tasks.filter(row=>row.mine).map(row=>row.id));for(const [id,editor] of allowedEditors)if(!live.has(id)){clearTimeout(editor.timer);allowedEditors.delete(id);if(root.activeElement&&root.activeElement.dataset.allowedFor===id)composingAllowed=false;}render();if(!desktopNotifications&&registered()&&permission()==='granted'&&!ready()&&!verifying&&!failure&&autoCheckUser!==state.user.id){autoCheckUser=state.user.id;$('enable-notifications').click();}}catch(e){if(!stopped)report(e.message,true);}finally{polling=false;}
  }
  $('account-form').onsubmit=async e=>{e.preventDefault();$('account-message').textContent='';try{const result=await api('login',{employee:$('employee').value,name:$('name').value});report(result.message);await refresh();}catch(err){$('account-message').textContent=err.message;report(err.message,true);}};
  $('logout').onclick=async()=>{try{await api('logout',{});verifiedUser=null;closeNotices();await refresh();}catch(err){report(err.message,true);}};
  $('machine').onchange=resourceFields;$('cards').onchange=resourceFields;
  $('backfill-min').onchange=()=>{backfillMinimum=Number($('backfill-min').value);};
  $('backfill-enabled').onchange=timeLimits;$('kind').onchange=()=>{timeLimits();gate();};$('hours').onchange=timeLimits;$('minutes').onchange=timeLimits;for(const part of ['date','hour','minute'])$('start-'+part).onchange=timeLimits;timeLimits();
  let bookingCaptchaId=null;
  function bookingPayload(){
   const night=$('kind').value==='night';
   return {cards_per_node:state.cards_per_node||8,machine:$('machine').value,cards:Number($('cards').value),night,urgent:!night&&$('urgent').checked,not_before:night?selectedStart():0,requested_seconds:Number($('hours').value)*3600+Number($('minutes').value)*60,avoid_slots:state.strict_nights&&!night?[...initialAvoid]:[],avoid_full_duration:!night&&initialWhole,backfill_min_seconds:state.strict_nights&&!night&&$('backfill-enabled').checked?Number($('backfill-min').value):0,notifications_ready:true};
  }
  function clearBookingCaptcha(){
   bookingCaptchaId=null;
   const dialog=$('booking-captcha');if(dialog.open)dialog.close();
   $('booking-captcha-answer').value='';
   $('booking-captcha-image').removeAttribute('src');
   $('booking-captcha-message').textContent='';
  }
  async function loadBookingCaptcha(payload){
   const user=state.user.id;
   const result=await api('captcha-create',payload);
   if(stopped||!registered()||state.user.id!==user)return;
   if(!result.required){clearBookingCaptcha();report('请重新点击加入队列');return;}
   if(!result.captcha_id||!result.image)throw new Error('未获取到验证码，请重试');
   bookingCaptchaId=result.captcha_id;
   $('booking-captcha-image').src='data:image/png;base64,'+result.image;
   $('booking-captcha-answer').value='';
   const dialog=$('booking-captcha');if(!dialog.open)dialog.showModal();
   $('booking-captcha-answer').focus();
   report('请输入图片中的 5 位字符（不区分大小写）');
  }
  function cancelBookingCaptcha(){if(!submitting){clearBookingCaptcha();report('已取消验证码，可重新点击加入队列');}}
  $('booking-captcha-cancel').onclick=cancelBookingCaptcha;
  $('booking-captcha').oncancel=e=>{e.preventDefault();cancelBookingCaptcha();};
  $('booking-captcha-answer').onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();if(!submitting)$('join-form').requestSubmit($('booking-captcha-submit'));}};
  $('booking-captcha-refresh').onclick=async()=>{
   if(submitting||!ready())return;
   submitting=true;gate();$('booking-captcha-refresh').disabled=true;
   try{await loadBookingCaptcha(bookingPayload());}catch(error){report(error.message,true);}
   finally{submitting=false;$('booking-captcha-refresh').disabled=false;gate();}
  };
  $('join-form').onsubmit=async e=>{
   e.preventDefault();timeLimits();
   if(!$('join-form').reportValidity())return;
   if(normalEnqueueClosed()){gate();report('普通预约每天北京时间 09:00 开放提交',true);return;}
   if(!ready()){gate();report('请先开启桌面通知并通过测试，才能加入队列。',true);return;}
   const payload=bookingPayload();
   const answer=$('booking-captcha-answer').value.trim();
   if(bookingCaptchaId&&answer.length!==5){report('请输入图片中的 5 位字符',true);$('booking-captcha-answer').focus();return;}
   submitting=true;gate();$('booking-captcha-refresh').disabled=true;
   try{
    if(!bookingCaptchaId&&state.morning_web_captcha_required===true){await loadBookingCaptcha(payload);return;}
    const response=await api('enqueue',bookingCaptchaId?{...payload,captcha_id:bookingCaptchaId,captcha_answer:answer}:payload);
    clearBookingCaptcha();report(response.message);$('urgent').checked=false;
    $('backfill-enabled').checked=true;backfillMinimum=defaultBackfillMinimum;
    timeLimits();resetInitialAvoid();await refresh();
   }catch(error){
    if(error.status===428){
     try{await loadBookingCaptcha(payload);}catch(challengeError){report(challengeError.message,true);}
    }else{
     report(error.message,true);
     if(error.status===422){$('booking-captcha-answer').value='';$('booking-captcha-answer').focus();}
    }
   }finally{submitting=false;$('booking-captcha-refresh').disabled=false;gate();}
  };
  function refreshDelay(){
   const control=document.querySelector('button[aria-label^="Choose refresh time interval"]');
   if(control&&control.textContent.trim()==='Off')return 0;
   return ({'1s':1000,'5s':5000,'10s':10000,'30s':30000})[new URLSearchParams(window.location.search).get('refresh')]||1000;
  }
  refresh();const interval=setInterval(()=>{const delay=refreshDelay();if(delay&&Date.now()-lastRefreshAt>=delay)refresh();},1000);
  const focus=()=>{gate();refresh();};window.addEventListener('focus',focus);
  $('locale-choice').onchange=()=>{locale=$('locale-choice').value==='ru'?'ru':'zh';try{localStorage.setItem('a3-101-locale-v1',locale);}catch(e){}applyLocale();applyDashboardTimezone();scheduleDashboardTranslation();lastStartChoice=null;startExpired=false;$('start-date').value='';$('start-hour').value='';$('start-minute').value='';machineNodes='';const previousCards=$('cards').value;$('cards').replaceChildren();renderAvoidGrid($('avoid-form'),initialAvoid);if(state){render();if([...$('cards').options].some(o=>o.value===previousCards))$('cards').value=previousCards;}refresh();};
  return ()=>{stopped=true;if(dashboardObserver)dashboardObserver.disconnect();if(dashboardFrame)cancelAnimationFrame(dashboardFrame);version++;clearInterval(interval);clearAllowedEditors();expansion.dispose();window.removeEventListener('focus',focus);closeNotices();};
 }
 function attach(){const marker=document.querySelector('a[href="/a5-queue/home"]');const host=marker?marker.parentElement:document.getElementById('a5-queue-home');if(host===currentHost)return;if(dispose)dispose();dispose=null;currentHost=host;if(host&&!host.shadowRoot){host.id='a5-queue-home';dispose=mount(host);}}
 new MutationObserver(attach).observe(document.documentElement,{childList:true,subtree:true});attach();
})();
'''

HOME_JS = HOME_JS.replace('__FRAGMENT__', json.dumps(HOME_FRAGMENT, ensure_ascii=False))
HOME_JS = HOME_JS.replace('__QUEUE_UI_VERSION__', json.dumps(QUEUE_UI_VERSION))
