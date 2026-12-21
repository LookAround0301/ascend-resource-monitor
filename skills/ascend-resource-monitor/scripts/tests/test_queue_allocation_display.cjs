const assert=require('node:assert/strict');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
const {chromium}=require(process.env.A5_TEST_PLAYWRIGHT || 'playwright');
const source=process.env.A5_TEST_UI || path.resolve(__dirname,'../../assets/runtime/queue_unified_ui.py');
const script=execFileSync(process.env.A5_TEST_PYTHON || 'python',['-c',"import runpy,sys;print(runpy.run_path(sys.argv[1])['HOME_JS'])",source],{encoding:'utf8',env:{...process.env,PYTHONUTF8:'1'}});

(async()=>{
 const browser=await chromium.launch({headless:true,...(process.env.A5_TEST_BROWSER?{executablePath:process.env.A5_TEST_BROWSER}:{})});
 try{
  const page=await browser.newPage({viewport:{width:1600,height:1000}});const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.addInitScript(()=>{
   const now=Date.now()/1000;
   const base={state:'queued',employee:'a00000001',name:'Example',mine:false,collaborator:false,created:now-120,activated:0,requested_seconds:3600,cards:1,total_cards:1,allocations:{},planned_allocations:{},allowed_employees:[],allowed_people:[],not_before:0,backfill_min_seconds:0,avoid_slots:[],fixed_node:'',estimated_start:null};
   const tasks=[
    {...base,id:'normal',estimated_start:now+1800,planned_allocations:{'A5-111':[1,2]}},
    {...base,id:'fixed',fixed_node:'A5-116'},
    {...base,id:'dual',dual:true,estimated_start:now+7200,planned_allocations:{'A5-111':[0,1],'A5-116':[0,1]}},
    {...base,id:'night',not_before:now+18000,estimated_start:now+18000,planned_allocations:{'A5-116':[4]}},
    {...base,id:'active',state:'active',activated:now-90,allocations:{'A5-111':[0]},planned_allocations:{'A5-116':[6]}},
    {...base,id:'unknown'},
    {...base,id:'full-waiting',estimated_start:now+3600,planned_allocations:{'A5-111':[0,1,2,3,4,5,6,7]}},
    {...base,id:'full-active',state:'active',activated:now-60,allocations:{'A5-116':[0,1,2,3,4,5,6,7]}},
    {...base,id:'full-dual',dual:true,estimated_start:now+7200,planned_allocations:{'A5-111':[0,1,2,3,4,5,6,7],'A5-116':[0,1,2,3,4,5,6,7]}}
   ];
   window.fetch=async()=>({ok:true,json:async()=>({user:{registered:false},tasks,nodes:['A5-111','A5-116'],cards_per_node:8,server_time:now,unified:true,strict_nights:true,midnight_separation:true,night_start_hour:0,normal_priority:false,overtime_control:true,normal_max_seconds:3600,night_carryover_cutoff_hour:9,alerts:[],process_monitor_errors:[],card_usage:{},reservation_window:{timezone:'Asia/Shanghai',start:now,end:now+10000,start_dates:[],night_windows:[]}})});
  });
  await page.route('http://example.test/',r=>r.fulfill({contentType:'text/html',body:'<div id="a5-queue-home"></div>'}));
  await page.goto('http://example.test/');await page.addScriptTag({content:script});
  const h=page.locator('#a5-queue-home');
  assert.equal(await h.locator('thead th').nth(4).innerText(),'机器与卡号');
  const allocation=id=>h.locator(`tr[data-job="${id}"] td`).nth(4).innerText();
  assert.match(await allocation('normal'),/预计 A5-111：1、2/);
  assert.match(await allocation('fixed'),/指定 A5-116/);
  const dual=await allocation('dual');assert.match(dual,/预计 A5-111：0、1/);assert.match(dual,/预计 A5-116：0、1/);
  assert.match(await allocation('night'),/预计 A5-116：4/);
  assert.equal(await allocation('active'),'A5-111：0');assert.equal(await allocation('unknown'),'待分配');
  assert.match(await allocation('full-waiting'),/预计 A5-111：整机/);assert.equal(await allocation('full-active'),'A5-116：整机');const fullDual=await allocation('full-dual');assert.match(fullDual,/预计 A5-111：整机/);assert.match(fullDual,/预计 A5-116：整机/);assert.deepEqual(errors,[]);console.log('PASS: ordinary, fixed, dual, night, actual, unknown allocation display');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});