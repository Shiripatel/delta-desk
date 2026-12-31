const $=id=>document.getElementById(id);
const esc=DD.esc;
const stamp=r=>new Date(r.created*1000).toLocaleString('en-IN',{
  day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Kolkata'
})+' IST';
export function mode(r){
  if(!r.model)return 'Engine unknown';
  if(!r.agentic)return r.model.startsWith('rules')?'Rules only':'Rules with '+r.model+' commentary';
  const agents=r.agents||[];
  if(agents.some(a=>a.mode==='rules')){
    return agents.some(a=>a.mode==='model')?r.model+' with rules fallback':'Rules only (model unavailable)';
  }
  return r.model;
}
const recentDate=new Intl.DateTimeFormat('en-GB',{
  day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Kolkata'
});

function review(a,open){
  const steps=a.steps.map(s=>'<li>'+esc(s.tool.replaceAll('_',' '))+' · '+esc(s.status)+' · '+esc(s.preview)+'</li>').join('');
  const report=esc(a.report).replace(/\*\*([^*\n]+)\*\*/g,'<b>$1</b>');
  const state=[a.output||a.status,a.tool,a.mode].filter(Boolean).join(' · ');
  return '<details '+(open?'open':'')+' data-role="'+esc(a.id)+'"><summary>'+esc(a.role)+
    '<span>'+esc(state)+'</span></summary>'+(a.note?'<p class="help">'+esc(a.note)+'</p>':'')+
    '<article>'+report+'</article>'+(steps?'<h3>Evidence</h3><ul>'+steps+'</ul>':'')+'</details>';
}

let presets={};
function plan(name){
  const p=presets[name];
  $('progress').textContent=p?p.agents.length+' agents in '+p.rounds+' rounds · '+p.description:'';
  $('reviews').innerHTML=p?p.agents.map(a=>'<p><strong>'+esc(a.role)+'</strong>'+esc(a.ask)+'</p>').join(''):'';
}
function sources(d){
  if(!d.sources?.length)return '';
  return '<details data-role="sources"><summary>Sources<span>'+d.sources.length+' tool calls</span></summary><ul>'+
    d.sources.map(s=>'<li>'+esc(s.agent)+' · '+esc(s.tool.replaceAll('_',' '))+' · '+esc(s.status)+' · '+esc(s.preview)+'</li>').join('')+'</ul></details>';
}

function render(r){
  const d=r.decision;
  const source=[r.title,stamp(r),'Daily bars from '+(r.source||'an unrecorded source'),mode(r)].join(' · ');
  $('heading').textContent=r.name+' · '+r.target;
  $('progress').textContent=source+' · '+(r.error||(d?'Completed':
    'Round '+r.round+' of '+r.rounds+' · '+r.done+' of '+r.agents.length+' reviews complete'));
  if(d){
    const stats=d.rating?[['Rating',d.rating],['Desk score',(d.desk_score>0?'+':'')+d.desk_score],
      ['Confidence score',d.confidence+'/100'],['Size cap',d.size_pct+'%']]:
      [['Decision',d.action],['Bull / bear score',d.bull_score+' / '+d.bear_score],
      ['Risk stance',d.risk_stance],['Horizon',d.horizon]];
    $('decision').innerHTML='<div class="metrics">'+stats.map(([key,value])=>
      '<div><span>'+key+'</span><b>'+esc(value)+'</b></div>').join('')+'</div>';
  }
  const open=new Set([...$('reviews').querySelectorAll('details[open]')].map(el=>el.dataset.role));
  $('reviews').innerHTML=r.agents.map(a=>review(a,open.has(a.id))).join('')+(d?sources(d):'');
  if(open.has('sources'))$('reviews').querySelector('[data-role="sources"]')?.setAttribute('open','');
  $('download').hidden=!r.report;
  $('download').onclick=()=>{
    const summary=d?'Final decision · '+(d.rating||d.action)+' · Risk · '+d.risk_stance+' · Size cap · '+d.size_pct+'%\n\n':'';
    const evidence=d?.sources?.length?'\n\n## Sources\n\n'+d.sources.map(s=>
      '- '+[s.agent,s.tool,s.status,s.preview].join(' · ')).join('\n'):'';
    const text='# '+r.target+' · Delta Desk research\n\n'+source+'\n\n'+summary+r.report+evidence;
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([text],{type:'text/markdown;charset=utf-8'}));
    link.download=r.target+'-'+r.id+'.md';
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),1000);
  };
}

