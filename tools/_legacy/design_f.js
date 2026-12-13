/* ===== v7: sayt karkasi (topbar, nav, hero, quick links, footer) ===== */
(function(){
  var oldHeader = document.querySelector("header");
  var mainWrap = document.querySelector(".wrap");
  if(!oldHeader || !mainWrap) return;

  var CITY = state.city || "Tərtər";

  /* --- 1) uzut bar --- */
  var tb = document.createElement("div"); tb.id = "topbar";
  tb.innerHTML = '<div class="tb-left"><span>📍 <b>' + CITY + '</b></span>'
    + '<span class="sep">|</span><span>25+ mənbə</span>'
    + '<span class="sep">|</span><span>hər 2 saatda yenilənir</span></div>'
    + '<div class="tb-right"><span id="tbClock"></span></div>';
  document.body.insertBefore(tb, document.body.firstChild);

  /* --- 2) naviqasiya --- */
  var nav = document.createElement("nav"); nav.id = "siteNav";
  nav.innerHTML = '<div class="wrap nav-inner">'
    + '<a class="brand2" href="#" id="brandHome"><span class="logo2">ŞK</span>'
    + '<span class="brand-txt"><b>Şəxsi Köməkçi</b><small>Fürsət mərkəzi</small></span></a>'
    + '<div class="navlinks" id="navLinks"></div>'
    + '<div class="navActions" id="navActions"></div></div>';
  document.body.insertBefore(nav, tb.nextSibling);

  var act = document.getElementById("navActions");
  ["refreshBtn", "exportBtn", "themeBtn", "printBtn"].forEach(function(id){
    var b = document.getElementById(id);
    if(b){ act.appendChild(b); }
  });

  function go(id){
    var t = document.querySelector('.tab[data-tab="' + id + '"]');
    if(t){ t.click(); }
    else { state.tab = id; load(); }
    window.scrollTo({top: 0, behavior: "smooth"});
  }
  document.getElementById("brandHome").onclick = function(e){
    e.preventDefault(); go("dash");
  };

  var nl = document.getElementById("navLinks");
  TABS.forEach(function(t){
    var a = document.createElement("a");
    a.href = "#"; a.setAttribute("data-go", t.id); a.textContent = t.name;
    a.onclick = function(e){ e.preventDefault(); go(t.id); };
    nl.appendChild(a);
  });

  /* --- 3) hero --- */
  var hero = document.createElement("section"); hero.id = "hero";
  hero.innerHTML = '<div class="wrap hero-inner">'
    + '<div class="hero-copy">'
    + '<span class="eyebrow">' + CITY + ' · 25+ mənbə · canlı</span>'
    + '<h1 class="hero-title">Bütün fürsətlər<br><em>bir paneldə</em></h1>'
    + '<p class="hero-lead">Vakansiyalar, remote işlər, xəbərlər, kurslar və məkanlar — '
    + '25+ mənbədən avtomatik toplanır, hər 2 saatda yenilənir.</p>'
    + '<div class="hero-cta">'
    + '<button class="btn-main" data-go="jobs_az">💼 Vakansiyalara bax</button>'
    + '<button class="btn-ghost" data-go="news_az">📰 Bugünkü xəbərlər</button>'
    + '</div><div class="hero-sub" id="heroSub"></div></div>'
    + '<aside class="hero-card"><div class="hc-title">Bugün</div>'
    + '<div class="hc-row"><b id="hcTotal">—</b><span>elan bazada</span></div>'
    + '<div class="hc-row"><b id="hcNew">—</b><span>son yeniləmədə yeni</span></div>'
    + '<div class="hc-grid" id="hcKinds"></div></aside></div>';
  document.body.insertBefore(hero, nav.nextSibling);

  Array.prototype.forEach.call(hero.querySelectorAll("[data-go]"), function(b){
    b.onclick = function(){ go(b.getAttribute("data-go")); };
  });

  /* .sub (canli noqte + say) hero-ya kocurulur */
  var sub = oldHeader.querySelector(".sub");
  if(sub){ document.getElementById("heroSub").appendChild(sub); }
  var chipsMv = document.getElementById("heroChips");
  if(chipsMv){ document.getElementById("heroSub").appendChild(chipsMv); }

  /* --- 4) quick links --- */
  var qs = document.createElement("section"); qs.id = "quick";
  qs.innerHTML = '<div class="wrap"><div class="ql-grid" id="qlGrid"></div></div>';
  mainWrap.parentNode.insertBefore(qs, mainWrap);

  /* --- 5) footer --- */
  var f = document.createElement("footer"); f.id = "siteFooter";
  f.innerHTML = '<div class="wrap"><div class="cols">'
    + '<div><h4>Panel haqqında</h4><p>25+ mənbədən avtomatik toplanan fürsət mərkəzi. '
    + 'Vakansiya, xəbər, kurs və məkanlar bir yerdə. Hər 2 saatda yenilənir, tam oflayn işləyir.</p></div>'
    + '<div><h4>Bölmələr</h4><div id="ftTabs"></div></div>'
    + '<div><h4>Mənbələr</h4><a href="#">Report.az · APA · Lent.az</a>'
    + '<a href="#">TechCrunch · Ars Technica</a><a href="#">RemoteOK · Arbeitnow</a>'
    + '<a href="#">jobsearch.az · Remotive</a></div>'
    + '<div><h4>Fayllar</h4><a href="#">Panel.html</a><a href="#">Word sənədi</a>'
    + '<a href="#">Şəxsi qeydlər</a><a href="#">Yedək (ZIP)</a></div></div>'
    + '<div class="bar"><span>© 2026 <span class="mark">Şəxsi Köməkçi</span> Paneli</span>'
    + '<span>0 ₼ · oflayn · 25+ mənbə · Azərbaycan</span></div></div>';
  document.body.appendChild(f);

  var ft = document.getElementById("ftTabs");
  TABS.forEach(function(t){
    var a = document.createElement("a"); a.href = "#"; a.textContent = t.icon + " " + t.name;
    a.onclick = function(e){ e.preventDefault(); go(t.id); };
    ft.appendChild(a);
  });

  /* --- 6) canli melumat --- */
  var QL = [
    ["jobs_az", "💼", "Vakansiyalar"], ["jobs_remote", "🌍", "Remote iş"],
    ["news_az", "📰", "Xəbərlər"], ["news_tech", "💻", "Texnologiya"],
    ["learning", "🎓", "Öyrənmə"], ["places", "📍", "Məkanlar"],
    ["applied", "📋", "Müraciətlər"], ["starred", "⭐", "Saxlanılan"]
  ];
  function refresh(){
    var c = state.counts || {};
    var tot = 0, nw = 0;
    Object.keys(c).forEach(function(k){ tot += (c[k].total||0); nw += (c[k]["new"]||0); });
    var el = document.getElementById("hcTotal"); if(el) el.textContent = tot;
    el = document.getElementById("hcNew"); if(el) el.textContent = nw;
    el = document.getElementById("hcKinds");
    if(el){
      el.innerHTML = ["jobs_az","jobs_remote","news_az","news_tech","learning","places"]
        .map(function(k){
          var name = (TABS.filter(function(t){return t.id===k;})[0]||{}).name || k;
          return '<div class="hc-kind"><span>' + name + '</span><b>'
            + ((c[k]||{}).total||0) + '</b></div>';
        }).join("");
    }
    el = document.getElementById("qlGrid");
    if(el && !el.dataset.done){
      el.dataset.done = "1";
      el.innerHTML = QL.map(function(q){
        return '<button class="ql" data-go="' + q[0] + '"><span class="ic">' + q[1] + '</span>'
          + '<b>' + q[2] + '</b><span data-c="' + q[0] + '">—</span></button>';
      }).join("");
      Array.prototype.forEach.call(el.querySelectorAll(".ql"), function(b){
        b.onclick = function(){ go(b.getAttribute("data-go")); };
      });
    }
    Array.prototype.forEach.call(document.querySelectorAll("[data-c]"), function(sp){
      var k = sp.getAttribute("data-c");
      var v = (c[k]||{}).total||0;
      var n = (c[k]||{})["new"]||0;
      sp.textContent = v + (n ? " · " + n + " yeni" : "") + " elan";
    });
    Array.prototype.forEach.call(document.querySelectorAll("#navLinks a"), function(a){
      a.classList.toggle("on", a.getAttribute("data-go") === state.tab);
    });
    var clock = document.getElementById("tbClock");
    if(clock){
      clock.textContent = new Date().toLocaleString("az", {day:"2-digit",month:"short",
        hour:"2-digit",minute:"2-digit"});
    }
  }
  setInterval(refresh, 1500);
  refresh();
})();