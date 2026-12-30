const $ = id => document.getElementById(id);
DD.boot();
DD.ticker();

const columns = [
  ['symbol','Stock'], ['sector','Sector'], ['last','Close (₹)'], ['score','Score'],
  ['ret_1m','1M return'], ['ret_3m','3M return'], ['vol','Volatility'], ['max_dd','Drawdown']
];
let stocks = [], sortKey = 'score', direction = -1, generation = 0;
$('columns').innerHTML = columns.map(([key,title],i) =>
  '<th scope="col" class="'+(i>1?'num':'')+'"><button data-key="'+key+'">'+title+'</button></th>'
).join('')+'<th>Test</th>';

function render(){
  const query = $('query').value.trim().toLowerCase();
  const sector = $('sector').value;
  const min = $('momentum').valueAsNumber, max = $('vol').valueAsNumber;
  const rows = stocks.filter(s =>
    (s.symbol+' '+s.name).toLowerCase().includes(query) && (!sector || s.sector===sector) &&
    s.score>=Number($('score').value) && (isNaN(min)||s.ret_3m>=min) && (isNaN(max)||s.vol<=max)
  );
  rows.sort((a,b)=>{
    const x=a[sortKey], y=b[sortKey];
    const diff=typeof x==='string'?x.localeCompare(y):x-y;
    return direction*diff || a.rank-b.rank;
  });
  document.querySelectorAll('#columns button').forEach(b=>{
    b.parentElement.setAttribute('aria-sort',b.dataset.key===sortKey?(direction===1?'ascending':'descending'):'none');
  });
  $('matches').textContent=rows.length+' of '+stocks.length+' stocks';
  const pct=n=>'<td class="num '+(n>0?'up':n<0?'dn':'')+'">'+(n>0?'+':'')+DD.fmt(n)+'%</td>';
  $('rows').innerHTML=rows.map(s=>{
    const code=encodeURIComponent(s.symbol);
    return '<tr><td><a href="/analysis#'+code+'/3m">'+DD.esc(s.symbol)+'</a><small>'+DD.esc(s.name)+'</small></td>'+
      '<td>'+DD.esc(s.sector)+'</td><td class="num">'+DD.fmt(s.last)+'</td><td class="num"><b>'+s.score+'</b></td>'+
      pct(s.ret_1m)+pct(s.ret_3m)+'<td class="num">'+DD.fmt(s.vol,1)+'%</td><td class="num">'+DD.fmt(s.max_dd,1)+'%</td>'+
      '<td><a href="/quant?q='+code+'" aria-label="Backtest '+DD.esc(s.symbol)+'">Quant</a></td></tr>';
  }).join('')||'<tr><td colspan="9">No matches. Try broader filters.</td></tr>';
}
async function load(){
  const id=++generation;
  $('matches').textContent='Loading stocks…';
  $('source').textContent='';
  $('rows').replaceChildren();
  $('sector').replaceChildren(new Option('All sectors',''));
  stocks=[];
  try {
    const data=await DD.get('/markets/ai?limit=500&index='+encodeURIComponent($('universe').value));
    if(id!==generation)return;
    stocks=data.entries;
    [...new Set(stocks.map(s=>s.sector))].sort().forEach(s=>$('sector').add(new Option(s,s)));
    const dates=stocks.map(s=>s.asof).sort();
    $('source').textContent=data.source+' history'+(dates.length?' through '+dates[0]+(dates.at(-1)!==dates[0]?' to '+dates.at(-1):''):'');
    render();
  }catch{
    if(id===generation)$('matches').textContent='Could not load stocks. Reset filters to retry.';
  }
}
$('filters').onsubmit=e=>e.preventDefault();
$('filters').oninput=e=>{if(e.target.id==='universe')load();else if(stocks.length)render()};
$('columns').onclick=e=>{
  const key=e.target.dataset.key;
  if(!key||!stocks.length)return;
  direction=sortKey===key?-direction:(['symbol','sector','vol','max_dd'].includes(key)?1:-1);
  sortKey=key;
  render();
};
$('reset').onclick=()=>{$('filters').reset();sortKey='score';direction=-1;load()};
load();
