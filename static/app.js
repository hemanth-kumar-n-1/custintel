// RFM Analytics Platform v4 — Main JS
const S={panel:"data",sort:"RFM_Total",dir:"desc",page:1,ready:false,ovFilter:"All"};
const SC={Champions:"#6ee7b7","Loyal Customers":"#60a5fa","Potential Loyalists":"#fbbf24","At Risk":"#f87171","Lost Customers":"#94a3b8"};
const SO=["Champions","Loyal Customers","Potential Loyalists","At Risk","Lost Customers"];
const PC={
  displayModeBar: true,
  modeBarButtonsToRemove: ["toImage","sendDataToCloud","editInChartStudio"],
  displaylogo: false,
  responsive: true,
  scrollZoom: true,
  doubleClick: "reset",
  showTips: true,
};

// ── BOOT ──────────────────────────────────────────────────────────────────────
document.addEventListener("DOMContentLoaded",async()=>{
  setupDrop(); wi();
  const st=await api("/api/status");
  if(st?.ready){S.ready=true;updateChip(st);setLastUpd();await loadAll();}
});

// ── NAV ───────────────────────────────────────────────────────────────────────
function go(name){
  document.querySelectorAll(".ni").forEach(el=>el.classList.toggle("active",el.dataset.p===name));
  document.querySelectorAll(".panel").forEach(el=>el.classList.toggle("active",el.id==="panel-"+name));
  S.panel=name;
  // Resize charts in newly visible panel after DOM settles
  setTimeout(()=>{
    document.querySelectorAll(".js-plotly-plot").forEach(el=>{
      try { Plotly.Plots.resize(el); } catch(_) {}
    });
  }, 80);
  if(!S.ready) return;
  const lazy={table:loadTable,quality:loadQuality,clv:loadCLV,churn:loadChurn,
               forecast:loadForecast,cohort:loadCohort,pareto:loadPareto,
               migration:loadMigration,geo:loadGeo,category:loadCategory,
               ai:loadAI,recs:loadRecs,campaign:loadCampaign};
  if(lazy[name]) lazy[name]();
}

// ── API ───────────────────────────────────────────────────────────────────────
async function api(url,opts={}){
  try{const r=await fetch(url,opts);const j=await r.json();if(j.error)throw new Error(j.error);return j;}
  catch(e){toast(e.message,"e");return null;}
}
function pl(id, ch, h=300){
  if(!ch || !ch.data) return;
  const el = document.getElementById(id);
  if(!el) return;
  // Ensure chart fills its container and axes auto-scale to data
  const layout = Object.assign({}, ch.layout||{}, {
    autosize: true,
    height: h,
    margin: {l:50, r:20, t:46, b:50, pad:4},
  });
  // Ensure xaxis/yaxis autorange unless explicitly set
  if(layout.xaxis && layout.xaxis.autorange === undefined) layout.xaxis.autorange = true;
  if(layout.yaxis && layout.yaxis.autorange === undefined) layout.yaxis.autorange = true;
  Plotly.react(id, ch.data, layout, PC);
  // Force resize after a tick in case container size changed
  setTimeout(()=>{ try{ Plotly.Plots.resize(id); } catch(_){} }, 100);
}

// ── SAMPLE ────────────────────────────────────────────────────────────────────
async function runSample(){
  const btn=document.getElementById("sampBtn");btn.disabled=true;
  showOv("Generating dataset and running pipeline…");
  const d=await api("/api/run/sample",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({num_customers:+document.getElementById("cfgC").value,num_orders:+document.getElementById("cfgO").value})});
  hideOv();btn.disabled=false;
  if(!d) return;
  S.ready=true;setLastUpd();
  toast(`✓ ${d.customers} customers · ${d.orders} orders`,"s");
  updateChip({ready:true,source:"Sample Dataset",customers:d.customers});
  showExportBtns();await loadAll();go("overview");
}

