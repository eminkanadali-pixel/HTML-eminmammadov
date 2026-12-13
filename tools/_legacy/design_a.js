/* ===== v3 dizayn qati (JS) ===== */
var CAT = {
  dash:{i:"📊",c:"var(--c-dash)"},
  jobs_az:{i:"💼",c:"var(--c-jobs)"},
  jobs_remote:{i:"🌍",c:"var(--c-remote)"},
  news_az:{i:"📰",c:"var(--c-news)"},
  news_tech:{i:"💻",c:"var(--c-tech)"},
  learning:{i:"🎓",c:"var(--c-learn)"},
  places:{i:"📍",c:"var(--c-places)"},
  starred:{i:"⭐",c:"var(--star)"}
};
function catOf(k){ return CAT[k] || {i:"•", c:"var(--acc)"}; }

function toast(msg, isErr){
  var t = document.getElementById("toastBox");
  if(!t){ t = document.createElement("div"); t.id="toastBox"; document.body.appendChild(t); }
  t.textContent = msg;
  t.className = "toast" + (isErr ? " err" : "");
  requestAnimationFrame(function(){ t.classList.add("show"); });
  clearTimeout(window.__tT);
  window.__tT = setTimeout(function(){ t.classList.remove("show"); }, 3400);
}

function card(it){
  var meta = catOf(it.kind);
  var nw = isNew(it), starred = isStarred(it), read = isRead(it);
  var badges = [];
  if(nw) badges.push('<span class="badge b-new">YENİ</span>');
  if(it.kind && it.kind.indexOf("jobs") === 0 && it.score > 0)
    badges.push('<span class="badge b-score">uyğunluq ' + it.score + '</span>');
  if(it.kind === "learning" && it.tags){
    var p = String(it.tags).split("|");
    badges.push('<span class="badge b-price">' + esc(p[1] || "Kurs") + '</span>');
  }
  if(it.kind === "places" && it.salary)
    badges.push('<span class="badge b-price">' + esc(it.salary) + '</span>');
  if(!nw && it.source)
    badges.push('<span class="badge b-cat">' + esc(String(it.source).slice(0,18)) + '</span>');

  var m = [];
  if(it.company && it.company !== "-") m.push("<b>" + esc(it.company) + "</b>");
  if(it.location) m.push("📍 " + esc(it.location));
  if(it.salary && it.salary !== "göstərilməyib" && it.kind !== "places") m.push(esc(it.salary));
  var ts = tsOf(it);
  if(ts) m.push("🕒 " + ago(ts));
  if(it.kind === "learning" && it.tags){
    var q = String(it.tags).split("|");
    if(q[0]) m.push("#" + esc(q[0]));
  }

  return '<article class="card' + (read ? " read" : "") + '" data-uid="' + esc(it.uid)
    + '" style="--c:' + meta.c + '">'
    + '<div class="ico">' + meta.i + '</div>'
    + '<div class="body">'
    + '<a class="t" href="' + esc(it.url || "#") + '" target="_blank" rel="noopener" data-link="1">'
    + esc(it.title) + '</a>'
    + (badges.length ? '<div class="meta">' + badges.join(" ") + '</div>' : "")
    + (m.length ? '<div class="meta">' + m.join('<span style="opacity:.35">·</span>') + '</div>' : "")
    + '</div>'
    + '<button class="star' + (starred ? " on" : "") + '" title="Saxla">' + (starred ? "★" : "☆") + '</button>'
    + '</article>';
}

function buildTabs(){
  var box = document.getElementById("tabs");
  box.innerHTML = "";
  TABS.forEach(function(t){
    var meta = CAT[t.id] || {i: t.icon, c: "var(--acc)"};
    var b = document.createElement("button");
    b.className = "tab" + (t.id === state.tab ? " on" : "");
    b.dataset.tab = t.id;
    b.style.setProperty("--c", meta.c);
    b.innerHTML = '<span class="dotc"></span>' + (meta.i || "") + " " + t.name + ' <span class="cnt"></span>';
    b.onclick = function(){
      state.tab = t.id;
      document.querySelectorAll(".tab").forEach(function(x){ x.classList.toggle("on", x === b); });
      load();
    };
    box.appendChild(b);
  });
  updateTabCounts();
}

function chart(stats){
  var by = {};
  stats.forEach(function(r){ by[r.d] = (by[r.d] || 0) + (r.c || 0); });
  var days = Object.keys(by).sort().slice(-14);
  if(!days.length) return "";
  var max = Math.max.apply(null, days.map(function(d){ return by[d]; })) || 1;
  return '<div class="section-title">Gündəlik yeni elan</div><div class="chart">'
    + days.map(function(d){
        var h = Math.max(6, Math.round((by[d] / max) * 74));
        return '<div class="barwrap"><div class="bar" style="height:' + h + 'px" title="'
          + d + ': ' + by[d] + '"><span class="v">' + by[d] + '</span><span class="d">'
          + d.slice(5) + '</span></div></div>';
      }).join("") + '</div>';
}