/* The stock shell shared by the stock page and Technical: the F&O list on the left (grouped by sector, one line per
   stock), the head (name, price, lot, watchlist) and the tab strip. Prices are asked for only for lines in view.
   DDStocks.mount({tab, open(symbol), quote(q)}) -> {show(symbol, name, lot)} */
window.DDStocks=(function(){
  const $=id=>document.getElementById(id),esc=DD.esc,fmt=DD.fmt;
  const TABS=[['overview','Overview'],['technical','Technical'],['oi','OI'],['financials','Financials'],['statistics','Statistics'],['dividends','Dividends'],['history','History'],['profile','Profile']];
  const tone=n=>n>0?'up':n<0?'dn':'';
  const url=(s,tab)=>tab==='technical'||tab==='oi'?'/'+tab+'?s='+encodeURIComponent(s):'/analysis#'+encodeURIComponent(s)+'/3m/'+tab;
  function mount(o){
    let fo=[],px={},current='',asking=false,scrolling;
    const list=$('foList'),box=$('foFilter');
    $('foMeta').textContent='Loading…';
    const cells=s=>{const q=px[s]&&px[s].ltp!=null?px[s]:null;return '<span class="num c '+(q?tone(q.change_pct):'')+'">'+(q?DD.pct(q.change_pct):'')+'</span><span class="num">'+(q?fmt(q.ltp):'')+'</span>'};
    const line=s=>'<a href="'+esc(url(s.symbol,o.tab==='technical'||o.tab==='oi'?o.tab:'overview'))+'" data-s="'+esc(s.symbol)+'" title="'+esc(s.name)+' · lot '+s.lot+'"'+
      (s.symbol===current?' aria-current="true"':'')+'><b>'+esc(s.symbol)+'</b>'+cells(s.symbol)+'</a>';
    const typed=()=>box.value.trim().toUpperCase();
    const found=q=>fo.filter(s=>s.symbol.includes(q)||s.name.toUpperCase().includes(q)).sort((a,b)=>b.symbol.startsWith(q)-a.symbol.startsWith(q));
    function paint(){
      const q=typed();
      if(q){
        list.innerHTML=found(q).map(line).join('')||'<p class="none">Not in F&O. Press Enter to open '+esc(q)+'.</p>';
        list.scrollTop=0;
      }else{
        const by={};
        fo.forEach(s=>(by[s.sector||'Other']=by[s.sector||'Other']||[]).push(s));
        list.innerHTML=Object.keys(by).sort((a,b)=>(a==='Other')-(b==='Other')||by[b].length-by[a].length).map(k=>
          '<details'+(by[k].some(s=>s.symbol===current)?' open':'')+'><summary>'+esc(k)+' <span class="num">'+by[k].length+'</span></summary>'+by[k].map(line).join('')+'</details>').join('');
        mark();
      }
      prices();
    }
    function mark(){
      list.querySelectorAll('a').forEach(a=>a.dataset.s===current?a.setAttribute('aria-current','true'):a.removeAttribute('aria-current'));
      const cur=list.querySelector('[aria-current]');
      if(!cur)return;
      const g=cur.closest('details');if(g)g.open=true;
      // scroll the list only, never the page; 28px is the sector line that stays on top
      const b=list.getBoundingClientRect(),r=cur.getBoundingClientRect();
      if(r.top<b.top+28)list.scrollTop-=b.top+28-r.top;else if(r.bottom>b.bottom)list.scrollTop+=r.bottom-b.bottom;
    }
    const every=()=>window.__live?1900:60000;
    function head(){
      const q=px[current];
      if(!q||q.ltp==null)return;
      $('ltp').textContent=fmt(q.ltp);
      $('chg').textContent=(q.change>0?'+':'')+fmt(q.change)+' ('+DD.pct(q.change_pct)+')';
      $('chg').className='num '+tone(q.change);
      if(o.quote)o.quote(q);
    }
    async function prices(){
      if(asking||document.hidden)return;
      const b=list.getBoundingClientRect(),now=Date.now(),stale=s=>!px[s]||now-px[s].at>=(px[s].ltp==null?60000:every());
      const seen=[...list.querySelectorAll('a')].filter(a=>{if(a.closest('details:not([open])'))return false;const r=a.getBoundingClientRect();return r.height&&r.bottom>b.top&&r.top<b.bottom}).map(a=>a.dataset.s);
      const want=[...new Set([current,...seen])].filter(s=>s&&stale(s)).slice(0,50);
      if(!want.length)return;
      asking=true;
      let ok=false;
      try{
        const got=await DD.get('/markets/quotes?symbols='+encodeURIComponent(want.join(',')));
        ok=true;
        want.forEach(s=>{px[s]={...(got[s]||{ltp:null}),at:now}});
        // change the numbers in place: replacing a line under the pointer would lose the click
        list.querySelectorAll('a').forEach(a=>{const q=got[a.dataset.s];if(!q)return;const c=a.querySelectorAll('span');
          c[0].textContent=DD.pct(q.change_pct);c[0].className='num c '+tone(q.change_pct);c[1].textContent=fmt(q.ltp)});
        if(want.includes(current))head();
      }catch{}
      asking=false;
      if(ok&&!window.__live)prices();   // lines scrolled into view meanwhile
    }
    const go=s=>{box.value='';box.blur();if(document.activeElement)document.activeElement.blur();if(s!==current||(o.again&&o.again()))o.open(s);else paint();window.scrollTo(0,0)};
    list.addEventListener('scroll',()=>{clearTimeout(scrolling);scrolling=setTimeout(prices,150)});
    list.addEventListener('toggle',prices,true);
    list.addEventListener('click',e=>{const a=e.target.closest('a[data-s]');if(!a||e.ctrlKey||e.metaKey||e.shiftKey)return;e.preventDefault();go(a.dataset.s)});
    box.addEventListener('input',paint);
    box.addEventListener('keydown',e=>{
      if(e.key==='Escape'){box.value='';paint()}
      if(e.key!=='Enter'||!typed())return;
      const q=typed(),hit=found(q)[0];
      go(hit?hit.symbol:q);
    });
    (function loop(){setTimeout(()=>{prices();loop()},window.__live?2000:15000)})();
    document.addEventListener('visibilitychange',prices);
    DD.get('/markets/fo').then(d=>{
      fo=d.stocks;
      $('foMeta').textContent=d.count+' stocks · next review '+(d.next_review||'—');
      $('foMeta').title='Last reviewed '+(d.reviewed||'—')+' from '+d.source+'. Checked every '+d.review_days+' days because NSE revises F&O eligibility.'+
        (d.changes.length?' Last change '+d.changes[0].date+': +'+d.changes[0].added.length+' / −'+d.changes[0].removed.length+'.':'');
      paint();lot();
    }).catch(()=>{$('foMeta').textContent='F&O list unavailable'});

    const lot=()=>{const s=fo.find(x=>x.symbol===current);$('lot').textContent=s?'Lot '+s.lot:''};
    const star=()=>DD.watchState(current).then(st=>{$('wlAdd').textContent=st.has?'✓ '+st.list:'+ Watchlist';$('wlAdd').setAttribute('aria-pressed',String(st.has))}).catch(()=>{});
    $('wlAdd').onclick=()=>DD.watch(current).then(star).catch(e=>DD.toast('Not saved: '+e.message));
    document.addEventListener('dd:watchlist',star);
    return {
      show(symbol,name){
        if(symbol!==current){
          current=symbol;
          $('ltp').textContent=$('chg').textContent='';
          star();
          if(fo.length)paint();else prices();
          head();lot();
        }
        $('name').innerHTML=esc(symbol)+(name&&name!==symbol?'<small>'+esc(name)+'</small>':'');
      },
      tabs(tab){
        $('stockTabs').innerHTML=TABS.map(t=>'<a href="'+esc(url(current,t[0]))+'" data-tab="'+t[0]+'"'+(t[0]===tab?' aria-current="page"':'')+'>'+t[1]+'</a>').join('');
      }
    };
  }
  return {mount};
})();