// ── FILE UPLOAD ───────────────────────────────────────────────────────────────
let _file=null;
function setupDrop(){
  const z=document.getElementById("upz");
  z.addEventListener("dragover",e=>{e.preventDefault();z.classList.add("over")});
  z.addEventListener("dragleave",()=>z.classList.remove("over"));
  z.addEventListener("drop",e=>{e.preventDefault();z.classList.remove("over");const f=e.dataTransfer.files[0];if(f)processFile(f)});
}
function onFile(e){const f=e.target.files[0];if(f)processFile(f);}
async function processFile(file){
  if(!file.name.toLowerCase().endsWith(".csv")){toast("CSV files only","e");return;}
  _file=file;showOv("Reading column names…");
  const fd=new FormData();fd.append("file",file);
  const d=await api("/api/columns",{method:"POST",body:fd});
  hideOv();if(!d)return;
  document.getElementById("fTag").textContent=file.name;
  document.getElementById("mapBox").style.display="";
  ["cC","cD","cV","cO"].forEach(id=>{
    const sel=document.getElementById(id);
    sel.innerHTML=id==="cO"?'<option value="">— none —</option>':"";
    d.columns.forEach(c=>{const o=document.createElement("option");o.value=o.textContent=c;sel.appendChild(o);});
  });
  autoDetect(d.columns);renderPreview(d.columns,d.preview);
}
function autoDetect(cols){
  const lc=cols.map(c=>c.toLowerCase());
  const g=(kws,id)=>{for(const k of kws){const i=lc.findIndex(c=>c.includes(k));if(i>-1){document.getElementById(id).value=cols[i];return;}}};
  g(["customer","cust","user","client","account","member"],"cC");
  g(["date","time","created","purchased","order_date"],"cD");
  g(["amount","value","price","spend","revenue","total","sale"],"cV");
  g(["order_id","orderid","invoice","txn","transaction"],"cO");
}
function renderPreview(cols,rows){
  let h="<thead><tr>"+cols.map(c=>`<th>${c}</th>`).join("")+"</tr></thead><tbody>";
  rows.forEach(r=>{h+="<tr>"+cols.map(c=>`<td>${r[c]??""}</td>`).join("")+"</tr>";});
  document.getElementById("pvTbl").innerHTML=h+"</tbody>";
}
async function runUpload(){
  if(!_file){toast("No file selected","e");return;}
  const cc=document.getElementById("cC").value,dc=document.getElementById("cD").value,
        vc=document.getElementById("cV").value,oc=document.getElementById("cO").value;
  if(!cc||!dc||!vc){toast("Map all required columns","e");return;}
  const btn=document.getElementById("upBtn");btn.disabled=true;
  showOv("Uploading and running RFM analysis…");
  const fd=new FormData();fd.append("file",_file);
  fd.append("customer_col",cc);fd.append("date_col",dc);fd.append("value_col",vc);
  if(oc)fd.append("order_id_col",oc);
  const d=await api("/api/upload",{method:"POST",body:fd});
  hideOv();btn.disabled=false;if(!d)return;
  S.ready=true;setLastUpd();
  toast(`✓ ${d.customers} customers from "${d.source}"`,"s");
  updateChip({ready:true,source:d.source,customers:d.customers});
  showExportBtns();
  if(d.quality?.warnings?.length)d.quality.warnings.forEach(w=>toast("⚠ "+w,"w"));
  await loadAll();go("overview");
}
function clearUp(){_file=null;document.getElementById("mapBox").style.display="none";document.getElementById("csvF").value="";}

// ── LOAD ALL ──────────────────────────────────────────────────────────────────
async function loadAll(){
  showOv("Loading dashboard…");
  await Promise.all([loadSummary(),loadCharts(),loadInsights()]);
  loadSummaryV2();
  hideOv();
}

