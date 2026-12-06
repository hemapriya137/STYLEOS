"use client";
import { useEffect, useState } from "react";
import { api } from "../api";

type Collection = {id: string; title: string; notes: string; items: string[]; palette?: string[]};
type Asset = {id: string; name: string; photos: string[]};

export default function CreativeCollection({kind, assets}: {kind:"moodboards"|"lookbooks"; assets: Asset[]}) {
  const [saved,setSaved] = useState<Collection[]>([]);
  const [draft,setDraft] = useState<Collection>();
  const [palette,setPalette] = useState("");
  const [message,setMessage] = useState("");
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(false);
  const singular = kind === "moodboards" ? "moodboard" : "lookbook";
  useEffect(() => {
    let active = true;
    api<Collection[]>("/"+kind).then(items => {if (active) setSaved(items);})
      .catch(problem => {if (active) setError(problem.message);});
    return () => {active = false;};
  },[kind]);
  function select(item?: Collection) {
    setDraft(item); setPalette(item?.palette?.join(", ") ?? ""); setError(""); setMessage("");
  }
  async function save() {
    if (!draft) return;
    setBusy(true); setError(""); setMessage("");
    try {
      const body = {...draft,palette:palette.split(",").map(c => c.trim()).filter(Boolean)};
      const {id} = await api<{id:string}>("/"+kind+(draft.id ? "/"+draft.id : ""),draft.id ? "PUT" : "POST",body);
      setSaved(await api("/"+kind)); setDraft({...body,id}); setMessage("Saved.");
    } catch (problem) {setError((problem as Error).message);}
    finally {setBusy(false);}
  }
  return <>
    <div className="toolbar"><label>Saved {kind}<select value={draft?.id ?? ""} onChange={e => select(saved.find(item => item.id === e.target.value))}>
      <option value="">Select a {singular}</option>{saved.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}</select></label>
      <button className="button primary" onClick={() => select({id:"",title:"",notes:"",items:[]})}>New {singular}</button></div>
    {error && <p className="error" role="alert">{error}</p>}{message && <p role="status">{message}</p>}
    {draft && <>
      <form className="panel stack" onSubmit={event => {event.preventDefault(); void save();}}>
        <label>Title<input required maxLength={100} value={draft.title} onChange={e => setDraft({...draft,title:e.target.value})}/></label>
        <label>Notes<textarea maxLength={4000} value={draft.notes} onChange={e => setDraft({...draft,notes:e.target.value})}/></label>
        {kind === "moodboards" && <label>Palette (up to eight comma-separated hex colors)<input placeholder="#a68a72, #292524" value={palette} onChange={e => setPalette(e.target.value)}/></label>}
        <label>Add {kind === "moodboards" ? "wardrobe piece" : "outfit"}<select value="" disabled={draft.items.length >= 40} onChange={e => {
          if(e.target.value) setDraft({...draft,items:[...draft.items,e.target.value]});
        }}><option value="">Choose an item</option>{assets.filter(a => !draft.items.includes(a.id)).map(a => <option key={a.id} value={a.id}>{a.name}</option>)}</select></label>
        <div className="toolbar"><button className="button primary" disabled={busy}>Save {singular}</button>
          <button type="button" className="button secondary" onClick={() => window.print()}>Print preview</button></div>
      </form>
      <section className="collection-print"><h2>{draft.title || "Untitled"}</h2><p>{draft.notes}</p>
        {kind === "moodboards" && <div className="toolbar">{palette.split(",").map(c => c.trim()).filter(c => /^#[0-9a-f]{6}$/i.test(c)).map((color,i) =>
          <span className="swatch" key={i} style={{background:color}} aria-label={color}/>)}</div>}
        <div className="feature-grid">{draft.items.map((id,index) => {
          const asset = assets.find(item => item.id === id);
          if (!asset) return null;
          return <article key={id}><h3>{asset.name}</h3><div className="collection-photos">{asset.photos.map(photo =>
            // eslint-disable-next-line @next/next/no-img-element
            <img key={photo} src={photo} alt={asset.name}/>)}</div>
            <div className="toolbar collection-controls"><button type="button" className="button secondary" disabled={index === 0} onClick={() => {
              const items = [...draft.items]; [items[index-1],items[index]] = [items[index],items[index-1]]; setDraft({...draft,items});
            }}>Move earlier</button><button type="button" className="button secondary" onClick={() => setDraft({...draft,items:draft.items.filter(item => item !== id)})}>Remove</button></div></article>;
        })}</div>
      </section>
    </>}
  </>;
}
