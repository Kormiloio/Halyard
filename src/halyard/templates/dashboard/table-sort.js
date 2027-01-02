(function(){
  try {
    var num = function(s){
      if(s==null) return NaN;
      s = String(s).trim();
      if(s===''||s==='—'||s==='-'||s==='n/a') return NaN;
      var m = s.replace(/[$,%\s]/g,'');
      var mult = 1;
      if(/[kK]$/.test(m)){ mult=1e3; m=m.slice(0,-1); }
      else if(/[mM]$/.test(m)){ mult=1e6; m=m.slice(0,-1); }
      else if(/[bB]$/.test(m)){ mult=1e9; m=m.slice(0,-1); }
      var v = parseFloat(m);
      return isNaN(v) ? NaN : v*mult;
    };
    var timeval = function(s){
      s = String(s||'').trim();
      var m = s.match(/(\d{1,2}):(\d{2})/);
      return m ? (parseInt(m[1],10)*60+parseInt(m[2],10)) : NaN;
    };
    var keyOf = function(td, kind){
      if(td && td.dataset && td.dataset.sortVal!=null && td.dataset.sortVal!=='')
        return parseFloat(td.dataset.sortVal);
      if(kind==='s') return td ? parseFloat(td.dataset.sev||'99') : 99;
      var txt = td ? td.textContent : '';
      if(kind==='n') return num(txt);
      if(kind==='m') return timeval(txt);
      return String(txt||'').trim().toLowerCase();
    };
    var cmp = function(a,b,kind){
      if(kind==='t'){
        if(a<b) return -1; if(a>b) return 1; return 0;
      }
      var an=(typeof a==='number'&&isNaN(a)), bn=(typeof b==='number'&&isNaN(b));
      if(an&&bn) return 0; if(an) return 1; if(bn) return -1;  // blanks last
      return a<b?-1:(a>b?1:0);
    };
    var apply = function(tbl, col, dir){
      var cols=(tbl.getAttribute('data-cols')||'').split(',');
      var kind=cols[col]; if(!kind||kind==='x') return;
      var tb=tbl.tBodies[0]; if(!tb) return;
      var rows=[].slice.call(tb.rows);
      var dec=rows.map(function(r,i){
        return {r:r,i:i,k:keyOf(r.cells[col],kind)};
      });
      dec.sort(function(x,y){
        var c=cmp(x.k,y.k,kind); return (c!==0?(dir<0?-c:c):x.i-y.i);
      });
      dec.forEach(function(d){ tb.appendChild(d.r); });
      marks(tbl,col,dir);
    };
    var marks=function(tbl,col,dir){
      var ths=tbl.tHead?tbl.tHead.rows[0].cells:[];
      for(var j=0;j<ths.length;j++){
        var th=ths[j], ind=th.querySelector('.sort-ind');
        if(!ind) continue;  // not a sortable header
        if(j===col){
          th.setAttribute('aria-sort', dir<0?'descending':'ascending');
          ind.textContent = dir<0?'▼':'▲';
        } else {
          th.setAttribute('aria-sort','none');
          ind.textContent = '⇅';
        }
      }
    };
    var origOrder = function(tbl){
      var tb=tbl.tBodies[0]; if(!tb||tbl._orig) return;
      tbl._orig=[].slice.call(tb.rows);
    };
    var restore = function(tbl){
      var tb=tbl.tBodies[0]; if(!tb||!tbl._orig) return;
      tbl._orig.forEach(function(r){ tb.appendChild(r); });
      marks(tbl,-1,1);  // clear: all headers back to neutral
    };
    var save=function(k,st){ try{ sessionStorage.setItem('halyard.sort.'+k,st);}catch(e){} };
    var load=function(k){ try{ return sessionStorage.getItem('halyard.sort.'+k);}catch(e){ return null; } };
    var init=function(tbl){
      var key=tbl.getAttribute('data-sort-key'); if(!key) return;
      var cols=(tbl.getAttribute('data-cols')||'').split(',');
      origOrder(tbl);
      var ths=tbl.tHead?tbl.tHead.rows[0].cells:[];
      for(var j=0;j<ths.length;j++){
        (function(c){
          if(!cols[c]||cols[c]==='x') return;
          var th=ths[c];
          th.setAttribute('aria-sort','none');
          th.classList.add('h-sortable');
          th.setAttribute('role','button');
          th.setAttribute('tabindex','0');
          if(!th.querySelector('.sort-ind')){
            var sp=document.createElement('span');
            sp.className='sort-ind';
            sp.setAttribute('aria-hidden','true');
            sp.textContent='⇅';
            th.appendChild(sp);
          }
          var go=function(){
            var cur=load(key)||'';
            var p=cur.split(':'), pc=parseInt(p[0],10), pd=parseInt(p[1],10);
            var dir;
            if(pc===c){ dir = pd>0 ? -1 : (pd<0 ? 0 : 1); }
            else { dir=1; }
            if(dir===0){ restore(tbl); save(key,''); }
            else { apply(tbl,c,dir); save(key, c+':'+dir); }
          };
          th.addEventListener('click',go);
          th.addEventListener('keydown',function(e){
            if(e.key==='Enter'||e.key===' '){ e.preventDefault(); go(); }
          });
        })(j);
      }
      var st=load(key);
      if(st){
        var p=st.split(':'), pc=parseInt(p[0],10), pd=parseInt(p[1],10);
        if(!isNaN(pc)&&!isNaN(pd)&&pd!==0) apply(tbl,pc,pd);
      }
    };
    var boot=function(){
      var tbls=document.querySelectorAll('table[data-sortable]');
      for(var i=0;i<tbls.length;i++) init(tbls[i]);
    };
    window.HalyardBootTables = boot;
    if(document.readyState!=='loading') boot();
    else document.addEventListener('DOMContentLoaded', boot);
  } catch(e){}
})();
