/// <reference types="vite/client" />
import React, {useEffect, useState} from "react";
import {createRoot} from "react-dom/client";
import {api, base} from "./api";
import {matchesLeadSearch} from "./leadSearch";
import {DiscoveryLocation, type Place} from "./DiscoveryLocation";
import "./style.css";

type Lead = {id:number;company:string;contact:string;email:string|null;industry:string;status:string;source:string};
type Row = {id:number;lead_id:number;[key:string]:any};
const pages = ["Overview","Discovery","Lead Pipeline","Research Reports","Approval Inbox","Follow-ups","Jobs","Integrations"];
function App(){
 const [page,setPage]=useState("Overview");
 const [leads,setLeads]=useState<Lead[]>([]);
 const [research,setResearch]=useState<Row[]>([]);
 const [drafts,setDrafts]=useState<Row[]>([]);
 const [followups,setFollowups]=useState<Row[]>([]);
 const [metrics,setMetrics]=useState<Record<string,number>>({});
 const [loading,setLoading]=useState(true);
 const [error,setError]=useState("");
 const [toast,setToast]=useState("");
 const [modal,setModal]=useState("");
 const [selected,setSelected]=useState<number>(0);
 const [search,setSearch]=useState("");
 const [categories,setCategories]=useState<string[]>([]);
 const [notes,setNotes]=useState<Row[]>([]);
 const [editing,setEditing]=useState<Lead|null>(null);
 const [discoveryBusy,setDiscoveryBusy]=useState(false);
 const [place,setPlace]=useState<Place|null>(null);
 const [radius,setRadius]=useState(3000);
 const [intel,setIntel]=useState<any>(null);
 const [candidates,setCandidates]=useState<{title:string;url:string}[]>([]);
 const [intelBusy,setIntelBusy]=useState(false);
 const [jobs,setJobs]=useState<Row[]>([]);
 const [schedules,setSchedules]=useState<Row[]>([]);
 const [integrations,setIntegrations]=useState<Record<string,{configured:boolean;live_verified:boolean}>>({});
 useEffect(()=>{
  if(page==="Integrations")void api("/integrations").then(setIntegrations).catch(e=>setError(String(e)));
 },[page]);
 async function loadJobs(){
  try{const [j,s]=await Promise.all([api("/jobs"),api("/schedules")]);setJobs(j);setSchedules(s)}
  catch(e){setError(String(e))}
 }
 useEffect(()=>{
  if(page!=="Jobs")return;
  void loadJobs();const timer=setInterval(()=>void loadJobs(),5000);
  return ()=>clearInterval(timer);
 },[page]);
 async function reload(){
  setLoading(true);
  try{
   const [l,r,d,f,m]=await Promise.all(["/leads","/research","/drafts","/followups","/overview"].map(p=>api(p)));
   setLeads(l);setResearch(r);setDrafts(d);setFollowups(f);setMetrics(m);setError("");
  }catch(e){setError(String(e));}finally{setLoading(false);}
 }
 useEffect(()=>{void reload()},[page]);
 useEffect(()=>{void api("/discovery/categories").then(setCategories).catch(e=>setError(String(e)))},[]);
 useEffect(()=>{if(toast){const t=setTimeout(()=>setToast(""),3500);return ()=>clearTimeout(t)}},[toast]);
 async function action(path:string,method:string,data?:unknown){
  try{await api(path,method,data);setModal("");setToast("Saved successfully");await reload();}
  catch(e){setError(String(e));}
 }
 const name=(id:number)=>leads.find(l=>l.id===id)?.company||"Unknown lead";
 function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();const values=Object.fromEntries(new FormData(e.currentTarget).entries());
  if(modal==="Edit lead"&&editing) void action("/leads/"+editing.id,"PUT",{...values,email:values.email||null});
  if(modal==="Note") void action("/leads/"+selected+"/notes","POST",values);
  if(modal==="Lead") void action("/leads","POST",{...values,email:values.email||null});
  if(modal==="Research") void action("/leads/"+selected+"/research","PUT",values);
  if(modal==="Draft") void action("/drafts","POST",{...values,lead_id:selected});
  if(modal==="Follow-up") void action("/followups","POST",{lead_id:selected,due_at:values.due_at});
 }
 function open(kind:string,id=0){setSelected(id||leads[0]?.id||0);setModal(kind)}
 async function runDiscovery(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();
  const form=new FormData(e.currentTarget);
  if(!place){setError("Find a ZIP / PIN code or select a map location first.");return;}
  if(!form.getAll("categories").length){setError("Select at least one business category.");return;}
  setDiscoveryBusy(true);setError("");
  try{
   const payload={latitude:place.latitude,longitude:place.longitude,radius_m:Number(form.get("radius")),limit:Number(form.get("limit")),categories:form.getAll("categories")};
   const interval=Number(form.get("interval"));
   if(interval){await api("/schedules","POST",{kind:"discovery",payload,interval_minutes:interval});setToast("Discovery schedule saved")}
   else{await api("/jobs","POST",{kind:"discovery",payload});setToast("Discovery queued. View progress in Jobs.")}
  }catch(err){setError(String(err))}finally{setDiscoveryBusy(false)}
 }
 async function openNotes(id:number){
  setSelected(id);setNotes([]);setModal("Note");
  try{setNotes(await api("/leads/"+id+"/notes"))}catch(e){setError(String(e))}
 }
 async function openIntel(id:number){
  setSelected(id);setIntel(null);setCandidates([]);setModal("Intelligence");
  try{setIntel(await api("/leads/"+id+"/intelligence"))}catch(e){setError(String(e))}
 }
 async function intelAction(operation:string, website?:string){
  setIntelBusy(true);setError("");
  try{
   const result=await api("/leads/"+selected+"/"+operation,operation==="website"?"PUT":"POST",website?{website}:undefined);
   if(operation==="website-candidates") setCandidates(result.candidates);
   else setIntel(result);
  }catch(e){setError(String(e))}finally{setIntelBusy(false)}
 }
 async function queueIntel(kind:"crawl"|"analyse"){
  try{await api("/jobs","POST",{kind,payload:{lead_id:selected}});setToast("Job queued. View progress in Jobs.");setModal("");setPage("Jobs")}
  catch(e){setError(String(e))}
 }
 async function jobAction(path:string){
  try{await api(path,"PUT");setError("");await loadJobs()}catch(e){setError(String(e));await loadJobs()}
 }
 const pending=drafts.filter(d=>d.status==="Pending");
 const fields:Record<string,string[]>={Lead:["company","contact","email","industry"],Research:["summary","evidence_url","evidence_excerpt","unknowns"],Draft:["subject","body"],"Follow-up":["due_at"]};
 return <div className="shell">
 <aside><div className="brand"><span className="logo">T</span><div>Taurus<small>CLIENT INTELLIGENCE</small></div></div>
 <div className="navlabel">WORKSPACE</div>
 {pages.map(p=><button key={p} className={"nav "+(page===p?"active":"")} onClick={()=>{setPage(p);setSearch("")}}>{p}{p==="Approval Inbox"&&<b>{pending.length}</b>}</button>)}
 <div className="asidefoot">Team Taurus<br/><small>Internal workspace</small></div></aside>
 <main><header><span>Workspace / {page}</span><span className="avatar">TT</span></header>
 <section><div className="eyebrow">TAURUS WORKSPACE</div><h1>{page}</h1>
 <p className="muted">{({"Overview":"Your pipeline and activity at a glance.","Lead Pipeline":"Manage your prospect records.","Research Reports":"Evidence and research saved for your prospects.","Approval Inbox":"Review outreach before any sending.","Follow-ups":"Track upcoming contact reminders."} as Record<string,string>)[page]}</p>
 {error&&<div className="error">{error} <button onClick={()=>{void reload();if(page==="Jobs")void loadJobs()}}>Retry</button></div>}
 {loading&&<p>Loading workspace…</p>}
 {!loading&&page==="Overview"&&<>
 <div className="stats">{[["Prospects",metrics.leads],["Qualified",metrics.qualified],["Pending approval",metrics.pending],["Scheduled follow-ups",metrics.followups]].map(([label,n])=><article key={label}><small>{label}</small><strong>{n??0}</strong></article>)}</div>
 <div className="panel"><div className="panelhead"><h2>Recent prospects</h2><button onClick={()=>setPage("Lead Pipeline")}>View pipeline</button></div>
 {leads.length?leads.slice(0,5).map(l=><div className="row" key={l.id}><span>{l.company}</span><span className="pill">{l.status}</span></div>):<p className="empty">No prospects yet. Add your first lead in the pipeline.</p>}</div>
 <div className="panel"><h2>Approval queue</h2><p className="muted">{pending.length} drafts awaiting review</p><button onClick={()=>setPage("Approval Inbox")}>Open inbox</button></div></>}
 {!loading&&page==="Discovery"&&<div className="panel"><h2>Find businesses on OpenStreetMap</h2>
 <form className="discovery-form" onSubmit={runDiscovery}>
 <DiscoveryLocation place={place} onChange={setPlace} radius={radius}/>
 <label>Radius in metres<input name="radius" type="number" min="100" max="50000" value={radius} onChange={e=>setRadius(Number(e.target.value))} required/></label>
 <label>Maximum new leads<input name="limit" type="number" min="1" max="500" defaultValue="50" required/></label>
 <label>Schedule<select name="interval"><option value="0">Run once</option><option value="1440">Daily</option><option value="10080">Weekly</option></select></label>
 <fieldset><legend>Business categories</legend>{categories.map(c=><label key={c}><input type="checkbox" name="categories" value={c}/> {c}</label>)}</fieldset>
 <button className="primary" disabled={discoveryBusy||!categories.length}>{discoveryBusy?"Submitting…":"Submit discovery"}</button>
 </form></div>}
 {!loading&&page==="Jobs"&&<><div className="panel"><h2>Job history</h2><button onClick={()=>void loadJobs()}>Refresh</button>
 {jobs.length?jobs.map(j=><div className="row" key={j.id}><span>#{j.id} · {j.kind} · {j.status} · Attempt {j.attempts}</span><span>{j.status==="Completed"&&j.kind==="discovery"?`${j.result?.created??0} added · ${j.result?.existing??0} already known`:j.error}</span>{["Pending","Running"].includes(j.status)&&<button onClick={()=>void jobAction("/jobs/"+j.id+"/cancel")}>Cancel</button>}</div>):<p className="empty">No jobs yet.</p>}</div>
 <div className="panel"><h2>Schedules</h2>{schedules.length?schedules.map(s=><div className="row" key={s.id}><span>#{s.id} · Every {s.interval_minutes} minutes · {s.enabled?"Active":"Paused"}</span><button onClick={()=>void jobAction("/schedules/"+s.id+"/"+(s.enabled?"pause":"resume"))}>{s.enabled?"Pause":"Resume"}</button></div>):<p className="empty">Create a schedule from Discovery.</p>}</div></>}
 {!loading&&page==="Integrations"&&<div className="panel"><h2>Provider configuration</h2>
 {Object.entries(integrations).map(([name,value])=><div className="row" key={name}><b>{name}</b><span>{value.configured?"Configured":"Not configured"} · Live verification pending</span></div>)}
 <p className="muted">Set provider credentials in the backend environment and restart the API and worker.</p></div>}
 {!loading&&page==="Lead Pipeline"&&<div className="panel"><div className="panelhead"><input placeholder="Search prospects" value={search} onChange={e=>setSearch(e.target.value)}/><a href={base+"/leads-export"} download>Export CSV</a><button className="primary" onClick={()=>open("Lead")}>Add lead</button></div>
 {leads.filter(l=>matchesLeadSearch(l, search)).map(l=><div className="record" key={l.id}><div className="row"><b>{l.company}</b><span className="pill">{l.status}</span></div><p className="muted">{l.contact} · {l.industry} · {l.email}</p><div className="actions"><button onClick={()=>{setEditing(l);open("Edit lead",l.id)}}>Edit lead</button><button onClick={()=>void openNotes(l.id)}>Notes</button><button onClick={()=>void openIntel(l.id)}>Intelligence</button>{["Research","Draft","Follow-up"].map(k=><button key={k} onClick={()=>open(k,l.id)}>{k}</button>)}</div></div>)}
 {!leads.length&&<p className="empty">No leads yet.</p>}</div>}
 {!loading&&page==="Research Reports"&&<div className="panel">{research.length?research.map(r=><div className="record" key={r.id}><h2>{name(r.lead_id)}</h2><p>{r.summary}</p><p className="muted">Evidence: {r.evidence_url}</p><p>{r.evidence_excerpt}</p><p>Unknowns: {r.unknowns}</p><button onClick={()=>open("Research",r.lead_id)}>Edit research</button></div>):<p className="empty">Add research from a lead in the pipeline.</p>}</div>}
 {!loading&&page==="Approval Inbox"&&<div className="panel">{drafts.length?drafts.map(d=><div className="record" key={d.id}><div className="row"><b>{name(d.lead_id)} · {d.subject}</b><span className="pill">{d.status}</span></div><p className="bodytext">{d.body}</p>{d.status==="Pending"&&<button className="primary" onClick={()=>{if(confirm("Approve this draft? No email will be sent.")) void action("/drafts/"+d.id+"/approve","PUT")}}>Approve draft</button>}</div>):<p className="empty">No drafts awaiting review.</p>}</div>}
 {!loading&&page==="Follow-ups"&&<div className="panel">{followups.length?followups.map(f=><div className="row" key={f.id}><span>{name(f.lead_id)} · {new Date(f.due_at).toLocaleString()} · {f.status}</span>{f.status==="Scheduled"&&<button onClick={()=>{if(confirm("Cancel this follow-up?")) void action("/followups/"+f.id+"/cancel","PUT")}}>Cancel</button>}</div>):<p className="empty">Schedule a follow-up from the pipeline.</p>}</div>}
 </section></main>
 {toast&&<div className="toast">{toast}</div>}
 {modal==="Intelligence"&&<div className="overlay"><div className="dialog"><h2>Business intelligence</h2><p>{name(selected)}</p>
 {error&&<p className="error">{error}</p>}
 <div className="actions"><button disabled={intelBusy} onClick={()=>void intelAction("website-candidates")}>Find website</button></div>
 {candidates.map((c,i)=><div className="record" key={i}><b>{c.title}</b><p>{c.url}</p><button disabled={intelBusy} onClick={()=>void intelAction("website",c.url)}>Select as website</button></div>)}
 {intel&&<form onSubmit={e=>{e.preventDefault();const url=String(new FormData(e.currentTarget).get("website"));void intelAction("website",url)}}>
 <label>Confirmed business website<input key={intel.website} name="website" type="url" required defaultValue={intel.website}/></label><button disabled={intelBusy}>Save website</button></form>}
 <div className="actions"><button disabled={intelBusy||!intel?.website} onClick={()=>void queueIntel("crawl")}>Queue website research</button><button disabled={intelBusy||!intel?.markdown} onClick={()=>void queueIntel("analyse")}>Queue business analysis</button></div>
 {intel?.markdown&&<details><summary>Research evidence</summary><pre className="bodytext">{intel.markdown}</pre></details>}
 {intel?.report?.summary&&<div className="record"><h3>Score {intel.report.total}/100 · {intel.report.category}</h3><p>{intel.report.summary}</p><p>{intel.report.scoring.explanation}</p>
 {intel.report.findings.map((f:any,i:number)=><p key={i}>{f.kind}: {f.observation} · {f.evidence} · {f.source_url}</p>)}
 {intel.report.opportunities.map((o:any,i:number)=><div key={i}><b>{o.service}</b><p>{o.potential_problem} — {o.solution}</p><p>{o.evidence} · {o.confidence}</p></div>)}</div>}
 {intelBusy&&<p>Working…</p>}<button onClick={()=>setModal("")}>Close</button></div></div>}
 {modal&&modal!=="Intelligence"&&<div className="overlay"><form className="dialog" onSubmit={submit}><h2>{modal}</h2>
 {modal!=="Lead"&&modal!=="Edit lead"&&modal!=="Note"&&<label>Lead<select value={selected} onChange={e=>setSelected(Number(e.target.value))}>{leads.map(l=><option key={l.id} value={l.id}>{l.company}</option>)}</select></label>}
 {modal==="Edit lead"&&editing&&<>{(["company","contact","email","industry","source"] as const).map(f=><label key={f}>{f}<input name={f} defaultValue={editing[f]||""} required={f==="company"}/></label>)}<label>Status<select name="status" defaultValue={editing.status}>{["New","Researching","Qualified","Assigned","Contacted","Meeting Scheduled","Proposal Sent","Converted","Not Interested"].map(s=><option key={s}>{s}</option>)}</select></label></>}
 {modal==="Note"&&<><p>{name(selected)}</p>{notes.map(n=><p key={n.id}>{n.body}</p>)}<label>New note<textarea name="body" required maxLength={10000}/></label></>}
 {fields[modal]?.map(f=>{const initial=modal==="Research"?research.find(r=>r.lead_id===selected)?.[f]||"":"";return <label key={f+"-"+selected}>{f.replaceAll("_"," ")}{["summary","body","evidence_excerpt","unknowns"].includes(f)?<textarea name={f} defaultValue={initial} required={f==="body"}/>:<input name={f} defaultValue={initial} type={f==="due_at"?"datetime-local":f==="email"?"email":"text"} required={["company","subject","due_at"].includes(f)}/>}</label>})}
 <div className="actions"><button type="button" onClick={()=>setModal("")}>Cancel</button><button className="primary">Save</button></div></form></div>}
 </div>
}
createRoot(document.getElementById("root")!).render(<App/>);




