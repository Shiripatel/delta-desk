import {backtest} from './backtest.js';
import {initResearch} from './research.js';
const $=id=>document.getElementById(id);
DD.boot();
DD.ticker();
let chart, lines=[], request=0, plottedSymbol;
const date=ts=>new Date(ts*1000).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'Asia/Kolkata'});
const pct=n=>(n>0?'+':'')+DD.fmt(n)+'%';
const tone=n=>n>0?'up':n<0?'dn':'';
function theme(){
  if(!chart)return;
  const css=getComputedStyle(document.body);
  const color=name=>css.getPropertyValue('--'+name).trim();
  chart.applyOptions({
    layout:{background:{type:'solid',color:color('card')},textColor:color('ink-2'),fontFamily:color('sans')},
    grid:{vertLines:{visible:false},horzLines:{color:color('line')}},
    rightPriceScale:{borderVisible:false},timeScale:{borderColor:color('line')}
  });
  lines.forEach((line,i)=>line.applyOptions({color:color(i?'s2':'s1')}));
}
function plot(result){
  if(!chart){
    chart=LightweightCharts.createChart($('curve'),{autoSize:true,localization:{priceFormatter:pct}});
    lines=[0,1].map(lineStyle=>chart.addLineSeries({lineWidth:2,lineStyle,priceLineVisible:false}));
    theme();
    new ResizeObserver(()=>{
      if($('curve').clientWidth)chart.timeScale().fitContent();
    }).observe($('curve'));
    new MutationObserver(theme).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
  }
  lines[0].setData(result.strategy);
  lines[1].setData(result.benchmark);
  chart.timeScale().fitContent();
}
function display(data,fast,slow,cost){
  const result=backtest(data.bars,fast,slow,cost);
  const {strategy,benchmark,drawdown,trades}=result;
  $('title').textContent=data.name+' / '+fast+'-day and '+slow+'-day SMA';
  $('analysis').href='/analysis#'+encodeURIComponent(data.symbol)+'/3m';
  $('source').textContent=data.source+' daily bars'+(data.delayed?' (delayed)':'')+' from '+date(strategy[0].time)+' to '+date(strategy.at(-1).time);
  const metrics=[['Strategy return',strategy.at(-1).value],['Buy and hold',benchmark.at(-1).value],['Max drawdown',-drawdown],['Trades',trades.length]];
  $('metrics').innerHTML=metrics.map(([label,n],i)=>'<div><span>'+label+'</span><b class="'+(i===3?'':tone(n))+'">'+(i===3?n:pct(n))+'</b></div>').join('');
  $('method').textContent='Both curves start after '+slow+' warm-up bars. Costs are '+cost+' bps per side. Open trades use the last close. No other charges, slippage or cash interest are included.';
  $('count').textContent=trades.filter(t=>t.end).length+' closed, '+trades.filter(t=>!t.end).length+' open';
  $('trades').innerHTML=trades.slice().reverse().map(t=>
    '<tr><td>'+date(t.time)+'</td><td class="num">'+DD.fmt(t.price)+'</td><td>'+(t.end?date(t.end):'Open')+'</td>'+
    '<td class="num">'+DD.fmt(t.last)+'</td><td class="num '+tone(t.net)+'">'+pct(t.net)+'</td></tr>'
  ).join('')||'<tr><td colspan="5">The strategy stayed in cash for this period.</td></tr>';
  $('message').hidden=true;
  $('output').hidden=false;
  plot(result);
  $('journal').hidden=false;
}
async function run(){
  const id=++request;
  const symbol=$('symbol').value.trim().toUpperCase();
  const fast=$('fast').valueAsNumber,slow=$('slow').valueAsNumber,cost=$('cost').valueAsNumber;
  const period=$('period').value;
  $('message').hidden=false;
  $('message').textContent='Loading price history…';
  $('output').hidden=$('journal').hidden=true;
  try{
    const matches=await DD.get('/markets/search?q='+encodeURIComponent(symbol));
    if(id!==request)return;
    const match=matches.find(s=>s.key===symbol)||matches.find(s=>s.name.toUpperCase()===symbol);
    if(!match)throw Error('Choose a tracked symbol from the suggestions.');
    const data=await DD.get('/markets/bars?symbol='+encodeURIComponent(match.key)+'&range='+period);
    if(id!==request)return;
    $('symbol').value=match.key;
    display(data,fast,slow,cost);
    plottedSymbol=match.key;
    if(!$('testing').hidden)history.replaceState(null,'','/quant?q='+encodeURIComponent(match.key));
  }catch(e){
    if(id===request)$('message').textContent=e.message||'Could not load prices. Try again.';
  }
}
let timer;
for(const input of [$('symbol'),$('stock')])input.oninput=()=>{
  clearTimeout(timer);
  const q=input.value.trim();
  timer=setTimeout(async()=>{
    try{
      const matches=await DD.get('/markets/search?q='+encodeURIComponent(q));
      if(q===input.value.trim())$('symbols').replaceChildren(...matches.map(s=>new Option(s.name,s.key)));
    }catch{$('symbols').replaceChildren()}
  },160);
};
$('strategy').onsubmit=e=>{e.preventDefault();run()};
const params=new URLSearchParams(location.search);
const intro=document.querySelector('.intro p'),description=intro.textContent;
const showResearch=initResearch();
function selectView(research,symbol,id){
  $('testing').hidden=research;
  $('research').hidden=!research;
  $('testTab').setAttribute('aria-pressed',String(!research));
  $('researchTab').setAttribute('aria-pressed',String(research));
  intro.textContent=research?'Run an agent team on one stock and inspect the evidence behind its call.':description;
  if(research)return showResearch(symbol,id);
  history.replaceState(null,'','/quant?q='+encodeURIComponent(symbol));
  $('symbol').value=symbol;
  if(plottedSymbol!==symbol||$('output').hidden){
    run();
  }else chart?.timeScale().fitContent();
}
$('testTab').onclick=()=>{if($('testing').hidden)selectView(false,$('stock').value.trim())};
$('researchTab').onclick=()=>{if($('research').hidden)selectView(true,$('symbol').value.trim())};
selectView(params.get('view')==='research',params.get('q')||'RELIANCE',params.get('run'));
