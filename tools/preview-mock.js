/* Testumgebung: ersetzt Supabase durch eine Demo-Datenbank im Browser.
   Wird nur in die Vorschau (claude.ai-Artefakt) eingebaut, nie in die echte App.
   Zwei Startzustände: «Mit Verlauf» (drei abgeschlossene Monate, aktueller Monat läuft) und «Neu einrichten» (leer). */
window.BB_CONFIG = { supabaseUrl: 'https://demo.invalid', supabaseKey: 'demo' };
(function(){
  var DB_KEY = 'budgetbuddy.preview.db', MODE_KEY = 'budgetbuddy.preview.mode', TODAY_KEY = 'budgetbuddy.preview.today';
  var mem = {};
  function lsGet(k){ try{ return localStorage.getItem(k); }catch(e){ return mem[k]==null?null:mem[k]; } }
  function lsSet(k,v){ try{ localStorage.setItem(k,v); }catch(e){ mem[k]=v; } }
  function lsDel(k){ try{ localStorage.removeItem(k); }catch(e){} delete mem[k]; }

  /* Simuliertes Datum: verschiebt die Uhr der ganzen Seite. Die Daten bleiben erhalten («Zeitreise»). */
  var RealDate = Date, fake = lsGet(TODAY_KEY);
  if(fake && /^\d{4}-\d{2}-\d{2}$/.test(fake)){
    var fp = fake.split('-').map(Number), rn = new RealDate();
    var off = new RealDate(fp[0], fp[1]-1, fp[2], rn.getHours(), rn.getMinutes(), rn.getSeconds()) - rn;
    var FakeDate = function(){
      if(!(this instanceof FakeDate)) return new RealDate(RealDate.now()+off).toString();
      if(arguments.length===0) return new RealDate(RealDate.now()+off);
      return new (Function.prototype.bind.apply(RealDate, [null].concat([].slice.call(arguments))))();
    };
    FakeDate.prototype = RealDate.prototype;
    FakeDate.now = function(){ return RealDate.now()+off; };
    FakeDate.UTC = RealDate.UTC; FakeDate.parse = RealDate.parse;
    window.Date = FakeDate;
  }
  window.__todayISO = function(){ var d=new Date(); return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0'); };
  window.__isFakeToday = function(){ return !!fake; };
  window.__setToday = function(v){ if(v) lsSet(TODAY_KEY, v); else lsDel(TODAY_KEY); location.reload(); };

  function key(y,m){ return y+'-'+String(m).padStart(2,'0'); }
  function add(k,n){ var p=k.split('-').map(Number), t=p[0]*12+(p[1]-1)+n; return key(Math.floor(t/12), t%12+1); }
  function r2(n){ return Math.round(n*100)/100; }
  var PAYDAY = 25;
  function curKey(){ var d=new Date(), k=key(d.getFullYear(), d.getMonth()+1); return d.getDate()>=PAYDAY ? add(k,1) : k; }

  function I(id,kind,name,o){ var it={id:id, kind:kind, name:name}; for(var k in o) it[k]=o[k]; return it; }
  function accounts(){
    return [
      {id:'a_haupt', name:'Hauptkonto'},
      {id:'a_rueck', name:'Rückstellungen'},
      {id:'a_reserve', name:'Notgroschen', target:10000, balance:4200},
      {id:'a_ferien', name:'Ferien', target:3000},
      {id:'a_revolut', name:'Revolut'},
      {id:'a_3a', name:'Säule 3a'}
    ];
  }
  function planItems(){
    var nextM=+add(curKey(),1).split('-')[1];
    var list=[
      I('lohn','income','Lohn',{amount:5800, account:'a_haupt'}),
      I('miete','expense','Miete',{type:'fix', amount:1650, pay:'auto', account:'a_haupt'}),
      I('kk','expense','Krankenkasse',{type:'fix', amount:420, pay:'manual', account:'a_haupt'}),
      I('handy','expense','Handy',{type:'fix', amount:35, pay:'auto', account:'a_haupt'}),
      I('oev','expense','ÖV-Abo',{type:'fix', amount:85, pay:'auto', account:'a_revolut'}),
      I('fitness','expense','Fitness',{type:'reserve', total:1270, period:12, due:nextM, pay:'manual'}),
      I('steuern','expense','Steuern',{type:'reserve', total:3600, period:12, due:3, pay:'manual'}),
      I('auto','expense','Versicherung Auto',{type:'reserve', total:840, period:12, due:12, pay:'manual'}),
      I('strom','expense','Strom',{type:'reserve', total:330, period:3, due:12, pay:'manual'}),
      I('sky','expense','Jahresabo Sky',{type:'reserve', total:240, period:12, due:12, pay:'auto'}),
      I('serafe','expense','Serafe',{type:'reserve', total:336, period:12, due:1, pay:'manual'}),
      I('essen','expense','Essen',{type:'flex', amount:700, account:'a_revolut'}),
      I('freizeit','expense','Freizeit',{type:'flex', amount:300, account:'a_revolut', split:{amount:50, account:'a_haupt'}}),
      I('kleidung','expense','Kleidung',{type:'flex', amount:120, account:'a_revolut'}),
      I('haushalt','expense','Haushalt',{type:'flex', amount:100, account:'a_revolut'}),
      I('reserve','saving','Notgroschen',{amount:200, account:'a_reserve'}),
      I('ferien','saving','Ferien',{amount:250, account:'a_ferien'}),
      I('3a','saving','Säule 3a',{type:'fix', amount:588, yearly:7056, account:'a_3a'}),
      I('3b','saving','3b',{type:'reserve', total:2400, period:12, due:12, pay:'manual'}),
      I('generell','saving','Generell',{type:'fix', amount:0, account:'a_haupt'})
    ];
    /* «Generell» nimmt den Rest auf, damit die Vorlage auf CHF 0.00 aufgeht. */
    var mo=function(it){ return it.type==='reserve' ? r2(it.total/it.period) : it.amount; }, inc=0, out=0;
    list.forEach(function(it){ if(it.kind==='income') inc+=mo(it); else if(it.id!=='generell') out+=mo(it); });
    list[list.length-1].amount=r2(inc-out);
    return list;
  }
  function due(it,m){ if(it.type!=='reserve') return false; var P=it.period; return (((m-it.due)%P)+P)%P===0; }
  var n=0; function bid(){ n++; return 'b'+n; }
  function bills(items,k,carried){
    var m=+k.split('-')[1], out=[];
    items.forEach(function(it){
      if(due(it,m)) out.push({id:bid(), item:it.id, name:it.name, amount:it.total, pay:it.pay, src:'reserve', paid:it.pay==='auto', netted:true});
      else if(it.kind==='expense' && it.type==='fix' && it.pay==='manual') out.push({id:bid(), item:it.id, name:it.name, amount:it.amount, pay:'manual', src:'fix', paid:false});
    });
    return out.concat((carried||[]).filter(function(b){ return !b.paid && b.pay!=='auto'; }));
  }
  function month(k, status, carry, items, b){
    return {v:1, id:'privat-'+k, plan:'privat', key:k, status:status, items:items, carryIn:carry, bills:b,
      start:{salary:true, bills:true, transfers:true, sent:{a_rueck:true, a_reserve:true, a_ferien:true, a_revolut:true, a_3a:true}, provision:null}, close:{rest:null, reserve:null}, createdAt:Date.now()};
  }
  function provSoll(items,k,b){
    var m=+k.split('-')[1], s=0;
    items.forEach(function(it){ if(it.type==='reserve'){ var P=it.period; s+=r2(it.total/P)*((((m-it.due)%P)+P)%P); } });
    b.forEach(function(x){ if(!x.paid && x.pay!=='auto' && x.src==='reserve' && !x.netted) s+=x.amount; });
    return r2(s);
  }
  function seed(){
    var cur=curKey(), months={}, carry=0, ist=4200, prevBills=[];
    var hist=[
      {rest:{essen:35, freizeit:0, kleidung:120, haushalt:15}, ist:-45, alloc:[{to:'Essen', amount:45}]},
      {rest:{essen:60, freizeit:25, kleidung:0, haushalt:0}, ist:0, alloc:[]},
      {rest:{essen:0, freizeit:0, kleidung:80, haushalt:20}, ist:-65, alloc:[{to:'Freizeit', amount:40},{to:'Sonstiges', amount:25}]}
    ];
    for(var i=0;i<4;i++){
      var k=add(cur, i-3), items=JSON.parse(JSON.stringify(planItems()));
      if(carry>0){ items.forEach(function(it){ if(it.id==='generell') it.amount=r2(it.amount+carry); }); }
      var b=bills(items,k,prevBills);
      var mo=month(k, i<3?'closed':'active', carry, items, b);
      mo.start.provision={soll:provSoll(items,k,b), ist:provSoll(items,k,b)};
      mo.startedAt=Date.now()-(30*(3-i)+9)*86400000;
      if(i<3){
        b.forEach(function(x){ x.paid=true; });
        var h=hist[i], soll=r2(ist+200);
        mo.close={rest:h.rest, reserve:{account:'a_reserve', soll:soll, ist:r2(soll+h.ist), alloc:h.alloc}};
        mo.closedAt=Date.now()-(30*(3-i)+2)*86400000;
        ist=r2(soll+h.ist);
        carry=r2(Object.keys(h.rest).reduce(function(a,x){ return a+h.rest[x]; },0));
      }
      prevBills=b; months[mo.id]=mo;
    }
    return {plans:{privat:{v:1, id:'privat', name:'Privat', ready:true, accountsSet:true, accounts:accounts(), roles:{salary:'a_haupt', provision:'a_rueck', reserve:'a_reserve'}, items:planItems(), notes:[{id:'n1', key:add(cur,1), text:'Zahnarzt CHF 300 einplanen', done:false}], createdAt:Date.now()-120*86400000}}, months:months, settings:{v:1, payday:PAYDAY, theme:'system'}};
  }
  function emptySeed(){ return {plans:{}, months:{}, settings:null}; }

  var store;
  try{ store=JSON.parse(lsGet(DB_KEY)||'null'); }catch(e){ store=null; }
  if(!store){ store=(lsGet(MODE_KEY)==='empty') ? emptySeed() : seed(); lsSet(DB_KEY, JSON.stringify(store)); }
  function save(){ lsSet(DB_KEY, JSON.stringify(store)); }
  var session={user:{id:'demo-user', email:'demo@testumgebung'}};

  window.__resetDemo=function(mode){
    lsSet(MODE_KEY, mode==='empty'?'empty':'history');
    [DB_KEY,'budgetbuddy.ui','budgetbuddy.auth','budgetbuddy.pending','budgetbuddy.cache'].forEach(lsDel);
    location.reload();
  };

  /* Wie Supabase mit updated_at: Ändern geht nur, wenn der Filter noch passt. Ein Stand pro Dokument in store.rev. */
  function from(t){
    var key=t.replace(/^bb_/,''), rev=store.rev=store.rev||{};
    var q={_op:'select', _eq:{},
      select:function(){ return this; }, maybeSingle:function(){ this._single=true; return this; },
      eq:function(c,v){ this._eq[c]=v; return this; },
      insert:function(row){ this._op='insert'; this._row=row; return this; }, update:function(row){ this._op='update'; this._row=row; return this; },
      then:function(a,b){ var self=this; return new Promise(function(r){ setTimeout(function(){ r(self._exec()); }, 60); }).then(a,b); },
      _exec:function(){
        var row=this._row, one=key==='settings', id=one ? 'me' : (row && row.id) || this._eq.id, k=key+':'+id, has=one ? !!store.settings : !!(store[key] && store[key][id]);
        function at(i){ return rev[key+':'+i] || (rev[key+':'+i]='seed'); }
        if(this._op==='select'){ if(one) return {data:store.settings?{data:store.settings, updated_at:at('me')}:null, error:null};
          return {data:Object.keys(store[key]).map(function(i){ return {id:i, data:store[key][i], updated_at:at(i)}; }), error:null}; }
        if(this._op==='insert' && has) return {data:null, error:{code:'23505', message:'duplicate key'}};
        if(this._op==='update' && (!has || at(id)!==this._eq.updated_at)) return {data:[], error:null};
        if(one) store.settings=row.data; else store[key][id]=row.data;
        rev[k]=row.updated_at+'#'+Math.random().toString(36).slice(2,6); save(); return {data:[{updated_at:rev[k]}], error:null};
      }};
    return q;
  }
  window.supabase={createClient:function(){ return {from:from, auth:{
    getSession:async function(){ return {data:{session:session}, error:null}; },
    signInWithPassword:async function(){ return {data:{user:session.user, session:session}, error:null}; },
    signOut:async function(){ return {error:null}; }
  }}; }};
})();
