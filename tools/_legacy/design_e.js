/* ===== v6: hero chips, scroll, Ctrl+K palitra, skeleton ===== */
(function(){
  var bar = document.createElement("div"); bar.id = "scrollProg"; document.body.appendChild(bar);
  var fab = document.createElement("button"); fab.id = "toTop"; fab.textContent = "↑";
  fab.title = "Yuxarı"; document.body.appendChild(fab);
  fab.onclick = function(){ window.scrollTo({top:0, behavior:"smooth"}); };

  function onScroll(){
    var h = document.documentElement;
    var max = h.scrollHeight - h.clientHeight;
    bar.style.width = (max > 0 ? (h.scrollTop / max * 100) : 0) + "%";
    fab.classList.toggle("on", h.scrollTop > 700);
  }
  document.addEventListener("scroll", onScroll, {passive:true});

  /* --- hero chips --- */
  var sub = document.querySelector("header .sub");
  if(sub){
    var chips = document.createElement("div"); chips.className = "hero-chips"; chips.id = "heroChips";
    sub.parentNode.appendChild(chips);
    setInterval(updateChips, 1600);
  }
  function updateChips(){
    var box = document.getElementById("heroChips"); if(!box) return;
    var c = state.counts || {}, tot = 0, nw = 0;
    Object.keys(c).forEach(function(k){ tot += (c[k].total || 0); nw += (c[k]["new"] || 0); });
    var sig = tot + "|" + nw + "|" + state.mode;
    if(box.getAttribute("data-sig") === sig) return;
    box.setAttribute("data-sig", sig);
    box.innerHTML =
      '<span class="chipx ok">● ' + (state.mode === "server" ? "canlı server" : "oflayn") + '</span>'
      + '<span class="chipx">' + tot + ' elan</span>'
      + '<span class="chipx ' + (nw ? "new" : "") + '">' + (nw ? nw + " yeni" : "yeni yoxdur") + '</span>'
      + '<span class="chipx k">Ctrl+K menyu</span>';
  }

  /* --- command palette --- */
  var ov = document.createElement("div"); ov.id = "cmdk";
  ov.innerHTML = '<div class="box"><input id="cmdkQ" placeholder="Əmr və ya bölmə axtar...">'
    + '<div class="list" id="cmdkList"></div>'
    + '<div class="hint"><span><b>↑↓</b> seç</span><span><b>Enter</b> aç</span>'
    + '<span><b>Esc</b> bağla</span></div></div>';
  document.body.appendChild(ov);

  var CMDS = [], list = [], sel = 0;
  function buildCmds(){
    CMDS = TABS.map(function(t){
      return {label: t.icon + "  " + t.name, run: function(){
        var b = document.querySelector('.tab[data-tab="' + t.id + '"]'); if(b) b.click(); }};
    });
    CMDS.push({label: "🔄  Yenilə (mənbələri çək)", run: function(){ document.getElementById("refreshBtn").click(); }});
    CMDS.push({label: "⬇  CSV yüklə", run: function(){ document.getElementById("exportBtn").click(); }});
    CMDS.push({label: "🌙  Tema dəyiş", run: function(){ document.getElementById("themeBtn").click(); }});
    CMDS.push({label: "▤  Kompakt rejim", run: function(){ var b=document.getElementById("viewBtn"); if(b) b.click(); }});
    CMDS.push({label: "✔  Hamısı oxundu", run: function(){ var b=document.getElementById("markAllBtn"); if(b) b.click(); }});
    CMDS.push({label: "🖨  Çap / PDF", run: function(){ window.print(); }});
  }
  function openPal(){
    buildCmds(); ov.classList.add("on");
    var q = document.getElementById("cmdkQ"); q.value = ""; render("");
    setTimeout(function(){ q.focus(); }, 20);
  }
  function closePal(){ ov.classList.remove("on"); }
  function render(q){
    q = (q || "").toLowerCase();
    list = CMDS.filter(function(c){ return c.label.toLowerCase().indexOf(q) >= 0; });
    sel = 0;
    var box = document.getElementById("cmdkList");
    box.innerHTML = list.length
      ? list.map(function(c, i){ return '<div class="it' + (i===0?" sel":"") + '" data-i="' + i + '">' + c.label + '</div>'; }).join("")
      : '<div class="it">Nəticə yoxdur</div>';
    Array.prototype.forEach.call(box.querySelectorAll(".it"), function(el){
      el.onclick = function(){ var i = +el.getAttribute("data-i"); if(list[i]){ closePal(); list[i].run(); } };
    });
  }
  function move(d){
    if(!list.length) return;
    sel = (sel + d + list.length) % list.length;
    Array.prototype.forEach.call(document.querySelectorAll("#cmdkList .it"), function(el, i){
      el.classList.toggle("sel", i === sel);
    });
  }
  document.addEventListener("keydown", function(e){
    if((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")){
      e.preventDefault(); ov.classList.contains("on") ? closePal() : openPal(); return;
    }
    if(!ov.classList.contains("on")) return;
    if(e.key === "Escape"){ closePal(); }
    else if(e.key === "ArrowDown"){ e.preventDefault(); move(1); }
    else if(e.key === "ArrowUp"){ e.preventDefault(); move(-1); }
    else if(e.key === "Enter"){ if(list[sel]){ closePal(); list[sel].run(); } }
  });
  document.getElementById("cmdkQ").addEventListener("input", function(e){ render(e.target.value); });
  ov.addEventListener("click", function(e){ if(e.target === ov) closePal(); });

  /* --- skeleton on tab switch --- */
  var _loadP = load;
  load = function(){
    if(state.tab !== "dash"){
      var l = document.getElementById("list");
      var d = document.getElementById("dashboard");
      if(d) d.style.display = "none";
      if(l){
        l.style.display = "";
        var s = '';
        for(var i = 0; i < 4; i++){
          s += '<div class="skel"><div class="l1"></div><div class="l2"></div></div>';
        }
        l.innerHTML = s;
      }
    }
    return _loadP.apply(null, arguments);
  };

  updateChips(); onScroll();
})();