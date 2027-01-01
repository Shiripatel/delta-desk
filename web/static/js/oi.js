// Open interest: futures by day, calls and puts by strike, and one contract followed through five sessions.
(function(){
  DD.boot();DD.ticker();
  const $=id=>document.getElementById(id),{esc,fmt,pct}=DD;
  const p=new URLSearchParams(location.search);
  const st={s:(p.get('s')||'NIFTY50').toUpperCase(),e:p.get('e')||'',k:+p.get('k')||0,side:p.get('side')==='PE'?'PE':'CE'};
  const IX=[['NIFTY50','NIFTY 50'],['BANKNIFTY','BANK NIFTY'],['FINNIFTY','FIN NIFTY'],['MIDCPNIFTY','MIDCAP']];
  const HELP={'Long buildup':'Price up, OI up: new buyers are pushing','Short buildup':'Price down, OI up: new sellers are pushing. For an option this is writing, but time decay also lowers the price',
    'Short covering':'Price up, OI down: sellers are closing','Long unwinding':'Price down, OI down: buyers are closing','Little change':'Too small a move to read',
    'Rollover':'Around monthly expiry. The expired month is no longer listed, so this change is not complete'};
  const css=n=>getComputedStyle(document.body).getPropertyValue('--'+n).trim();
  const tone=n=>n>0?'up':n<0?'dn':'';
  const lakh=(v,sign)=>{if(v==null)return '—';const a=Math.abs(v)/1e5;return (v<0?'−':sign&&v>0?'+':'')+fmt(a,a<1?2:1)};
  const day=d=>new Date(d+'T00:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short'});
  const big=v=>v==null?'':Math.abs(v)>=1000?' (from a small base)':' ('+pct(v)+')';
  const strike=k=>fmt(k,k%1?1:0);
  let d=null,ct=null,req=0,creq=0,span=1,chart,pxChart,oiS,pxS;

  const url=()=>{const q=new URLSearchParams({s:st.s});if(st.e)q.set('e',st.e);if(st.k){q.set('k',st.k);q.set('side',st.side)}return '/oi?'+q};
  const shell=DDStocks.mount({tab:'oi',open:go});
  function go(s){Object.assign(st,{s,e:'',k:0,side:'CE'});history.pushState(null,'',url());load()}

  /* five bars, one a session: up when OI was added, down and pale when it left. Square root, so small strikes stay readable */
  function bars(days,max){const w=56/5;return '<svg viewBox="0 0 56 22" aria-hidden="true"><line x1="0" x2="56" y1="11" y2="11"/>'+days.map(([x,v],i)=>{if(!v)return '';
    const h=Math.max(1,Math.sqrt(Math.abs(v)/max)*10.5);return '<rect'+(v<0?' class="out"':'')+' x="'+((i+5-days.length)*w+1.5).toFixed(1)+'" width="'+(w-3).toFixed(1)+'" y="'+(v>0?11-h:11).toFixed(1)+'" height="'+h.toFixed(1)+'"/>'}).join('')+'</svg>'}
  function rows(days,first){return '<thead><tr><th>Day</th><th>'+first+'</th><th>Change</th><th title="Lakh shares">OI, lakh</th><th>OI change</th><th>Reading</th></tr></thead><tbody>'+[...days].reverse().map(x=>
    '<tr><td>'+day(x.date)+'</td><td>'+fmt(x.price)+'</td><td class="'+tone(x.price_pct)+'">'+pct(x.price_pct)+'</td><td>'+lakh(x.oi)+'</td><td>'+lakh(x.oi_chg,true)+(x.oi_pct==null||Math.abs(x.oi_pct)>=1000?'':' · '+pct(x.oi_pct))+'</td><td title="'+esc(HELP[x.label]||'')+'">'+esc(x.label||'—')+'</td></tr>').join('')+'</tbody>'}

  function paint(){
    $('exps').innerHTML=d.expiries.map(e=>'<button data-e="'+e+'" aria-pressed="'+(e===d.expiry)+'">'+day(e)+'</button>').join('');
    const cell=(t,v,tip)=>'<div title="'+esc(tip)+'">'+t+'<b>'+v+'</b></div>',k=v=>v==null?'—':strike(v);
    $('kpi').innerHTML=cell('Most call OI',k(d.call_wall),'Often acts as resistance. Strikes shown only')+cell('Most put OI',k(d.put_wall),'Often acts as support. Strikes shown only')+
      cell('Calls added most',k(d.call_add),'Strike with the largest rise in call OI in the last session')+cell('Puts added most',k(d.put_add),'Strike with the largest rise in put OI in the last session')+
      cell('Put/call ratio',d.pcr==null?'—':fmt(d.pcr),'Put OI divided by call OI, over the strikes shown');
    $('fut').innerHTML=rows(d.futures.days,'Price');
    $('futMeta').textContent='all expiries added up · price of the '+(d.futures.expiry?day(d.futures.expiry):'front')+' contract';
    const all=d.strikes.flatMap(x=>['ce','pe'].map(s=>x[s]).filter(Boolean)),top=Math.max(1,...all.map(x=>x.oi)),move=Math.max(1,...all.flatMap(x=>x.days.map(y=>Math.abs(y[1]||0))));
    const half=(x,s)=>{const c=x[s];if(!c)return '<span class="'+s+'"></span>';
      const o='<span class="o"><i style="width:'+(c.oi/top*100).toFixed(1)+'%"></i><u>'+lakh(c.oi)+'</u></span>',g='<span>'+lakh(span===1?c.chg:c.over.oi_chg,true)+'</span>',b=bars(c.days,move);
      return '<button type="button" class="'+s+'" data-k="'+x.strike+'" data-side="'+s.toUpperCase()+'" aria-pressed="false" title="'+esc(strike(x.strike)+(s==='ce'?' call':' put')+' · '+(c.label||'no reading')+' · 5 days '+lakh(c.over.oi_chg,true)+' lakh')+'">'+(s==='ce'?b+g+o:o+g+b)+'</button>'};
    $('span').firstElementChild.textContent=d.asof?day(d.asof):'Last day';
    let drawn=false;
    $('chain').innerHTML=d.strikes.map(x=>{let s='';if(!drawn&&x.strike>=d.spot){drawn=true;s='<div class="spot">Price '+fmt(d.spot)+'</div>'}
      return s+'<div class="cr">'+half(x,'ce')+'<span class="k">'+strike(x.strike)+'</span>'+half(x,'pe')+'</div>'}).join('');
    $('note').textContent='OI in lakh shares · options also lose value with time, so a lower price alone is not selling · as of '+(d.asof?day(d.asof):'—')+' · '+d.source+' · a reading of positions, not a forecast or advice';
    mark()}
  function mark(){document.querySelectorAll('#chain button').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.k===st.k&&b.dataset.side===st.side)))}

  /* two charts on the same hours, one scale each */
  function theme(){if(!chart)return;
    [chart,pxChart].forEach(c=>c.applyOptions({layout:{background:{type:'solid',color:css('card')},textColor:css('ink-3'),fontFamily:css('sans'),fontSize:12},grid:{vertLines:{visible:false},horzLines:{color:css('line')}}}));
    const c=css(st.side==='CE'?'s1':'s2');$('lgOi').style.background=c;oiS.applyOptions({lineColor:c,topColor:c+'33',bottomColor:c+'05'});pxS.applyOptions({color:css('ink-3')})}
  function make(id,time){return LightweightCharts.createChart($(id),{autoSize:true,handleScale:false,handleScroll:false,timeScale:{visible:time,borderVisible:false,timeVisible:true,secondsVisible:false},rightPriceScale:{borderVisible:false,minimumWidth:72,scaleMargins:{top:.1,bottom:.08}}})}
  function plot(){if(!window.LightweightCharts)return;
    const fit=()=>[chart,pxChart].forEach(c=>c.timeScale().fitContent());
    if(!chart){chart=make('oiChart',false);pxChart=make('pxChart',true);
      oiS=chart.addAreaSeries({lineWidth:2,priceLineVisible:false,priceFormat:{type:'custom',formatter:v=>fmt(v,1)+' L',minMove:.01}});pxS=pxChart.addLineSeries({lineWidth:2,priceLineVisible:false});
      new MutationObserver(theme).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme','data-safe']});new ResizeObserver(fit).observe($('oiChart'))}
    theme();oiS.setData(ct.points.map(x=>({time:x.ts+19800,value:x.oi/1e5})));pxS.setData(ct.points.map(x=>({time:x.ts+19800,value:x.price})));fit()}
  function pick(k,side,keep){st.k=k;st.side=side;if(!keep)history.replaceState(null,'',url());mark();const id=++creq;
    $('ctName').textContent=strike(k)+(side==='CE'?' call':' put');$('ctMeta').textContent=day(d.expiry)+' expiry · 30-minute';
    return DD.get('/markets/oi/'+encodeURIComponent(st.s)+'/strike?expiry='+d.expiry+'&strike='+k+'&side='+side).then(x=>{if(id!==creq)return;ct=x;plot();
      const o=x.over,last=x.days[x.days.length-1]||{};
      $('ctSum').innerHTML='<b>'+x.days.length+' sessions:</b> OI '+lakh(o.oi_chg,true)+' lakh'+big(o.oi_pct)+', price '+pct(o.price_pct)+'. <b>Last session:</b> '+esc(last.label||'no reading')+'.';
      $('ctSum').title=HELP[last.label]||'';$('ctDays').innerHTML=rows(x.days,'Price')}).catch(()=>{if(id===creq)$('ctSum').textContent='No history for this contract'})}

  function load(quiet){const id=++req;shell.show(st.s);shell.tabs('oi');
    $('ixs').innerHTML=IX.map(x=>'<button data-s="'+x[0]+'" aria-pressed="'+(x[0]===st.s)+'">'+x[1]+'</button>').join('');
    if(!quiet){$('oiBody').hidden=true;$('exps').innerHTML='';$('note').textContent='';$('msg').hidden=false;$('msg').textContent='Loading open interest…'}
    document.title='Delta Desk · '+st.s+' open interest';
    return fetch('/markets/oi/'+encodeURIComponent(st.s)+(st.e?'?expiry='+st.e:'')).then(r=>r.json()).then(x=>{if(id!==req)return;
      if(x.error||!x.strikes.length)throw Error(x.error||'No open interest for this symbol');
      d=x;$('msg').hidden=true;$('oiBody').hidden=false;paint();
      const has=d.strikes.some(r=>r.strike===st.k&&r[st.side.toLowerCase()]);
      return has?pick(st.k,st.side,true):pick(d.call_wall||d.strikes[0].strike,'CE',true)
    }).catch(e=>{if(id===req&&!quiet){$('oiBody').hidden=true;$('msg').hidden=false;$('msg').textContent=e.message}})}

  $('span').addEventListener('click',e=>{const b=e.target.closest('button');if(!b||!d)return;span=+b.dataset.n;$('span').querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));paint()});
  $('ixs').addEventListener('click',e=>{const b=e.target.closest('button');if(b&&b.dataset.s!==st.s)go(b.dataset.s)});
  $('exps').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;st.e=b.dataset.e;history.pushState(null,'',url());load()});
  $('chain').addEventListener('click',e=>{const b=e.target.closest('button');if(b)pick(+b.dataset.k,b.dataset.side)});
  window.addEventListener('popstate',()=>{const q=new URLSearchParams(location.search);Object.assign(st,{s:(q.get('s')||'NIFTY50').toUpperCase(),e:q.get('e')||'',k:+q.get('k')||0,side:q.get('side')==='PE'?'PE':'CE'});load()});
  load();setInterval(()=>{if(!document.hidden&&d)load(true)},180000);
})();