// ── SUMMARY ───────────────────────────────────────────────────────────────────
async function loadSummary(){
  const d=await api("/api/summary");if(!d)return;
  const{kpis:k,segment_summary:ss,source}=d;
  $$("k1",k.total_customers.toLocaleString());
  $$("k2","$"+fmtNum(k.total_revenue));
  $$("k3",k.champions);$$("k4",k.at_risk);$$("k5",k.avg_rfm_total);
  $$("k6","$"+k.avg_order_value.toFixed(2));$$("k7","$"+fmtNum(k.avg_clv_1y));$$("k8",k.high_churn);
  $$("ovSub","Source: "+source+" · "+k.total_customers+" customers");
  // summary table
  const tbody=document.getElementById("sumB");tbody.innerHTML="";
  SO.forEach(seg=>{
    const s=ss[seg];if(!s)return;
    const c=SC[seg]||"#718096";
    const visible=(S.ovFilter==="All"||S.ovFilter===seg)?"":"display:none";
    tbody.innerHTML+=`<tr data-seg="${seg}" style="${visible}">
      <td><span class="badge" style="background:${c}18;color:${c};border:1px solid ${c}30">${seg}</span></td>
      <td>${s.count}</td><td>${s.revenue_pct}%</td><td>${s.avg_recency}d</td>
      <td>${s.avg_frequency}</td><td>$${fmtNum(s.avg_monetary)}</td>
      <td>${s.revenue_pct}%</td><td>$${fmtNum(s.avg_clv_1y)}</td><td>${s.avg_churn}%</td>
    </tr>`;
  });
}
async function loadSummaryV2(){
  const d=await api("/api/summary/v2");if(!d)return;
  // health score
  const h=d.health_score||0;
  $$("hScore",h);
  const hBar=document.getElementById("hBar");
  if(hBar){hBar.style.width=h+"%";hBar.style.background=h>=70?"var(--green)":h>=40?"var(--yellow)":"var(--red)";}
  const hSc=document.getElementById("hScore");
  if(hSc)hSc.style.color=h>=70?"var(--green)":h>=40?"var(--yellow)":"var(--red)";
  // trend mini
  const mini=document.getElementById("kpiMini");
  if(mini){
    const trend=d.revenue_trend;const trendStr=trend>=0?`+${trend}%`:`${trend}%`;
    const trendCol=trend>=0?"var(--green)":"var(--red)";
    mini.innerHTML=`
      <div style="text-align:center"><div style="font-size:.68rem;color:var(--t3);text-transform:uppercase;letter-spacing:.05em;margin-bottom:3px">Revenue Trend</div><div style="font-size:1.1rem;font-weight:800;color:${trendCol}">${trendStr}</div></div>
      <div style="text-align:center"><div style="font-size:.68rem;color:var(--t3);text-transform:uppercase;letter-spacing:.05em;margin-bottom:3px">Total Orders</div><div style="font-size:1.1rem;font-weight:700">${(d.total_orders||0).toLocaleString()}</div></div>
      <div style="text-align:center"><div style="font-size:.68rem;color:var(--t3);text-transform:uppercase;letter-spacing:.05em;margin-bottom:3px">Avg Tenure</div><div style="font-size:1.1rem;font-weight:700">${d.avg_tenure_days}d</div></div>`;
  }
  // alerts
  const ar=document.getElementById("alertRow");
  if(ar&&d.alerts){ar.innerHTML="";d.alerts.forEach(a=>{
    const cls=a.startsWith("✅")?"ok":a.startsWith("📉")?"bad":"";
    ar.innerHTML+=`<div class="alert-pill ${cls}">${a}</div>`;
  });}
}

// ── CHARTS ────────────────────────────────────────────────────────────────────
async function loadCharts(){
  const d=await api("/api/charts/plotly");if(!d)return;
  pl("cBar",d.bar,250);pl("cDonut",d.donut,250);pl("cTree",d.treemap,270);
  pl("cR",d.recency,290);pl("cM",d.monetary,290);pl("cSc",d.scatter,340);pl("cHm",d.heatmap,270);
  pl("cCLV",d.clv,270);pl("cCh",d.churn,270);pl("cPar",d.pareto,340);
  if(d.cohort)pl("cCoh",d.cohort,440);
}

// ── INSIGHTS ──────────────────────────────────────────────────────────────────
async function loadInsights(){
  const d=await api("/api/insights");if(!d)return;
  $$("iL",d.largest_segment);$$("iR",d.top_revenue_segment);$$("iA",d.at_risk_count+" ("+d.at_risk_pct+"%)");
  const g=document.getElementById("segG");g.innerHTML="";
  d.segments.forEach(s=>{
    const c=s.color||"#718096";
    const cams=(s.campaign||[]).map(e=>`<div class="cam-row"><span class="cam-day">${e.day}</span><span class="cam-sub">${e.subject}</span></div>`).join("");
    g.innerHTML+=`<div class="seg-c" style="--sc:${c}">
      <div class="seg-ch"><span class="seg-ic">${s.icon}</span><span class="seg-nm" style="color:${c}">${s.name}</span><span class="seg-cnt" style="color:${c}">${s.count} · ${s.pct}%</span></div>
      <div class="seg-sr">
        <div class="seg-st"><div class="seg-sv">${s.count}</div><div class="seg-sl">Customers</div></div>
        <div class="seg-st"><div class="seg-sv">$${fmtNum(s.avg_monetary)}</div><div class="seg-sl">Avg Spend</div></div>
        <div class="seg-st"><div class="seg-sv">${s.revenue_pct}%</div><div class="seg-sl">Revenue</div></div>
        <div class="seg-st"><div class="seg-sv">$${fmtNum(s.avg_clv_1y)}</div><div class="seg-sl">CLV 1Y</div></div>
        <div class="seg-st"><div class="seg-sv">${s.avg_churn}%</div><div class="seg-sl">Churn</div></div>
      </div>
      <div class="seg-act">${s.action}</div>
      ${cams?`<div class="seg-cam"><div class="seg-cam-t">📧 30-Day Email Plan</div>${cams}</div>`:""}
    </div>`;
  });
}

