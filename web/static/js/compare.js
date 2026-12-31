import {mode} from './research.js';
DD.boot();
DD.ticker();
const $=id=>document.getElementById(id);
const picks=[$('left'),$('right')];
const date=r=>new Date(r.created*1000).toLocaleString('en-GB',{timeZone:'Asia/Kolkata'})+' IST';
const esc=DD.esc;
const link=r=>'/quant?view=research&q='+encodeURIComponent(r.target)+'&run='+encodeURIComponent(r.id);
const rows=[
  ['Team',r=>r.title],
  ['Decision',r=>r.decision.rating||r.decision.action],
  ['Score',r=>r.decision.rating?'desk '+r.decision.desk_score:'bull '+r.decision.bull_score+' / bear '+r.decision.bear_score],
  ['Confidence score',r=>r.decision.confidence+'/100'],
  ['Risk stance',r=>r.decision.risk_stance],
  ['Size cap',r=>r.decision.size_pct+'%'],
  ['Horizon',r=>r.decision.horizon],
  ['Daily bars',r=>r.source||'Unknown'],
  ['Engine',mode]
];
function reviews(pair){
  const [a,b]=pair;
  const text=agent=>esc(agent.report||'Review unavailable').replace(/\*\*([^*\n]+)\*\*/g,'<b>$1</b>');
  // Teams with different roles have no one-to-one correspondence.
  if(a.preset!==b.preset){
    return '<div class="pair">'+pair.map(r=>
      '<section><h3>'+esc(r.title)+' · '+esc(r.target)+'</h3><small>'+date(r)+'</small>'+
      r.agents.map(agent=>'<details><summary>'+esc(agent.role)+'</summary><article>'+
        text(agent)+'</article></details>').join('')+'</section>').join('')+'</div>';
  }
  const roles=new Map(pair.flatMap(r=>r.agents.map(agent=>[agent.id,agent.role])));
  return [...roles].map(([id,role])=>{
    const reports=pair.map(r=>{
      const agent=r.agents.find(item=>item.id===id);
      return '<article><strong>'+esc(r.target)+' · '+date(r)+'</strong>\n\n'+
        (agent?text(agent):'Review unavailable')+'</article>';
    });
    return '<details><summary>'+esc(role)+'</summary><div class="pair">'+reports.join('')+'</div></details>';
  }).join('');
}
function display(pair){
  const headers=pair.map(r=>'<th scope="col"><a href="'+link(r)+'">'+esc(r.target)+'</a><small>'+date(r)+'</small></th>');
  const body=rows.map(([label,value])=>'<tr><th scope="row">'+label+'</th>'+
    pair.map(r=>'<td>'+esc(value(r))+'</td>').join('')+'</tr>');
  $('comparisonData').innerHTML='<table aria-label="Research decisions"><thead><tr><th>Report</th>'+
    headers.join('')+'</tr></thead><tbody>'+body.join('')+'</tbody></table>'+reviews(pair);
  const [a,b]=pair;
  const notes=[];
  if(a.preset!==b.preset)notes.push('These teams use different scoring scales. Review each team’s reasoning below.');
  if(!a.source||a.source!==b.source||mode(a)!==mode(b))notes.push('Check the sources and models. They differ or are missing.');
  $('notice').textContent=notes.join(' ')||'Select a symbol to open its full report.';
}

let request=0;
async function compare(){
  const token=++request;
  const ids=picks.map(p=>p.value);
  $('comparisonData').replaceChildren();
  if(ids.includes('')){
    $('notice').textContent='A linked report is unavailable. Choose a saved report to continue.';
    return;
  }
  history.replaceState(null,'','?'+new URLSearchParams({left:ids[0],right:ids[1]}));
  if(ids[0]===ids[1]){
    $('notice').textContent='Select two different reports.';
    return;
  }
  $('notice').textContent='Loading comparison…';
  try{
    const pair=await Promise.all(ids.map(id=>DD.get('/research/run/'+encodeURIComponent(id))));
    if(token===request)display(pair);
  }catch{
    if(token===request)$('notice').textContent='Could not load the selected reports. Refresh or choose another pair.';
  }
}
async function init(){
  const saved=(await DD.get('/research/runs?limit=40')).filter(r=>r.status==='completed');
  if(saved.length<2){
    $('notice').textContent='Complete '+(saved.length?'one more report':'two reports')+' in Research to compare them here.';
    return;
  }
  const params=new URLSearchParams(location.search);
  for(const pick of picks){
    pick.replaceChildren(...saved.map(r=>new Option(r.target+' · '+r.title+' · '+(r.rating||r.action)+' · '+date(r),r.id)));
    const id=params.get(pick.id);
    const other=pick.id==='left'?params.get('right'):$('left').value;
    if(id&&!saved.some(r=>r.id===id))pick.prepend(new Option('Choose another report',''));
    pick.value=id||saved.find(r=>r.id!==other).id;
    if(!pick.value)pick.selectedIndex=0;
    pick.onchange=compare;
  }
  $('choices').hidden=false;
  await compare();
}
init().catch(()=>{$('notice').textContent='Could not load saved research. Refresh to retry.'});
