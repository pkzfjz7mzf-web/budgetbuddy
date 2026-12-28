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
      var q={_op:'select', _t:t, _eq:{},
        select:function(){ return this; }, maybeSingle:function(){ this._single=true; return this; },
        eq:function(c,v){ this._eq[c]=v; return this; },
        insert:function(row){ this._op='insert'; this._row=row; return this; }, update:function(row){ this._op='update'; this._row=row; return this; },
        then:function(a,b){ var s=this; return new Promise(function(r){ setTimeout(function(){ r(s._exec()); }, 20); }).then(a,b); },
        _exec:function(){
          if(window.__mockOffline || !navigator.onLine) return {data:null, error:{message:'Failed to fetch'}};
          if(!/^bb_/.test(t)) return {data:null, error:{message:'Tabelle ohne Präfix bb_: '+t}};
          if(!get(sk,null)) return {data:null, error:{message:'RLS: nicht angemeldet'}};
          var db=get('mock.db', {bb_plans:{}, bb_months:{}, bb_settings:null}), rev=get('mock.rev', {}), row=this._row;
          var one=t==='bb_settings', id=one?'me':(row&&row.id)||this._eq.id, tab=one?null:(db[t]||(db[t]={})), has=one?!!db.bb_settings:id in tab;
          function at(i){ return rev[t+':'+i]||'seed'; }
          if(this._op==='select'){
            if(one) return {data:db.bb_settings?{data:db.bb_settings, updated_at:at('me')}:null, error:null};
            return {data:Object.keys(tab).map(function(i){ return {id:i, data:tab[i], updated_at:at(i)}; }), error:null};
          }
          if(this._op==='insert' && has) return {data:null, error:{code:'23505', message:'duplicate key'}};
          if(this._op==='update'){ if(this._eq.user_id!==USER.id) return {data:null, error:{message:'ohne user_id'}}; if(!has || at(id)!==this._eq.updated_at) return {data:[], error:null}; }
          if(one) db.bb_settings=row.data; else tab[id]=row.data;
          rev[t+':'+id]=row.updated_at; put('mock.db', db); put('mock.rev', rev);
          LOG.push({op:this._op, table:t, id:id, rev:this._eq.updated_at}); return {data:[{updated_at:row.updated_at}], error:null};
        }};
      return q;
    }
    return {auth:auth, from:from};
  }
  window.supabase={createClient:createClient};
})();
