const assert=require('node:assert/strict');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {chromium}=require(process.env.A5_TEST_PLAYWRIGHT || 'playwright');
const source=process.env.A5_TEST_UI || path.resolve(__dirname,'../../assets/runtime/queue_unified_ui.py');
const script=execFileSync(process.env.A5_TEST_PYTHON || 'python',['-c',"import runpy,sys;print(runpy.run_path(sys.argv[1])['HOME_JS'])",source],{encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'}});

(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.A5_TEST_BROWSER?{executablePath:process.env.A5_TEST_BROWSER}:{})});
 try{
  for(const mode of ['morning','stale','outside']){
   const page=await browser.newPage({viewport:{width:1200,height:900}}),errors=[];
   page.on('pageerror',error=>errors.push(error.message));
   await page.addInitScript(mode=>{
    const now=Date.now()/1000;
    window.__resourcePoolDesktopVerified=true;
    window.__resourcePoolNotificationsV1=true;
    window.chrome=window.chrome||{};window.chrome.webview={};
    window.__posts=[];
    window.fetch=async(url,options={})=>{
     const name=String(url).split('/').pop();
     const reply=(status,body)=>({ok:status>=200&&status<300,status,json:async()=>body});
     if(name==='state')return reply(200,{user:{id:'u1',employee:'a00000001',name:'Example',registered:true,admin:false},tasks:[],nodes:['node-a','node-b'],cards_per_node:8,server_time:now,unified:true,strict_nights:true,midnight_separation:true,night_start_hour:0,normal_priority:false,overtime_control:true,normal_max_seconds:3600,night_carryover_cutoff_hour:9,alerts:[],process_monitor_errors:[],card_usage:{},morning_web_captcha_required:mode==='morning',reservation_window:{timezone:'Asia/Shanghai',start:now,end:now+10000,start_dates:[],night_windows:[]}});
     const body=JSON.parse(options.body||'{}');window.__posts.push({name,body,version:options.headers['X-A5-Queue-UI-Version']});
     if(name==='captcha-create')return reply(200,{required:true,captcha_id:'challenge-'+window.__posts.length,image:'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+X2hEAAAAASUVORK5CYII='});
     if(name==='enqueue'){
      if(mode!=='outside'&&!body.captcha_id)return reply(428,{message:'请获取新的图片验证码后提交预约'});
      if(mode!=='outside'&&body.captcha_answer!=='AB234')return reply(422,{message:'验证码不正确，请重新输入'});
      return reply(200,{message:'已加入统一队列',job:'fixture'});
     }
     return reply(200,{});
    };
   },mode);
   await page.route('http://example.test/',route=>route.fulfill({contentType:'text/html',body:'<div id="a5-queue-home"></div>'}));
   await page.goto('http://example.test/');await page.addScriptTag({content:script});
   const host=page.locator('#a5-queue-home');
   const dialog=host.locator('#booking-captcha'),answer=dialog.locator('#booking-captcha-answer');
   await host.locator('#purpose').fill('Fixture');
   await host.locator('#join').click();
   if(mode==='outside'){
    await page.waitForFunction(()=>window.__posts.length===1);
    assert.equal((await page.evaluate(()=>window.__posts))[0].name,'enqueue');assert.equal(await dialog.isVisible(),false);
   }else{
    await dialog.waitFor({state:'visible'});
    const requests=await page.evaluate(()=>window.__posts);
    assert.deepEqual(requests.map(item=>item.name),mode==='morning'?['captcha-create']:['enqueue','captcha-create']);
    assert.ok(requests.every(item=>item.version));assert.equal(await dialog.evaluate(d=>d.matches(':modal')),true);
    assert.equal(await answer.evaluate(e=>e===e.getRootNode().activeElement),true);
    await answer.fill('ZZZZZ');await dialog.getByRole('button',{name:'验证并预约'}).click();
    await dialog.locator('#booking-captcha-message').filter({hasText:'验证码不正确'}).waitFor();
    assert.equal(await answer.inputValue(),'');
    await dialog.getByRole('button',{name:'换一张'}).click();
    await page.waitForFunction(()=>window.__posts.at(-1).name==='captcha-create');
    await dialog.getByRole('button',{name:'取消'}).click();await dialog.waitFor({state:'hidden'});
    await host.locator('#join').click();await dialog.waitFor({state:'visible'});
    await answer.fill('AB234');await answer.press('Enter');
    await dialog.waitFor({state:'hidden'});
    const final=await page.evaluate(()=>window.__posts.at(-1));
    assert.equal(final.name,'enqueue');assert.equal(final.body.captcha_answer,'AB234');assert.ok(final.body.captcha_id);
   }
   assert.deepEqual(errors,[]);console.log('PASS',mode,'captcha dialog and booking flow');await page.close();
  }
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1)});