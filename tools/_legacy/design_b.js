/* ===== v3 dashboard + toast ===== */
function statCard(n,label,icon,color){
  return '<div class="stat" style="--c:' + color + '"><div class="n">' + n + '</div>'
    + '<div class="l"><span class="ico">' + icon + '</span> ' + label + '</div></div>';
}

async function loadDashboard(){
  document.getElementById("list").style.display = "none";
  var dash = document.getElementById("dashboard");
  dash.style.display = "";
  var stats = EMBEDDED.stats || [], runs = EMBEDDED.runs || [];
  if(state.mode === "server"){
    try{
      var d = await apiGet("/api/stats");
      stats = d.stats || []; runs = d.runs || [];
      state.counts = d.counts || state.counts;
    }catch(e){}
  }
  var c = state.counts;
  function g(k){ return (c[k] || {}).total || 0; }
  function nw(k){ return (c[k] || {})["new"] || 0; }
  var total = Object.keys(c).reduce(function(s,k){ return s + g(k); }, 0);
  var newAll = Object.keys(c).reduce(function(s,k){ return s + nw(k); }, 0);

  var html = '<div class="grid">'
    + statCard(total, "bazada elan", "🗂", "var(--acc)")
    + statCard(newAll, "son yeniləmədə yeni", "✨", "var(--new)")
    + statCard(g("jobs_az"), "yerli vakansiya", "💼", "var(--c-jobs)")
    + statCard(g("jobs_remote"), "remote iş", "🌍", "var(--c-remote)")
    + statCard(g("news_az"), "AZ xəbər", "📰", "var(--c-news)")
    + statCard(g("news_tech"), "texno xəbər", "💻", "var(--c-tech)")
    + '</div>';

  var parts = [["jobs_az","Vakansiya AZ","💼","var(--c-jobs)"],
               ["jobs_remote","Remote","🌍","var(--c-remote)"],
               ["news_az","Xəbər AZ","📰","var(--c-news)"],
               ["news_tech","Texno","💻","var(--c-tech)"],
               ["learning","Öyrənmə","🎓","var(--c-learn)"],
               ["places","Məkanlar","📍","var(--c-places)"]];
  var maxV = Math.max.apply(null, parts.map(function(p){ return g(p[0]); })) || 1;
  html += '<div class="section-title">Bölmələr üzrə pay</div><div class="share">'
    + parts.map(function(p){
        var v = g(p[0]), w = Math.round(v / maxV * 100);
        return '<div class="row" style="--c:' + p[3] + '"><div class="nm">' + p[2] + ' '
          + p[1] + '</div><div class="track"><div class="fill" style="width:' + w
          + '%"></div></div><div class="val">' + v + '</div></div>';
      }).join("") + '</div>';

  if(stats && stats.length) html += chart(stats);

  var tops = [];
  ["jobs_az","jobs_remote","news_az","news_tech"].forEach(function(k){
    var arr = (EMBEDDED[k] || []).slice();
    arr.sort(function(x,y){
      return (isNew(y)?1:0)-(isNew(x)?1:0) || (y.score||0)-(x.score||0) || tsOf(y)-tsOf(x);
    });
    arr.slice(0,4).forEach(function(it){ tops.push(it); });
  });
  if(tops.length) html += '<div class="section-title">Diqqətəlayiq</div>' + tops.map(card).join("");

  if(runs && runs.length){
    html += '<div class="section-title">Son yenilənmələr</div>'
      + '<div class="card" style="--c:var(--acc);display:block">'
      + '<table style="width:100%;font-size:12.5px;border-collapse:collapse">'
      + '<tr style="color:var(--mut);text-align:left"><th style="padding:4px 0">Tarix</th>'
      + '<th>Yeni</th><th>Cəmi</th></tr>'
      + runs.slice(0,6).map(function(r){
          return '<tr><td style="padding:3px 0">' + esc(r.finished || r.started)
            + '</td><td>' + (r.added||0) + '</td><td>' + (r.total||0) + '</td></tr>';
        }).join("") + '</table></div>';
  }
  dash.innerHTML = html;
  bindCards();
  updateTabCounts();
}

/* UPDATING var — base-den istifade olunur */
async function refresh(){
  var btn = document.getElementById("refreshBtn");
  var LABEL = "🔄 Yenilə";
  if(UPDATING){ toast("Yeniləmə artıq gedir..."); return; }
  if(state.mode !== "server"){ toast("Server rejimi lazımdır — 1-BASLA-PANEL.bat", true); return; }
  UPDATING = true; btn.disabled = true; btn.textContent = "⏳ Yenilənir...";
  toast("Mənbələr yoxlanılır (~60 saniyə)...");
  try{
    var r = await fetch(API + "/api/update", {method:"POST"});
    var d = await r.json();
    await boot();
    if(d.ok) toast("✅ Yeniləndi · " + (d.finished || ""));
    else toast("Xəta: " + (d.error || "?"), true);
  }catch(e){ toast("Server cavab vermədi", true); }
  finally{ UPDATING = false; btn.disabled = false; btn.textContent = LABEL; }
}

(function(){ buildTabs(); load(); })();