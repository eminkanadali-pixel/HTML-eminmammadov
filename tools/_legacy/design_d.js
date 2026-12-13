/* ===== v5: sehif eleme + muraciet izleyicisi ===== */
TABS.push({id:"applied", name:"Müraciət", icon:"📋"});
CAT.applied = {i:"📋", c:"var(--acc)"};

var ST = [["",""],["cv","CV göndərdim"],["reply","Cavab gəldi"],
          ["interview","Müsahibə"],["no","İmtina"]];
function stLabel(v){ for(var i=0;i<ST.length;i++){ if(ST[i][0]===v) return ST[i][1]; } return ""; }
function stNext(v){ for(var i=0;i<ST.length;i++){ if(ST[i][0]===v) return ST[(i+1)%ST.length][0]; } return ""; }
function stOf(uid){ return local.get("status")[uid] || ""; }

var _cardA = card;
card = function(it){
  var html = _cardA(it);
  if(it.kind && it.kind.indexOf("jobs") === 0){
    var st = stOf(it.uid);
    var label = st ? stLabel(st) : "📋 Müraciət";
    html = html.replace("</article>",
      '<button class="stbtn' + (st ? " on" : "") + '" data-st="' + esc(it.uid) + '">'
      + label + '</button></article>');
  }
  return html;
};

function buildQuery(off){
  var p = new URLSearchParams();
  var kind = (state.tab === "starred" || state.tab === "applied") ? "all" : state.tab;
  p.set("kind", kind);
  if(state.q) p.set("q", state.q);
  if(state.hours) p.set("hours", state.hours);
  if(state.onlyNew) p.set("new", "1");
  if(state.onlyStar || state.tab === "starred") p.set("star", "1");
  if(state.tab === "applied") p.set("status", "1");
  p.set("limit", "60");
  p.set("offset", String(off || 0));
  return p.toString();
}

load = async function(){
  if(state.tab === "dash"){ await loadDashboard(); return; }
  state.offset = 0; state.hasMore = false;
  if(state.mode === "server"){
    try{
      var d = await apiGet("/api/items?" + buildQuery(0));
      state.items = d.items || [];
      state.hasMore = !!d.has_more;
      state.counts = d.counts || state.counts;
    }catch(e){ state.items = []; toast("Server xətası", true); }
  } else {
    var src = (state.tab === "applied")
      ? (EMBEDDED.jobs_az || []).concat(EMBEDDED.jobs_remote || [])
      : (EMBEDDED[state.tab] || []).slice();
    state.items = sortItems(src.filter(function(it){
      if(state.tab === "applied" && !stOf(it.uid)) return false;
      if(state.onlyNew && !isNew(it)) return false;
      if(state.q){
        var b = (it.title + " " + (it.company||"") + " " + (it.source||"") + " " + (it.tags||"")).toLowerCase();
        if(b.indexOf(state.q.toLowerCase()) < 0) return false;
      }
      if(state.hours){ var t = tsOf(it); if(t && (Date.now()-t) > state.hours*3600*1000) return false; }
      return true;
    }));
  }
  renderList();
};

async function loadMore(){
  if(!state.hasMore || state.mode !== "server") return;
  var btn = document.getElementById("moreBtn");
  if(btn){ btn.disabled = true; btn.textContent = "Yüklənir..."; }
  state.offset = (state.offset || 0) + 60;
  try{
    var d = await apiGet("/api/items?" + buildQuery(state.offset));
    state.items = state.items.concat(d.items || []);
    state.hasMore = !!d.has_more;
  }catch(e){ toast("Yükləmə alınmadı", true); }
  renderList();
}

function attachStatus(){
  document.querySelectorAll(".stbtn").forEach(function(b){
    b.addEventListener("click", function(e){
      e.preventDefault(); e.stopPropagation();
      var uid = b.getAttribute("data-st");
      var m = local.get("status");
      var nxt = stNext(m[uid] || "");
      if(nxt) m[uid] = nxt; else delete m[uid];
      local.set("status", m);
      if(state.mode === "server"){
        fetch(API + "/api/state", {method:"POST", headers:{"Content-Type":"application/json"},
          body: JSON.stringify({uid: uid, field: "status", value: nxt})}).catch(function(){});
      }
      b.textContent = nxt ? stLabel(nxt) : "📋 Müraciət";
      b.classList.toggle("on", !!nxt);
      toast(nxt ? ("Status: " + stLabel(nxt)) : "Status silindi");
      updateTabCounts();
    });
  });
}

renderList = function(){
  var list = document.getElementById("list");
  document.getElementById("dashboard").style.display = "none";
  list.style.display = "";
  var items = sortItems(state.items);
  var nw = items.filter(isNew).length;
  document.getElementById("statsLine").textContent =
    items.length + " nəticə · " + nw + " yeni · " + (state.hasMore ? "daha var" : "hamısı göstərilir");
  var html = items.length
    ? items.map(function(it, i){
        return card(it).replace('<div class="ico">',
          '<span class="rank">' + (i + 1) + '</span><div class="ico">');
      }).join("")
    : '<div class="empty"><span class="big">🔍</span>Nəticə yoxdur.</div>';
  if(state.hasMore){
    html += '<div style="text-align:center;margin:18px 0">'
      + '<button id="moreBtn" class="more">Daha çox yüklə ↓</button></div>';
  }
  list.innerHTML = html;
  bindCards();
  attachStatus();
  updateTabCounts();
  updateTitle(nw);
  var mb = document.getElementById("moreBtn");
  if(mb) mb.onclick = loadMore;
};

buildTabs();
load();