// ── TABLE ─────────────────────────────────────────────────────────────────────
let _st=null;
function dSrch(){clearTimeout(_st);_st=setTimeout(()=>{S.page=1;loadTable();},280);}
function rtbl(){S.page=1;loadTable();}
function srt(col){S.dir=(S.sort===col&&S.dir==="desc")?"asc":"desc";S.sort=col;S.page=1;loadTable();}
function chPg(d){S.page+=d;loadTable();}
async function loadTable(){
  if(!S.ready)return;
  const seg=document.getElementById("segFil").value,srch=document.getElementById("srch").value,pp=document.getElementById("ppSel").value;
  const d=await api(`/api/table?page=${S.page}&per_page=${pp}&segment=${encodeURIComponent(seg)}&search=${encodeURIComponent(srch)}&sort=${S.sort}&dir=${S.dir}`);
  if(!d)return;
  const sc=v=>{const cs=["","#ef4444","#f97316","#f59e0b","#22c55e","#10b981"];return cs[v]||"#718096";};
  const cc=v=>v>=60?"#f87171":v>=30?"#fbbf24":"#6ee7b7";
  const tb=document.getElementById("custB");tb.innerHTML="";
  d.data.forEach(r=>{
    const c=SC[r.Segment]||"#718096";
    tb.innerHTML+=`<tr onclick="openDrawer('${r.CustomerID}')">
      <td><strong style="color:#93c5fd">${r.CustomerID}</strong></td>
      <td>${r.Recency}d</td><td>${r.Frequency}</td>
      <td>$${fmtNum(r.Monetary)}</td>
      <td><span class="spill" style="background:${sc(r.R_Score)}18;color:${sc(r.R_Score)}">${r.R_Score}</span></td>
      <td><span class="spill" style="background:${sc(r.F_Score)}18;color:${sc(r.F_Score)}">${r.F_Score}</span></td>
      <td><span class="spill" style="background:${sc(r.M_Score)}18;color:${sc(r.M_Score)}">${r.M_Score}</span></td>
      <td style="font-family:monospace;color:#c084fc">${r.RFM_Score}</td>
      <td style="font-weight:700">${r.RFM_Total}</td>
      <td style="color:#67e8f9">$${fmtNum(r.CLV_1Y)}</td>
      <td><span style="color:${cc(r.ChurnRisk)};font-weight:700">${r.ChurnRisk}%</span></td>
      <td><span class="badge" style="background:${c}18;color:${c};border:1px solid ${c}30">${r.Segment}</span></td>
    </tr>`;
  });
  $$("tblCnt",d.total+" customers");
  $$("pgI",`Page ${d.page} of ${d.total_pages} · ${d.total} results`);
  document.getElementById("pvB").disabled=d.page<=1;
  document.getElementById("nxB").disabled=d.page>=d.total_pages;
}

