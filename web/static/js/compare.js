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
  ['Confidence',r=>r.decision.confidence+'%'],
  ['Risk stance',r=>r.decision.risk_stance],
  ['Size cap',r=>r.decision.size_pct+'%'],
  ['Horizon',r=>r.decision.horizon],
  ['Daily bars',r=>r.source||'Unknown'],
  ['Engine',mode]
];
function display(pair){
  const headers=pair.map(r=>'<th scope="col"><a href="'+link(r)+'">'+esc(r.target)+'</a><small>'+date(r)+'</small></th>');
  const body=rows.map(([label,value])=>'<tr><th scope="row">'+label+'</th>'+
    pair.map(r=>'<td>'+esc(value(r))+'</td>').join('')+'</tr>');
  const reviews=pair[0].agents.map(a=>{
    const reports=pair.map(r=>{
      const report=r.agents.find(agent=>agent.id===a.id)?.report||'Review unavailable';
      return '<article><strong>'+esc(r.target)+' · '+date(r)+'</strong>\n\n'+
        esc(report).replace(/\*\*([^*\n]+)\*\*/g,'<b>$1</b>')+'</article>';
    });
    return '<details><summary>'+esc(a.role)+'</summary><div class="pair">'+reports.join('')+'</div></details>';
  });
  $('comparisonData').innerHTML='<table aria-label="Committee decisions"><thead><tr><th>Report</th>'+
    headers.join('')+'</tr></thead><tbody>'+body.join('')+'</tbody></table>'+reviews.join('');
  const [a,b]=pair;
  $('notice').textContent=!a.source||a.source!==b.source||a.model!==b.model?
    'Check the sources and models below. They differ or are missing.':
    'These are saved assessments. Select a symbol to open its full report.';
}

let request=0;
async function compare(){
  const token=++request;
  const ids=picks.map(p=>p.value);
  $('comparisonData').replaceChildren();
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
    pick.replaceChildren(...saved.map(r=>new Option(r.target+' · '+(r.rating||r.action)+' · '+date(r),r.id)));
    pick.value=params.get(pick.id)||'';
    if(!pick.value)pick.value=saved.find(r=>r.id!==$('left').value).id;
    pick.onchange=compare;
  }
  $('choices').hidden=false;
  await compare();
}
init().catch(()=>{$('notice').textContent='Could not load saved research. Refresh to retry.'});
