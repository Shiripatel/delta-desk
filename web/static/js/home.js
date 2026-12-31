/* Home: your list, the index and the news on one screen, then the AI scores and how they have done. */
(function(){
  const $=id=>document.getElementById(id),{fmt,pct,esc,cls,get}=DD;
  const link=s=>'/analysis#'+encodeURIComponent(s)+'/3m';
  const css=n=>getComputedStyle(document.body).getPropertyValue('--'+n).trim();
  const press=(box,b)=>box.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));
  let index='NIFTY50',range='1d',mode='short',limit=10;
  DD.boot();

  /* quote lines. The same symbols: change the numbers in place, so a click during an update is not lost */
  function lines(box,rows,empty){
    const now=[...box.querySelectorAll('a.q')];
    if(!rows.length){box.innerHTML='<p class="none">'+empty+'</p>';return}
    if(now.length!==rows.length||rows.some((r,i)=>now[i].dataset.s!==r.s))
      box.innerHTML=rows.map(r=>'<a class="q" data-s="'+esc(r.s)+'" href="'+link(r.s)+'" title="'+esc(r.name)+'"><b>'+esc(r.label||r.s)+'</b><span></span><span></span></a>').join('');
    box.querySelectorAll('a.q').forEach((a,i)=>{const q=rows[i].q,c=a.querySelectorAll('span');
      c[0].className='num c '+(q?cls(q.change_pct):'');c[0].textContent=q?pct(q.change_pct):'—';c[1].className='num';c[1].textContent=q?fmt(q.ltp,rows[i].d):'—'});
  }

  function mine(){return get('/markets/watchlist').then(d=>{const n=DD.wlActive(d.lists);$('wlName').textContent=n||'Watchlist';
    lines($('wl'),(d.lists[n]||[]).slice(0,12).map(r=>({s:r.key,name:r.name,q:r.quote})),'Press Ctrl K to find a stock and add it')}).catch(()=>{})}
  const WORLD=['SPX','NDX','N225','HSI','GOLD','SILVER','BRENT','USDINR','BTC'];
  function world(){return get('/markets/indicators').then(d=>{const by=Object.fromEntries(d.map(r=>[r.key,r]));
    lines($('world'),WORLD.filter(k=>by[k]).map(k=>({s:k,label:by[k].name,name:by[k].name,q:by[k].quote,d:by[k].decimals})),'No data')}).catch(()=>{})}

  /* the index: price, breadth, movers and sectors all come from one call */
  function board(){const ix=index;return get('/markets/index/'+ix).then(d=>{if(ix!==index)return;const q=d.quote;
    $('ixLtp').href=link(ix);$('ixLtp').textContent=q?fmt(q.ltp):'—';
    $('ixChg').textContent=q?(q.change>0?'+':'')+fmt(q.change)+' ('+pct(q.change_pct)+')':'';$('ixChg').className='num '+(q?cls(q.change_pct):'');
    $('ixHl').textContent=q?'Low '+fmt(q.low)+' · High '+fmt(q.high):'';
    const st=d.constituents.filter(c=>c.quote).sort((a,b)=>b.quote.change_pct-a.quote.change_pct),up=st.filter(c=>c.quote.change_pct>0),dn=st.filter(c=>c.quote.change_pct<0);
    $('adv').textContent=up.length+' up';$('dec').textContent=dn.length+' down';
    $('advBar').style.width=(up.length+dn.length?up.length/(up.length+dn.length)*100:50).toFixed(1)+'%';
    const row=c=>({s:c.symbol,name:c.name,q:c.quote});
    lines($('gain'),up.slice(0,5).map(row),'None up');lines($('lose'),dn.slice(-5).reverse().map(row),'None down');
    const by={};st.forEach(c=>{const g=by[c.sector]||(by[c.sector]={w:0,m:0});g.w+=c.weight||1;g.m+=(c.weight||1)*c.quote.change_pct});
    const secs=Object.entries(by).map(([n,g])=>[n,g.m/g.w]).sort((a,b)=>b[1]-a[1]),max=Math.max(.5,...secs.map(x=>Math.abs(x[1]))),half=Math.ceil(secs.length/2);
    const bar=([n,v])=>'<div class="sec"><span>'+esc(n)+'</span><div class="sb"><i class="'+(v<0?'dn':'up')+'" style="width:'+(Math.abs(v)/max*50).toFixed(1)+'%"></i></div><span class="num '+cls(v)+'">'+pct(v)+'</span></div>';
    $('sectors').innerHTML='<div>'+secs.slice(0,half).map(bar).join('')+'</div><div>'+secs.slice(half).map(bar).join('')+'</div>';
  }).catch(()=>{})}

  let chart,area;
  function theme(){if(!chart)return;
    chart.applyOptions({layout:{background:{type:'solid',color:css('card')},textColor:css('ink-3'),fontFamily:css('sans'),fontSize:12},grid:{vertLines:{visible:false},horzLines:{color:css('line')}}});
    area.applyOptions({lineColor:css('s1'),topColor:css('s1')+'22',bottomColor:css('s1')+'00'})}
  let shown='';
  function plot(){const ix=index,r=range;return get('/markets/bars?symbol='+ix+'&range='+r).then(d=>{if(ix!==index||r!==range||!window.LightweightCharts)return;
    if(!chart){chart=LightweightCharts.createChart($('ixChart'),{autoSize:true,rightPriceScale:{borderVisible:false},timeScale:{borderVisible:false,timeVisible:true,secondsVisible:false},handleScale:false,handleScroll:false});
      area=chart.addAreaSeries({lineWidth:2,priceLineVisible:false});theme();new MutationObserver(theme).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme','data-safe']});
      new ResizeObserver(()=>chart.timeScale().fitContent()).observe($('ixChart'))}
    const bars=r==='1mo'?d.bars.slice(-22):d.bars,at=new Map(bars.map(b=>[Math.floor(b.ts)+19800,b.close]));   // shown in IST
    area.setData([...at].sort((a,b)=>a[0]-b[0]).map(([time,value])=>({time,value})));
    if(shown!==ix+r){shown=ix+r;chart.timeScale().fitContent()}}).catch(()=>{})}

  function news(){return get('/news/feed?limit=14').then(d=>{
    const today=new Date(Date.now()+19800e3).toISOString().slice(0,10),html=d.entries.map(h=>{const t=new Date((h.ts+19800)*1000).toISOString();
      return '<a class="nw" href="/news#'+esc(h.id)+'" title="'+esc(h.title)+'"><span class="num">'+(t.slice(0,10)===today?t.slice(11,16):t.slice(8,10)+'/'+t.slice(5,7))+'</span><span class="'+esc(h.impact)+'">'+(h.impact==='good'?'Good':h.impact==='bad'?'Bad':'–')+'</span><b>'+esc(h.title)+'</b></a>'}).join('');
    if($('news').dataset.html!==html){$('news').innerHTML=html||'<p class="none">No headlines</p>';$('news').dataset.html=html}}).catch(()=>{})}

  /* AI scores, always with what past scores led to */
  const radar=DDAI.radar({svg:'rdSvg',box:'rdBox',tip:'rdTip',play:'rdPlay',scrub:'rdScrub',day:'rdDay',index:index,days:5,trails:true,
    onFrame:(f,i,d)=>{const n=[0,0,0];f.points.forEach(p=>n[p.score>=7?0:p.score>=4?1:2]++);['zBuy','zHold','zSell'].forEach((k,j)=>{$(k).textContent=n[j]});
      $('rdMeta').textContent=f.points.length+' stocks · '+(f.asof||'')}});
  const rank=DDAI.ranking({head:'aiHead',body:'aiBody',meta:'aiMeta',index:index,limit:limit,onData:d=>{$('aiMeta').textContent=d.entries.length+' of '+d.count}});
  const track=DDAI.track({head:'trHead',body:'trBody',meta:'trMeta',index:index,onData:d=>{
    const h=(d.horizons||[]).slice(-1)[0],u=d.unit||'sessions',up=x=>x&&x[h]&&x[h].up!=null?fmt(x[h].up,0)+' %':'—';
    $('rec').innerHTML='<span>Higher '+h+' '+u+' later:</span>'+(d.zones||[]).map(z=>'<span>score '+z.lo+'–'+z.hi+' <b class="num">'+up(z.h)+'</b></span>').join('')+'<span>all stocks <b class="num">'+up(d.base)+'</b></span>'}});
  function scores(){$('rec').textContent='checking the record…';radar.load(index,mode);rank.load(index,limit,mode);track.load(index,mode)}

  $('ixTabs').addEventListener('click',e=>{const b=e.target.closest('button');if(!b||b.dataset.ix===index)return;index=b.dataset.ix;press($('ixTabs'),b);board();plot();scores()});
  $('range').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;range=b.dataset.r;press($('range'),b);plot()});
  $('rdMode').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;mode=b.dataset.mode;press($('rdMode'),b);scores()});
  $('more').addEventListener('click',()=>{limit=limit===10?1000:10;$('more').textContent=limit===10?'Show all':'Show top 10';rank.load(index,limit,mode)});

  DD.ticker({});
  (function quotes(){(document.hidden?Promise.resolve():Promise.all([mine(),world(),board()])).then(()=>setTimeout(quotes,window.__live?2000:10000))})();
  plot();news();scores();
  setInterval(()=>{if(!document.hidden){news();if(range==='1d')plot()}},60000);
})();