// ── CUSTOMER 360 DRAWER ───────────────────────────────────────────────────────
async function openDrawer(cid){
  document.getElementById("drBg").classList.add("open");
  document.getElementById("drawer").classList.add("open");
  document.getElementById("drawerContent").innerHTML=`<div style="color:var(--t2);padding:40px;text-align:center">Loading profile…</div>`;
  const d=await api(`/api/customer/${encodeURIComponent(cid)}`);
  if(!d){document.getElementById("drawerContent").innerHTML=`<div style="color:var(--red);padding:20px">Customer not found.</div>`;return;}
  const p=d.profile;const c=d.color||"#60a5fa";
  const sc=v=>{const cs=["","#ef4444","#f97316","#f59e0b","#22c55e","#10b981"];return cs[v]||"#718096";};
  const chCol=v=>v>=60?"#f87171":v>=30?"#fbbf24":"#6ee7b7";
  const orders=d.orders.slice(0,10).map(o=>`<tr><td style="color:var(--t2)">${o.order_date}</td><td style="color:var(--green)">$${fmtNum(o.order_value)}</td></tr>`).join("");
  document.getElementById("drawerContent").innerHTML=`
    <div style="padding-top:8px">
      <div style="display:flex;align-items:center;gap:12px;margin-bottom:18px">
        <div style="width:48px;height:48px;border-radius:12px;background:${c}22;border:2px solid ${c}44;display:flex;align-items:center;justify-content:center;font-size:1.5rem">${d.icon}</div>
        <div><div style="font-size:1.1rem;font-weight:800">${p.CustomerID}</div>
          <div><span class="badge" style="background:${c}18;color:${c};border:1px solid ${c}30;margin-top:4px">${p.Segment}</span></div></div>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px">
        <div class="cc" style="padding:12px;text-align:center"><div style="font-size:.65rem;color:var(--t3);text-transform:uppercase;margin-bottom:3px">Recency</div><div style="font-size:1.3rem;font-weight:800;color:#60a5fa">${p.Recency}d</div></div>
        <div class="cc" style="padding:12px;text-align:center"><div style="font-size:.65rem;color:var(--t3);text-transform:uppercase;margin-bottom:3px">Frequency</div><div style="font-size:1.3rem;font-weight:800;color:#34d399">${p.Frequency}</div></div>
        <div class="cc" style="padding:12px;text-align:center"><div style="font-size:.65rem;color:var(--t3);text-transform:uppercase;margin-bottom:3px">Total Spend</div><div style="font-size:1.3rem;font-weight:800;color:#6ee7b7">$${fmtNum(p.Monetary)}</div></div>
        <div class="cc" style="padding:12px;text-align:center"><div style="font-size:.65rem;color:var(--t3);text-transform:uppercase;margin-bottom:3px">CLV 1-Year</div><div style="font-size:1.3rem;font-weight:800;color:#67e8f9">$${fmtNum(p.CLV_1Y)}</div></div>
      </div>
      <div style="display:flex;justify-content:center;gap:8px;margin-bottom:14px">
        <span class="spill" style="background:${sc(p.R_Score)}22;color:${sc(p.R_Score)};width:36px;height:36px;line-height:36px;font-size:.9rem" title="R Score">${p.R_Score}</span>
        <span class="spill" style="background:${sc(p.F_Score)}22;color:${sc(p.F_Score)};width:36px;height:36px;line-height:36px;font-size:.9rem" title="F Score">${p.F_Score}</span>
        <span class="spill" style="background:${sc(p.M_Score)}22;color:${sc(p.M_Score)};width:36px;height:36px;line-height:36px;font-size:.9rem" title="M Score">${p.M_Score}</span>
        <span style="background:var(--bg2);padding:6px 12px;border-radius:6px;font-family:monospace;color:#c084fc;font-size:.9rem">${p.RFM_Score}</span>
        <span style="background:var(--bg2);padding:6px 12px;border-radius:6px;font-weight:800;font-size:.9rem">Total: ${p.RFM_Total}</span>
      </div>
      <div style="background:${chCol(p.ChurnRisk)}18;border:1px solid ${chCol(p.ChurnRisk)}30;border-radius:8px;padding:10px 13px;margin-bottom:13px;display:flex;align-items:center;justify-content:space-between">
        <span style="font-size:.78rem;font-weight:600;color:var(--t2)">Churn Risk</span>
        <span style="font-size:1.1rem;font-weight:800;color:${chCol(p.ChurnRisk)}">${p.ChurnRisk}%</span>
      </div>
      <div style="background:var(--bg2);border-radius:8px;padding:10px 13px;margin-bottom:14px;font-size:.8rem;color:var(--t2);line-height:1.55"><strong style="color:var(--t1)">Recommended Action:</strong><br>${d.action}</div>
      <div style="font-weight:700;font-size:.82rem;margin-bottom:8px;color:var(--t2)">📦 Last ${Math.min(d.total_orders,10)} Orders (of ${d.total_orders} total)</div>
      <div class="tw"><table class="dt"><thead><tr><th>Date</th><th>Amount</th></tr></thead><tbody>${orders}</tbody></table></div>
    </div>`;
}
function closeDrawer(){
  document.getElementById("drBg").classList.remove("open");
  document.getElementById("drawer").classList.remove("open");
}

