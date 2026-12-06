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
  function planItems(){
    return [
      I('lohn','income','Lohn',{amount:5800}),
      I('miete','expense','Miete',{type:'fix', amount:1650, pay:'sub'}),
      I('kk','expense','Krankenkasse',{type:'fix', amount:420, pay:'sub'}),
      I('handy','expense','Handy',{type:'fix', amount:35, pay:'sub'}),
      I('oev','expense','ÖV-Abo',{type:'fix', amount:85, pay:'sub'}),
      I('fitness','expense','Fitness',{type:'fix', amount:70, pay:'sub'}),
      I('steuern','expense','Steuern',{type:'reserve', total:3600, period:12, due:3, pay:'bill'}),
      I('auto','expense','Versicherung Auto',{type:'reserve', total:840, period:12, due:12, pay:'bill'}),
      I('strom','expense','Strom',{type:'reserve', total:330, period:3, due:12, pay:'bill'}),
      I('sky','expense','Jahresabo Sky',{type:'reserve', total:240, period:12, due:12, pay:'sub'}),
      I('serafe','expense','Serafe',{type:'reserve', total:336, period:12, due:1, pay:'bill'}),
      I('essen','expense','Essen',{type:'flex', amount:700}),
      I('freizeit','expense','Freizeit',{type:'flex', amount:300}),
      I('kleidung','expense','Kleidung',{type:'flex', amount:120}),
      I('haushalt','expense','Haushalt',{type:'flex', amount:100}),
      I('reserve','saving','Reservenkonto',{amount:200, target:5000, isReserve:true, balance:4200}),
      I('ferien','saving','Ferien',{amount:250, target:3000}),
      I('3a','saving','Säule 3a',{amount:588, yearly:7056}),
      I('generell','saving','Generell',{amount:754})
    ];
  }
  function due(it,m){ if(it.kind!=='expense'||it.type!=='reserve') return false; var P=it.period; return (((m-it.due)%P)+P)%P===0; }
  var n=0; function bid(){ n++; return 'b'+n; }
  function bills(items,k,carried){
    var m=+k.split('-')[1];
    var out=items.filter(function(it){ return due(it,m); }).map(function(it){ return {id:bid(), item:it.id, name:it.name, amount:it.total, pay:it.pay, paid:it.pay==='sub'}; });
    return out.concat((carried||[]).filter(function(b){ return !b.paid; }));
  }
  function month(k, status, carry, items, b){
    return {v:1, id:'privat-'+k, plan:'privat', key:k, status:status, items:items, carryIn:carry, bills:b,
      start:{salary:true, bills:true, provision:null}, close:{rest:null, reserve:null}, createdAt:Date.now()};
  }
  function provSoll(items,k,b){
    var m=+k.split('-')[1], s=0;
    items.forEach(function(it){ if(it.kind==='expense'&&it.type==='reserve'){ var P=it.period; s+=r2(it.total/P)*((((m-it.due)%P)+P)%P); } });
    b.forEach(function(x){ if(!x.paid) s+=x.amount; });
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
        mo.close={rest:h.rest, reserve:{soll:soll, ist:r2(soll+h.ist), alloc:h.alloc}};
        mo.closedAt=Date.now()-(30*(3-i)+2)*86400000;
        ist=r2(soll+h.ist);
        carry=r2(Object.keys(h.rest).reduce(function(a,x){ return a+h.rest[x]; },0));
      }
      prevBills=b; months[mo.id]=mo;
    }
    return {plans:{privat:{v:1, id:'privat', name:'Privat', ready:true, items:planItems(), createdAt:Date.now()-120*86400000}}, months:months, settings:{v:1, payday:PAYDAY, theme:'system'}};
  }
  function emptySeed(){ return {plans:{}, months:{}, settings:null}; }

  var store;
  try{ store=JSON.parse(lsGet(DB_KEY)||'null'); }catch(e){ store=null; }
  if(!store){ store=(lsGet(MODE_KEY)==='empty') ? emptySeed() : seed(); lsSet(DB_KEY, JSON.stringify(store)); }
  function save(){ lsSet(DB_KEY, JSON.stringify(store)); }
  var session={user:{id:'demo-user', email:'demo@testumgebung'}};

  window.__resetDemo=function(mode){
    lsSet(MODE_KEY, mode==='empty'?'empty':'history');
    [DB_KEY,'budgetbuddy.ui','budgetbuddy.auth'].forEach(lsDel);
    location.reload();
  };

  function from(t){
    var q={_op:'select',
      select:function(){ this._op='select'; return this; }, maybeSingle:function(){ this._single=true; return this; },
      eq:function(c,v){ this._eq=v; return this; }, delete:function(){ this._op='delete'; return this; },
      upsert:function(row){ this._op='upsert'; this._row=row; return this; },
      then:function(a,b){ var self=this; return new Promise(function(r){ setTimeout(function(){ r(self._exec()); }, 60); }).then(a,b); },
      _exec:function(){
        if(t==='plans'||t==='months'){
          var tab=store[t];
          if(this._op==='select') return {data:Object.keys(tab).map(function(id){ return {id:id, data:tab[id]}; }), error:null};
          if(this._op==='upsert'){ tab[this._row.id]=this._row.data; save(); return {data:null, error:null}; }
          if(this._op==='delete'){ delete tab[this._eq]; save(); return {data:null, error:null}; }
        }
        if(t==='settings'){
          if(this._op==='select') return {data:store.settings?{data:store.settings}:null, error:null};
          if(this._op==='upsert'){ store.settings=this._row.data; save(); return {data:null, error:null}; }
        }
        return {data:null, error:null};
      }};
    return q;
  }
  window.supabase={createClient:function(){ return {from:from, auth:{
    getSession:async function(){ return {data:{session:session}, error:null}; },
    signInWithPassword:async function(){ return {data:{user:session.user, session:session}, error:null}; },
    signOut:async function(){ return {error:null}; }
  }}; }};
})();
