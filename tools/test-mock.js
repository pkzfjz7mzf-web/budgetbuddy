/* Simuliertes Supabase für tools/test_app.py (ersetzt vendor/supabase.js im Testordner).
   Prüft nebenbei die Regeln des geteilten Projekts: nur Tabellen mit Präfix bb_, Abmelden nur lokal.
   Der «Server» liegt in localStorage unter mock.* (gleiche Adresse wie die App im Test, nie in echt). */
(function(){
  var LOG=[];
  window.__mockLog=LOG;
  window.__mockOffline=false;
  function get(k,d){ try{ var v=localStorage.getItem(k); return v==null?d:JSON.parse(v); }catch(e){ return d; } }
  function put(k,v){ localStorage.setItem(k, JSON.stringify(v)); }
  var USER={id:'11111111-1111-1111-1111-111111111111', email:'aaron@example.ch'};
  function createClient(url, key, opts){
    var sk=(opts&&opts.auth&&opts.auth.storageKey)||'sb-default-auth';
    LOG.push({op:'createClient', storageKey:sk});
    var auth={
      getSession:async function(){ return {data:{session:get(sk,null)}, error:null}; },
      signInWithPassword:async function(c){
        if(window.__mockOffline || !navigator.onLine) return {data:null, error:{message:'offline'}};
        if(c.password!=='pw123') return {data:{user:null,session:null}, error:{message:'Invalid login credentials'}};
        var s={user:USER, access_token:'t'}; put(sk,s); return {data:{user:USER, session:s}, error:null};
      },
      signOut:async function(o){ LOG.push({op:'signOut', scope:o&&o.scope}); put('mock.lastSignOutScope', (o&&o.scope)||'global'); localStorage.removeItem(sk); return {error:null}; }
    };
    function from(t){
      LOG.push({op:'from', table:t});
      var q={_op:'select', _t:t,
        select:function(){ return this; }, maybeSingle:function(){ this._single=true; return this; },
        upsert:function(row, o){ this._op='upsert'; this._row=row; this._oc=o&&o.onConflict; return this; },
        then:function(a,b){ var s=this; return new Promise(function(r){ setTimeout(function(){ r(s._exec()); }, 20); }).then(a,b); },
        _exec:function(){
          if(window.__mockOffline || !navigator.onLine) return {data:null, error:{message:'Failed to fetch'}};
          if(!/^bb_/.test(t)) return {data:null, error:{message:'Tabelle ohne Präfix bb_: '+t}};
          if(!get(sk,null)) return {data:null, error:{message:'RLS: nicht angemeldet'}};
          var db=get('mock.db', {bb_plans:{}, bb_months:{}, bb_settings:null});
          if(t==='bb_settings'){
            if(this._op==='select') return {data:db.bb_settings?{data:db.bb_settings}:null, error:null};
            db.bb_settings=this._row.data; put('mock.db', db); LOG.push({op:'upsert', table:t, onConflict:this._oc}); return {data:null, error:null};
          }
          var tab=db[t]||(db[t]={});
          if(this._op==='select') return {data:Object.keys(tab).map(function(id){ return {id:id, data:tab[id]}; }), error:null};
          tab[this._row.id]=this._row.data; put('mock.db', db); LOG.push({op:'upsert', table:t, id:this._row.id, onConflict:this._oc}); return {data:null, error:null};
        }};
      return q;
    }
    return {auth:auth, from:from};
  }
  window.supabase={createClient:createClient};
})();