// ── CLV ───────────────────────────────────────────────────────────────────────
async function loadCLV(){
  const d=await api("/api/clv");if(!d)return;
  $$("clv1","$"+fmtNum(d.avg_clv_1y));$$("clv3","$"+fmtNum(d.avg_clv_3y));$$("clvT","$"+fmtNum(d.total_clv_1y));
  const tb=document.getElementById("clvTop");tb.innerHTML="";
  (d.top10||[]).forEach(r=>{const c=SC[r.Segment]||"#718096";
    tb.innerHTML+=`<tr onclick="openDrawer('${r.CustomerID}')">
      <td><strong style="color:#93c5fd">${r.CustomerID}</strong></td>
      <td><span class="badge" style="background:${c}18;color:${c};border:1px solid ${c}30">${r.Segment}</span></td>
      <td style="color:#67e8f9;font-weight:700">$${fmtNum(r.CLV_1Y)}</td>
      <td style="color:#60a5fa;font-weight:700">$${fmtNum(r.CLV_3Y)}</td>
      <td>$${fmtNum(r.Monetary)}</td><td>${r.Frequency}</td>
    </tr>`;
  });
}

// ── CHURN ─────────────────────────────────────────────────────────────────────
async function loadChurn(){
  const d=await api("/api/churn");if(!d)return;
  $$("chH",(d.distribution["High"]||0)+" customers");
  $$("chA",d.avg_risk+"%");$$("chL",(d.distribution["Low"]||0)+" customers");
  const tb=document.getElementById("chTop");tb.innerHTML="";
  (d.high_risk_customers||[]).forEach(r=>{const c=SC[r.Segment]||"#718096";
    const rc=r.ChurnRisk>=60?"#f87171":r.ChurnRisk>=30?"#fbbf24":"#6ee7b7";
    tb.innerHTML+=`<tr onclick="openDrawer('${r.CustomerID}')">
      <td><strong style="color:#93c5fd">${r.CustomerID}</strong></td>
      <td><span class="badge" style="background:${c}18;color:${c};border:1px solid ${c}30">${r.Segment}</span></td>
      <td><span style="color:${rc};font-weight:800">${r.ChurnRisk}%</span></td>
      <td>${r.Recency}d</td><td>$${fmtNum(r.Monetary)}</td>
    </tr>`;
  });
}

// ── FORECAST ──────────────────────────────────────────────────────────────────
async function loadForecast(){
  const d=await api("/api/forecast");if(!d)return;
  $$("fcTrend",d.trend==="up"?"📈 Upward":"📉 Downward");
  $$("fcGrowth",(d.growth_rate>=0?"+":"")+d.growth_rate+"%/month");
  if(d.forecast&&d.forecast.length) $$("fcNext","$"+fmtNum(d.forecast[0].revenue));
  if(d.chart)pl("cFc",d.chart,340);
}

// ── COHORT ────────────────────────────────────────────────────────────────────
async function loadCohort(){
  const d=await api("/api/charts/plotly");if(!d||!d.cohort)return;
  pl("cCoh",d.cohort,440);
}

// ── PARETO ────────────────────────────────────────────────────────────────────
async function loadPareto(){
  const d=await api("/api/pareto");if(!d)return;
  $$("p10",d.top10_revenue_pct+"%");$$("p20",d.top20_revenue_pct+"%");$$("gini",d.gini);
  const cd=await api("/api/charts/plotly");if(!cd)return;
  pl("cPar",cd.pareto,340);
}

// ── MIGRATION ────────────────────────────────────────────────────────────────
async function loadMigration(){
  const d=await api("/api/migration");if(!d)return;
  if(!d.available){$$("migMsg","Not enough date range for migration analysis (need data spanning at least 2 periods).");return;}
  $$("migMsg","");pl("cMig",d.chart,420);
}

// ── GEO ──────────────────────────────────────────────────────────────────────
async function loadGeo(){
  const d=await api("/api/geo");if(!d)return;
  const c=document.getElementById("geoContent");
  if(!d.available){c.innerHTML=`<div style="text-align:center;padding:40px;color:var(--t3)"><div style="font-size:2rem;margin-bottom:8px">🌍</div><div>${d.message||"No city column found in dataset."}</div></div>`;return;}
  c.innerHTML=`<div class="cc"><div class="cc-hdr">Top 10 Cities by Revenue</div><div id="cGeo" style="height:360px"></div></div>`;
  pl("cGeo",d.chart,360);
}

// ── CATEGORY ─────────────────────────────────────────────────────────────────
async function loadCategory(){
  const d=await api("/api/category");if(!d)return;
  const c=document.getElementById("catContent");
  if(!d.available){c.innerHTML=`<div style="text-align:center;padding:40px;color:var(--t3)"><div style="font-size:2rem;margin-bottom:8px">🏷</div><div>${d.message||"No category column found."}</div></div>`;return;}
  c.innerHTML=`<div class="cc"><div class="cc-hdr">Revenue by Product Category</div><div id="cCat" style="height:320px"></div></div>`;
  pl("cCat",d.chart,320);
}