async function start(symbol,team,signal){
  const matches=await DD.get('/markets/search?q='+encodeURIComponent(symbol));
  const match=matches.find(s=>s.kind==='stock'&&(s.key===symbol||s.name.toUpperCase()===symbol));
  if(!match)throw Error('Choose a tracked stock from the suggestions.');
  const response=await fetch('/research/run',{method:'POST',signal,headers:{'Content-Type':'application/json'},
    body:JSON.stringify({query:match.key,preset:team})});
  const result=await response.json();
  if(!response.ok)throw Error(result.detail||'Could not start research.');
  return result;
}

export function initResearch(){
  const button=$('review').querySelector('button');
  let current,version=0,timer,controller;
  function address(symbol,id){
    if($('research').hidden)return;
    $('compareLink').href='/quant/compare'+(id?'?left='+encodeURIComponent(id):'');
    const params=new URLSearchParams({view:'research',q:symbol});
    if(id)params.set('run',id);
    history.replaceState(null,'','/quant?'+params);
  }
  function reset(){
    version++;
    controller?.abort();
    clearTimeout(timer);
    current=null;
    button.disabled=false;
    $('download').hidden=true;
    $('recent').value='';
    $('heading').textContent='Research plan';
    plan($('team').value);
    $('decision').replaceChildren();
    address($('stock').value.trim());
  }
  async function refresh(){
    const token=version;
    try{
      const runs=await DD.get('/research/runs?limit=12');
      if(token!==version)return;
      $('recent').replaceChildren(new Option('Choose a report',''),...runs.map(r=>
        new Option(r.target+' · '+(r.preset==='research_desk'?'Desk':'Committee')+' · '+recentDate.format(r.created*1000),r.id)));
      $('recent').value=current?.id||'';
    }catch{
      if(token===version)$('recent').replaceChildren(new Option('History unavailable',''));
    }
  }
  async function load(id,token=version){
    button.disabled=true;
    if(!current)$('progress').textContent='Loading research…';
    try{
      if(!id)controller=new AbortController();
      const r=id?await DD.get('/research/run/'+encodeURIComponent(id)):
        await start($('stock').value.trim().toUpperCase(),$('team').value,controller.signal);
      if(token!==version)return;
      const first=!current;
      current=r;
      if(first){
        $('stock').value=r.target;
        $('team').value=r.preset;
        address(r.target,r.id);
      }
      render(r);
      const active=['pending','running'].includes(r.status);
      button.disabled=active;
      if(active)timer=setTimeout(()=>load(r.id,token),1100);
      if(first||!active)refresh();
    }catch(error){
      if(token!==version)return;
      button.disabled=false;
      $('progress').textContent=id?'Report unavailable. Select another report or try again.':error.message;
      refresh();
    }
  }
  $('review').onsubmit=e=>{e.preventDefault();reset();load()};
  $('recent').onchange=()=>{
    const id=$('recent').value;
    reset();
    if(id)load(id);
  };
  $('stock').addEventListener('input',reset);
  $('team').onchange=reset;
  return (symbol,id)=>{
    $('stock').value=symbol;
    if(current?.target!==symbol)reset();
    address(symbol,current?.id);
    Promise.all([DD.get('/research/presets'),DD.get('/markets/source')]).then(([p,s])=>{
      presets=Object.fromEntries(p.presets.map(x=>[x.name,x]));
      if(!current)plan($('team').value);
      $('engine').textContent='Delta Desk · '+mode(p)+(s.history?' · '+s.history+' history':'');
    }).catch(()=>{$('engine').textContent='Engine information unavailable'});
    if(id)load(id);
    else refresh();
  };
}
