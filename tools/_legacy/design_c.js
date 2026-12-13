/* ===== v4: HN/RemoteOK/LinkedIn uslubu ozellikler ===== */
function updateTitle(nw){
  document.title = (nw ? "(" + nw + ") " : "") + "Şəxsi Köməkçi Paneli";
}

function renderList(){
  var list = document.getElementById("list");
  document.getElementById("dashboard").style.display = "none";
  list.style.display = "";
  var items = sortItems(state.items);
  var nw = items.filter(isNew).length;
  document.getElementById("statsLine").textContent =
    items.length + " nəticə · " + nw + " yeni · "
    + (((state.counts[state.tab] || {}).total) || 0) + " bazada";

  list.innerHTML = items.length
    ? items.map(function(it, i){
        return card(it).replace('<div class="ico">',
          '<span class="rank">' + (i + 1) + '</span><div class="ico">');
      }).join("")
    : '<div class="empty"><span class="big">🔍</span>Nəticə yoxdur — vaxt filtrini genişlədin.</div>';
  bindCards();
  updateTabCounts();
  updateTitle(nw);
}

function addToolButtons(){
  var tb = document.querySelector(".toolbar");
  if(!tb || document.getElementById("markAllBtn")) return;

  var mk = document.createElement("button");
  mk.id = "markAllBtn";
  mk.className = "chk";
  mk.title = "Görünən bütün elanları oxunmuş kimi işarələ";
  mk.textContent = "✔ Hamısı oxundu";
  mk.onclick = function(){
    var m = local.get("read");
    state.items.forEach(function(it){
      m[it.uid] = 1;
      if(state.mode === "server"){
        fetch(API + "/api/state", {method:"POST",
          headers:{"Content-Type":"application/json"},
          body: JSON.stringify({uid: it.uid, field: "read", value: "1"})}).catch(function(){});
      }
    });
    local.set("read", m);
    load();
    toast("Hamısı oxunmuş kimi işarələndi");
  };
  tb.appendChild(mk);

  var vb = document.createElement("button");
  vb.id = "viewBtn";
  vb.className = "chk";
  vb.title = "Sıxlığı dəyiş (kompakt / rahat)";
  vb.textContent = "▤ Kompakt";
  vb.onclick = function(){
    document.body.classList.toggle("compact");
    var on = document.body.classList.contains("compact");
    vb.classList.toggle("on", on);
    vb.textContent = on ? "▤ Kompakt ✓" : "▤ Kompakt";
    try{ localStorage.setItem("panel_compact", on ? "1" : "0"); }catch(e){}
  };
  tb.appendChild(vb);
  try{
    if(localStorage.getItem("panel_compact") === "1"){
      document.body.classList.add("compact");
      vb.classList.add("on");
      vb.textContent = "▤ Kompakt ✓";
    }
  }catch(e){}
}

var SEL = -1;
function focusCard(el){
  document.querySelectorAll("#list .card.sel").forEach(function(x){
    x.classList.remove("sel"); });
  if(!el) return;
  el.classList.add("sel");
  el.scrollIntoView({block: "nearest", behavior: "smooth"});
}
document.addEventListener("keydown", function(e){
  if(/^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
  var cards = document.querySelectorAll("#list .card");
  if(!cards.length) return;
  if(e.key === "j" || e.key === "ArrowDown"){
    e.preventDefault(); SEL = Math.min(cards.length - 1, SEL + 1); focusCard(cards[SEL]); }
  if(e.key === "k" || e.key === "ArrowUp"){
    e.preventDefault(); SEL = Math.max(0, SEL - 1); focusCard(cards[SEL]); }
  if(e.key === "Enter" && SEL >= 0){
    var a = cards[SEL] && cards[SEL].querySelector("a.t"); if(a){ a.click(); } }
  if(e.key === "s" && SEL >= 0){
    var st = cards[SEL] && cards[SEL].querySelector(".star"); if(st){ st.click(); } }
});

addToolButtons();
updateTitle((state.items || []).filter(isNew).length);