// ── AI INSIGHTS ───────────────────────────────────────────────────────────────
async function loadAI(){
  const d=await api("/api/ai/insights");if(!d)return;
  $$("aiScore",d.score);
  const box=document.getElementById("aiInsights");box.innerHTML="";
  (d.insights||[]).forEach(i=>{box.innerHTML+=`<div class="ai-insight"><span style="font-size:1.1rem;flex-shrink:0">${i.slice(0,2)}</span><span>${i.slice(2).trim()}</span></div>`;});
}

// ── RECOMMENDATIONS ───────────────────────────────────────────────────────────
async function loadRecs(){
  const d=await api("/api/recommendations");if(!d)return;
  const c=document.getElementById("recsContent");c.innerHTML="";
  (d.recommendations||[]).forEach(r=>{
    c.innerHTML+=`<div class="rec-card" style="--rc:${r.color}">
      <div class="rec-hdr">
        <span class="rec-pri">Priority ${r.priority}</span>
        <span class="rec-title">${r.icon} ${r.title}</span>
        <span class="rec-impact ${r.impact}">${r.impact} Impact</span>
      </div>
      <div class="rec-desc">${r.description}</div>
    </div>`;
  });
}

// ── CAMPAIGN ─────────────────────────────────────────────────────────────────
async function loadCampaign(){
  const d=await api("/api/campaign");if(!d)return;
  const g=document.getElementById("camG");g.innerHTML="";
  (d.campaign||[]).forEach(s=>{const c=s.color||"#718096";
    const emails=s.emails.map(e=>`<div class="cam-row"><span class="cam-day">${e.day}</span><span class="cam-sub">${e.subject}</span></div>`).join("");
    g.innerHTML+=`<div class="seg-c" style="--sc:${c}"><div class="seg-ch"><span class="seg-ic">${s.icon}</span><span class="seg-nm" style="color:${c}">${s.segment}</span><span class="seg-cnt" style="color:${c}">${s.count} customers</span></div><div class="seg-cam">${emails}</div></div>`;
  });
}
function exportCampaign(){
  api("/api/campaign").then(d=>{if(!d)return;
    let csv="Segment,Day,Subject\n";
    (d.campaign||[]).forEach(s=>s.emails.forEach(e=>{csv+=`"${s.segment}","${e.day}","${e.subject}"\n`;}));
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob([csv],{type:"text/csv"}));
    a.download="campaign_plan.csv";a.click();
    toast("Campaign plan exported","s");
  });
}

// ── WHAT-IF ───────────────────────────────────────────────────────────────────
async function wi(){
  const r=+document.getElementById("rsl").value,f=+document.getElementById("fsl").value,m=+document.getElementById("msl").value;
  $$("rv",r);$$("fv",f);$$("mv",m);
  const d=await api(`/api/whatif?r=${r}&f=${f}&m=${m}`);if(!d)return;
  const res=document.getElementById("wiRes");
  res.style.borderColor=d.color;
  $$("wiSeg",d.icon+" "+d.Segment);
  document.getElementById("wiSeg").style.color=d.color;
  $$("wiTot",d.RFM_Total);$$("wiAct",d.action);
}

// ── QUALITY ───────────────────────────────────────────────────────────────────
async function loadQuality(){
  const d=await api("/api/quality");if(!d)return;
  const it=(lbl,val,cls)=>`<div class="qi"><div class="qi-l">${lbl}</div><div class="qi-v ${cls}">${val}</div></div>`;
  let h=`<div class="q-grid">
    ${it("Total Rows",d.total_rows,"")}
    ${it("After Cleaning",d.rows_after_cleaning,"ok")}
    ${it("Unique Customers",d.unique_customers,"ok")}
    ${it("Completeness",d.completeness_pct+"%",d.completeness_pct>=95?"ok":d.completeness_pct>=80?"warn":"bad")}
    ${it("Duplicates",d.duplicate_orders,d.duplicate_orders>0?"warn":"ok")}
    ${it("Missing Customer",d.missing_customer,d.missing_customer>0?"warn":"ok")}
    ${it("Missing Date",d.missing_date,d.missing_date>0?"warn":"ok")}
    ${it("Missing Amount",d.missing_amount,d.missing_amount>0?"warn":"ok")}
    ${it("Negative Amounts",d.negative_amounts,d.negative_amounts>0?"warn":"ok")}
    ${it("Date Range",d.date_min+" → "+d.date_max,"")}
    ${it("Min Order","$"+d.amount_min,"")}
    ${it("Avg Order","$"+d.amount_mean,"ok")}
  </div>`;
  if(d.warnings?.length){h+=`<ul class="warn-list">`;d.warnings.forEach(w=>{h+=`<li>⚠ ${w}</li>`;});h+="</ul>";}
  else{h+=`<div style="color:var(--green);font-size:.84rem;margin-top:4px">✓ No data quality issues</div>`;}
  document.getElementById("qContent").innerHTML=h;
}

