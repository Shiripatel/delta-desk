// One-page technical view: factors, support and resistance, chart with candlestick patterns.
(function(){
  DD.boot();
  DD.ticker();
  const $=id=>document.getElementById(id);
  const esc=DD.esc,fmt=DD.fmt;
  const params=new URLSearchParams(location.search);
  const state={symbol:(params.get('s')||params.get('q')||'RELIANCE').toUpperCase(),tf:params.get('tf')||'1h'};
  const LW=window.LightweightCharts;
  let chart,candles,data=null,byTime={},request=0,timer;

  const css=name=>getComputedStyle(document.documentElement).getPropertyValue('--'+name).trim();
  const sign=n=>(n>0?'+':'')+fmt(n);
  const tone=n=>n>0?'up':n<0?'dn':'';
  const time=(d,ts)=>d.intraday?ts+19800:new Date((ts+19800)*1000).toISOString().slice(0,10);
  const when=ts=>new Date(ts*1000).toLocaleString('en-GB',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',timeZone:'Asia/Kolkata'});
  const day=ts=>new Date(ts*1000).toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'Asia/Kolkata'});

  function theme(){
    if(!chart)return;
    chart.applyOptions({
      layout:{background:{type:'solid',color:css('card')},textColor:css('ink-3'),fontFamily:css('sans')},
      grid:{vertLines:{color:css('line')},horzLines:{color:css('line')}},
      rightPriceScale:{borderColor:css('line-2')},timeScale:{borderColor:css('line-2')},
      crosshair:{vertLine:{color:css('ink-3'),labelBackgroundColor:css('ink')},horzLine:{color:css('ink-3'),labelBackgroundColor:css('ink')}}
    });
    candles.applyOptions({upColor:css('good'),downColor:css('bad'),wickUpColor:css('good'),wickDownColor:css('bad'),borderVisible:false});
    if(data)marks();
  }
  function build(){
    if(chart||!LW)return;
    chart=LW.createChart($('chart'),{autoSize:true,timeScale:{timeVisible:true,secondsVisible:false,rightOffset:4},crosshair:{mode:0}});
    candles=chart.addCandlestickSeries({priceLineStyle:2});
    chart.subscribeCrosshairMove(p=>legend(p&&p.time!=null?byTime[p.time]:null));
    theme();
    new MutationObserver(theme).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme','data-safe']});
  }
  function legend(b){
    const bars=data&&data.bars;
    if(!bars||!bars.length){$('ohlc').textContent='';return}
    b=b||bars[bars.length-1];
    const i=bars.indexOf(b),prev=i>0?bars[i-1].close:b.open,ch=b.close-prev;
    $('ohlc').innerHTML=['O','H','L','C'].map((k,j)=>'<span>'+k+'<b>'+fmt([b.open,b.high,b.low,b.close][j])+'</b></span>').join('')+
      '<span class="'+tone(ch)+'">'+sign(ch)+' ('+DD.pct(prev?ch/prev*100:0)+')</span>';
  }
  function marks(){
    const col={bullish:css('good'),bearish:css('bad'),neutral:css('ink-3')};
    candles.setMarkers(data.patterns.map((p,i)=>({time:time(data,p.ts),position:p.bias==='bearish'?'aboveBar':'belowBar',
      color:col[p.bias],shape:'circle',text:String(i+1)})).sort((a,b)=>a.time<b.time?-1:a.time>b.time?1:0));
  }

  function tfs(d){
    $('tfs').innerHTML=d.tfs.map(t=>'<button data-tf="'+t.tf+'" aria-pressed="'+(t.tf===d.tf)+'" title="'+esc(t.label)+'">'+
      (t.tf==='day'?'day':esc(t.tf))+'</button>').join('');
  }
  function factors(d){
    $('factors').innerHTML=d.factors.map(f=>'<details class="factor '+f.bias+'"><summary><span>'+esc(f.name)+'</span><b>'+esc(f.label)+'</b></summary>'+
      (f.rows.length?'<ul class="pop">'+f.rows.map(r=>'<li><span>'+esc(r.k)+'</span><b class="num">'+esc(r.v)+'</b><small>'+esc(r.note)+'</small></li>').join('')+'</ul>':'')+'</details>').join('')||
      '<p class="help">Not enough bars on this timeframe.</p>';
  }
  function levels(d){
    const lv=d.levels;
    if(!lv.available){$('sr').innerHTML='<p class="help">No completed previous session in the bars.</p>';$('srMeta').textContent='';return}
    $('srMeta').textContent='classic pivots · '+lv.basis+' '+lv.session;
    const vals=lv.levels.map(l=>l.value),px=d.last;
    const lo=Math.min(...vals,px),hi=Math.max(...vals,px),span=hi-lo||1;
    const at=v=>((v-lo)/span*96+2).toFixed(2)+'%';
    let below=null,above=null;
    lv.levels.forEach(l=>{if(l.value<=px)below=l;if(l.value>px&&!above)above=l});
    const seg=below&&above?'<i class="seg" style="left:'+at(below.value)+';width:calc('+at(above.value)+' - '+at(below.value)+')"></i>':'';
    $('sr').innerHTML='<div class="track"><span class="mark num" style="left:'+at(px)+'"><b>'+fmt(px)+'</b></span>'+seg+
      lv.levels.map(l=>'<span class="tick'+(l.name==='P'?' p':'')+'" style="left:'+at(l.value)+'"><b>'+l.name+'</b><small class="num">'+fmt(l.value)+'</small></span>').join('')+'</div>';
  }
  function patterns(d){
    $('pats').innerHTML=d.patterns.map((p,i)=>'<li><span class="n">'+(i+1)+'.</span><div><b>'+esc(p.name)+'</b><small>'+(d.intraday?when(p.ts):day(p.ts))+'</small></div>'+
      '<span class="bias '+p.bias+'">'+p.bias[0].toUpperCase()+p.bias.slice(1)+'</span>'+
      '<button class="eye" data-i="'+i+'" aria-label="Show '+esc(p.name)+' on the chart" title="Show on chart"><svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/></svg></button></li>').join('')||
      '<li class="none">No pattern in the last 80 bars.</li>';
  }
  function chartData(d){
    build();
    if(!chart)return;
    byTime={};
    candles.setData(d.bars.map(b=>{const t=time(d,b.ts);byTime[t]=b;return {time:t,open:b.open,high:b.high,low:b.low,close:b.close}}));
    marks();
    const n=d.bars.length;   // open on the latest bars; the rest are a scroll away
    chart.timeScale().setVisibleLogicalRange({from:Math.max(0,n-(innerWidth<620?45:90)),to:n+3});
    legend(null);
  }
  function head(d){
    $('name').textContent=d.name===d.symbol?d.symbol:d.symbol+' · '+d.name;
    const q=d.quote;
    $('ltp').textContent=q?fmt(q.ltp):'';
    $('chg').textContent=q?sign(q.change)+' ('+DD.pct(q.change_pct)+')':'';
    $('chg').className='num '+(q?tone(q.change):'');
    $('meta').textContent=d.label+' · '+d.bars.length+' bars · '+d.source+(d.delayed?' · delayed':'');
    document.title='Delta Desk · '+d.symbol+' technical';
  }

  async function load(){
    const token=++request;
    clearTimeout(timer);
    history.replaceState(null,'','/technical?'+new URLSearchParams({s:state.symbol,tf:state.tf}));
    $('sym').value=state.symbol;
    if(fo.length)foMark();
    try{
      const d=await DD.get('/markets/ta/'+encodeURIComponent(state.symbol)+'?tf='+state.tf);
      if(token!==request)return;
      data=d;
      state.tf=d.tf;
      tfs(d);head(d);
      if(d.error){
        $('factors').innerHTML='';$('sr').innerHTML='';$('pats').innerHTML='';
        $('note').textContent='No chart for '+d.symbol+' on '+d.label.toLowerCase()+': '+d.error+'.';
        if(candles){candles.setData([]);candles.setMarkers([])}
        $('ohlc').textContent='';
        return;
      }
      $('note').textContent='Rules model v0 on the bars shown. Not investment advice.';
      factors(d);levels(d);patterns(d);chartData(d);
      if(d.intraday)timer=setTimeout(()=>{if(!document.hidden)load()},60000);
    }catch(e){
      if(token===request)$('note').textContent='Could not load '+state.symbol+'. Check the symbol and try again.';
    }
  }

  $('tfs').onclick=e=>{const b=e.target.closest('button[data-tf]');if(b&&b.dataset.tf!==state.tf){state.tf=b.dataset.tf;load()}};
  $('pats').onclick=e=>{
    const b=e.target.closest('button.eye');
    if(!b||!chart||!data)return;
    const p=data.patterns[+b.dataset.i],idx=data.bars.findIndex(x=>x.ts===p.ts);
    if(idx<0)return;
    chart.timeScale().setVisibleLogicalRange({from:Math.max(0,idx-30),to:Math.min(data.bars.length+3,idx+30)});
    legend(data.bars[idx]);
  };
  // one factor panel open at a time; a click outside or Escape closes it
  $('factors').addEventListener('toggle',e=>{if(e.target.open)$('factors').querySelectorAll('details[open]').forEach(d=>{if(d!==e.target)d.open=false})},true);
  document.addEventListener('click',e=>{if(!e.target.closest('.factor'))$('factors').querySelectorAll('details[open]').forEach(d=>d.open=false)});
  document.addEventListener('keydown',e=>{if(e.key==='Escape')$('factors').querySelectorAll('details[open]').forEach(d=>d.open=false)});
  $('pick').onsubmit=e=>{e.preventDefault();const v=$('sym').value.trim().toUpperCase();if(v){state.symbol=v;load()}};
  let typing;
  $('sym').oninput=()=>{
    clearTimeout(typing);
    const q=$('sym').value.trim();
    if(!q)return;
    typing=setTimeout(async()=>{
      try{
        const m=await DD.get('/markets/search?q='+encodeURIComponent(q));
        if(q===$('sym').value.trim())$('symbols').replaceChildren(...m.map(s=>new Option(s.name,s.key)));
      }catch{$('symbols').replaceChildren()}
    },160);
  };
  // F&O list: every stock with live derivatives, reviewed automatically every 15 days
  let fo=[];
  function foPaint(){
    const q=$('foFilter').value.trim().toUpperCase();
    const rows=q?fo.filter(s=>s.symbol.includes(q)||s.name.toUpperCase().includes(q)):fo;
    $('foList').innerHTML=rows.map(s=>'<li><a href="/technical?s='+encodeURIComponent(s.symbol)+'&tf='+state.tf+'" data-s="'+esc(s.symbol)+'"'+
      (s.symbol===state.symbol?' aria-current="true"':'')+'><b>'+esc(s.symbol)+'</b><small>'+esc(s.name)+'</small><span class="num" title="Lot size">'+s.lot+'</span></a></li>').join('')||
      '<li class="none">No match</li>';
  }
  function foMark(){
    $('foList').querySelectorAll('a').forEach(a=>a.toggleAttribute('aria-current',a.dataset.s===state.symbol));
    const cur=$('foList').querySelector('[aria-current]');
    if(cur&&innerWidth>1000){   // scroll the list only, never the page
      var box=$('foList'),b=box.getBoundingClientRect(),r=cur.getBoundingClientRect();
      if(r.top<b.top)box.scrollTop-=b.top-r.top;else if(r.bottom>b.bottom)box.scrollTop+=r.bottom-b.bottom;
    }
  }
  $('foFilter').oninput=foPaint;
  $('foList').onclick=e=>{
    const a=e.target.closest('a[data-s]');
    if(!a||e.ctrlKey||e.metaKey)return;
    e.preventDefault();
    state.symbol=a.dataset.s;
    foMark();
    load();
    if(innerWidth<=1000)$('name').scrollIntoView({behavior:'smooth'});
  };
  DD.get('/markets/fo').then(d=>{
    fo=d.stocks;
    $('foCount').textContent=d.count;
    $('foMeta').textContent='Reviewed '+(d.reviewed||'—')+' · next '+(d.next_review||'—');
    $('foMeta').title=d.source+'. The list is checked every '+d.review_days+' days because NSE revises F&O eligibility.'+
      (d.changes.length?' Last change '+d.changes[0].date+': +'+d.changes[0].added.length+' / −'+d.changes[0].removed.length+'.':'');
    foPaint();foMark();
  }).catch(()=>{$('foMeta').textContent='F&O list unavailable'});
  load();
})();