// ── OV FILTER (chip clicks) ───────────────────────────────────────────────────
function ovFilter(seg,el){
  S.ovFilter=seg;
  document.querySelectorAll(".seg-chip").forEach(c=>{
    c.classList.remove("active");c.style.background="";c.style.borderColor="";
  });
  el.classList.add("active");el.style.background=SC[seg]||"var(--blue)";el.style.borderColor=SC[seg]||"var(--blue)";
  document.querySelectorAll("#sumB tr").forEach(tr=>{
    const s=tr.dataset.seg;
    tr.style.display=(seg==="All"||s===seg)?"":"none";
  });
}

// ── EXPORT ────────────────────────────────────────────────────────────────────
function exportCSV(){window.location.href="/api/export/csv";toast("CSV download started","s");}
function exportReport(){window.location.href="/api/export/report";toast("HTML report download started","s");}

// ── THEME / CHART RELOAD ──────────────────────────────────────────────────────
var _lastChartData = null;
function reloadChartsForTheme(mode){
  // Re-render all loaded charts with updated background
  const bg = mode==="light" ? "#ffffff" : "rgba(0,0,0,0)";
  const fc = mode==="light" ? "#1e293b" : "#cbd5e1";
  const gc = mode==="light" ? "#e2e8f0" : "#1e293b";
  const ids=["cBar","cDonut","cTree","cR","cM","cSc","cHm","cCLV","cCh","cPar","cCoh","cGeo","cCat","cFc"];
  ids.forEach(id=>{
    const el=document.getElementById(id);
    if(el && el._fullLayout){
      Plotly.relayout(id,{
        paper_bgcolor: bg, plot_bgcolor: bg,
        "font.color": fc,
        "xaxis.gridcolor": gc, "yaxis.gridcolor": gc,
      });
    }
  });
}

// ── CHATBOT — handled by inline script in index.html ─────────────────────────

// ── STATUS / CHIP ─────────────────────────────────────────────────────────────
function updateChip(st){
  document.getElementById("sDot").className="dot"+(st.ready?" on":"");
  document.getElementById("sTxt").textContent=st.ready?`${st.source} · ${st.customers} customers`:"No data loaded";
}
function setLastUpd(){$$("lastUpd","Updated "+new Date().toLocaleTimeString());}
function showExportBtns(){document.getElementById("expBtn").style.display="";document.getElementById("rptBtn").style.display="";}

// ── OV / TOAST ────────────────────────────────────────────────────────────────
function showOv(m){document.getElementById("ovMsg").textContent=m;document.getElementById("ov").classList.add("show");}
function hideOv(){document.getElementById("ov").classList.remove("show");}
function toast(msg,type="i"){
  const s=document.getElementById("tsStack");const el=document.createElement("div");
  el.className=`ts ${type}`;
  el.innerHTML=`<span>${{s:"✓",e:"✕",w:"⚠",i:"ℹ"}[type]||"ℹ"}</span><span>${msg}</span>`;
  s.appendChild(el);requestAnimationFrame(()=>el.classList.add("show"));
  setTimeout(()=>{el.classList.remove("show");setTimeout(()=>el.remove(),300);},4200);
}

// ── UTILS ─────────────────────────────────────────────────────────────────────
function $$(id,v){const e=document.getElementById(id);if(e)e.textContent=v;}
function fmtNum(n){
  if(n===undefined||n===null)return "—";
  if(n>=1e9)return (n/1e9).toFixed(1)+"B";
  if(n>=1e6)return (n/1e6).toFixed(1)+"M";
  if(n>=1e3)return (n/1e3).toFixed(1)+"k";
  return Number(n).toLocaleString(undefined,{maximumFractionDigits:2});
}

// Auto-resize all visible Plotly charts when window resizes
window.addEventListener("resize", ()=>{
  document.querySelectorAll(".js-plotly-plot").forEach(el=>{
    try { Plotly.Plots.resize(el); } catch(_) {}
  });
});
