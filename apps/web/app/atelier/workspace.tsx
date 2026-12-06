"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { CalendarDays, ChartNoAxesColumn, Heart, House, Layers3, Luggage, Palette, Settings, Shirt, Sparkles, UserRound, WashingMachine } from "lucide-react";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import { api, ApiError } from "../api";
import CreativeCollection from "./collection";
import TravelPlanner from "./travel";
import { blankGarment, categories, laundry, themes, type Profile, type Garment, type GarmentInput, type Outfit, type Look, type Event, type Stats } from "./models";

const navigation = [
  ["Overview", House], ["Wardrobe", Shirt], ["Stylist", Sparkles], ["Outfit Studio", Layers3],
  ["Moodboards", Layers3], ["Lookbooks", Layers3], ["Calendar", CalendarDays], ["Travel Planner", Luggage],
  ["Laundry", WashingMachine], ["Analytics", ChartNoAxesColumn], ["Settings", Settings],
] as const;
type Section = typeof navigation[number][0];
function today() {
  const now = new Date();
  return [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(value => String(value).padStart(2, "0")).join("-");
}

async function loadWardrobe(): Promise<Garment[]> {
  const result: Garment[] = [];
  for (;;) {
    const batch = await api<Garment[]>(`/garments?limit=100&offset=${result.length}`);
    result.push(...batch);
    if (batch.length < 100) return result;
  }
}

function GarmentPhoto({garment}: {garment: Garment}) {
  return garment.has_image ?
    // eslint-disable-next-line @next/next/no-img-element
    <img src={`/api/v1/garments/${garment.id}/image`} alt={garment.name} loading="lazy"/> :
    <Shirt strokeWidth={1} size={38} aria-hidden/>;
}

function arrange(ids: string[]) {
  const columns = ids.length <= 4 ? Math.min(2, ids.length) : Math.ceil(Math.sqrt(ids.length));
  const rows = Math.ceil(ids.length / columns);
  return ids.map((garment_id, index) => ({
    garment_id, x: (index % columns + .5) * 100 / columns,
    y: (Math.floor(index / columns) + .5) * 100 / rows,
    angle: 0, scale: Math.min(1.45, 3.6 / Math.max(columns, rows)),
  }));
}

export default function Atelier() {
  const router = useRouter();
  const [section, setSection] = useState<Section>("Overview");
  const [profile, setProfile] = useState<Profile>();
  const [garments, setGarments] = useState<Garment[]>([]);
  const [outfits, setOutfits] = useState<Outfit[]>([]);
  const [events, setEvents] = useState<Event[]>([]);
  const [stats, setStats] = useState<Stats>();
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [draft, setDraft] = useState<GarmentInput | null>(null);
  const [editing, setEditing] = useState<string>();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [favorites, setFavorites] = useState(false);
  const [archive, setArchive] = useState(false);
  const [page, setPage] = useState(0);
  const [looks, setLooks] = useState<Look[]>();
  const [studio, setStudio] = useState<Outfit>();
  const [active, setActive] = useState<string>();
  const [previewTheme, setPreviewTheme] = useState<string>();

  const reload = useCallback(async () => {
    const [all, saved, calendar, totals] = await Promise.all([
      loadWardrobe(), api<Outfit[]>("/outfits"), api<Event[]>("/calendar"), api<Stats>("/analytics"),
    ]);
    setGarments(all); setOutfits(saved); setEvents(calendar); setStats(totals);
  }, []);

  useEffect(() => {
    let alive = true;
    api<Profile>("/me").then(async user => {
      if (!alive) return;
      setProfile(user);
      if (!user.onboarded) setSection("Settings");
      await reload();
    }).catch(problem => {
      if (!alive) return;
      if (problem instanceof ApiError && problem.status === 401) router.replace("/login");
      else setError(problem.message);
    });
    return () => { alive = false; };
  }, [reload, router]);

  const [visible, setVisible] = useState<Garment[]>([]);
  useEffect(() => {
    if (section !== "Wardrobe" || !profile) return;
    let alive = true;
    const timer = setTimeout(() => {
      const query = new URLSearchParams({search, category, favorites:String(favorites), archive:String(archive), limit:"24", offset:String(page * 24)});
      api<Garment[]>(`/garments?${query}`)
        .then(items => { if (alive) setVisible(items); })
        .catch(problem => { if (alive) setError(problem.message); });
    }, 200);
    return () => { alive = false; clearTimeout(timer); };
  }, [search, category, favorites, archive, page, section, profile, stats]);

  async function perform(action: () => Promise<void>, message = "") {
    if (busy) return;
    setBusy(true); setError(""); setNotice("");
    try { await action(); setNotice(message); }
    catch (problem) {
      if (problem instanceof ApiError && problem.status === 401) router.replace("/login");
      else setError((problem as Error).message);
    }
    finally { setBusy(false); }
  }

  function edit(garment?: Garment) {
    setDraft(garment ?? blankGarment);
    setEditing(garment?.id);
  }

  function saveGarment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!draft) return;
    const file = new FormData(event.currentTarget).get("photo") as File | null;
    void perform(async () => {
      const {id} = await api<{id: string}>(editing ? "/garments/" + editing : "/garments", editing ? "PUT" : "POST", {...draft,color:draft.color.trim() || "Unknown"});
      setEditing(id);
      if (file?.size) {
        const form = new FormData();
        form.append("file", file);
        try {
          const result = await api<{suggested_color: string}>(`/garments/${id}/image`, "PUT", form);
          if (!draft.color.trim() || draft.color === "Unknown") await api("/garments/" + id, "PUT", {...draft, color: result.suggested_color});
        } catch (problem) {
          await reload();
          throw new Error("Garment details saved. Photo upload needs attention. " + (problem as Error).message);
        }
      }
      setDraft(null); setEditing(undefined); await reload();
    }, "Garment saved.");
  }

  const byId = new Map(garments.map(garment => [garment.id, garment]));
  const currentTheme = previewTheme ?? profile?.theme ?? "atelier";

  function openOutfit(outfit?: Outfit) {
    const ids = outfit?.garment_ids.filter(id => byId.has(id)) ?? [];
    setStudio(outfit ? {...outfit, layers: outfit.layers.length ? outfit.layers : arrange(ids)} : undefined);
    setActive(undefined);
  }

  function navigate(name: Section) {
    if (name === "Outfit Studio" && !studio) openOutfit(outfits[0]);
    if (name !== "Settings") setPreviewTheme(undefined);
    setSection(name); setError(""); setNotice("");
    window.scrollTo({top: 0, behavior: "instant"});
  }

  return <main className="workspace" data-theme={currentTheme}>
    <aside className="sidebar">
      <Link href="/" className="wordmark">STYLE<span>OS</span></Link>
      <nav aria-label="Atelier">{navigation.map(([name, Icon]) => <button key={name} aria-current={section === name ? "page" : undefined}
        onClick={() => navigate(name)}><Icon size={18}/> {name}</button>)}</nav>
      <button className="signout" onClick={() => void perform(async () => { await api("/auth/logout","POST"); router.replace("/"); })}>Sign out</button>
    </aside>
    <div className="work-body">
      <header className="work-header"><p className="eyebrow">PERSONAL ATELIER</p><h1>{section}</h1></header>
      {error && <p role="alert" className="error">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {!profile && !error && <p role="status">Opening your atelier…</p>}

      {profile && section === "Overview" && <>
        <section className="welcome"><div><p className="eyebrow">YOUR DIGITAL WARDROBE</p><h2>Wear more of<br/>what you own.</h2>
          <div className="toolbar"><button className="button primary" onClick={() => {navigate("Wardrobe"); edit();}}>Add a garment</button>
            <button className="button secondary" onClick={() => navigate("Stylist")}>Find an outfit</button></div></div></section>
        {stats && <MetricGrid stats={stats}/>}
        <h2>Recently added</h2>
        {garments.length ? <div className="garments">{garments.slice(0,4).map(g => <article key={g.id}><div className="garment-photo"><GarmentPhoto garment={g}/></div><h3>{g.name}</h3></article>)}</div> :
          <p className="empty">Add your first piece to start building looks from your wardrobe.</p>}
        <h2>Upcoming looks</h2>
        {events.some(item => item.day >= today()) ? <ul>{events.filter(item => item.day >= today()).slice(-5).reverse().map(item => <li key={item.id}>{item.day} · {item.title}</li>)}</ul> : <p className="empty">Schedule an outfit to see it here.</p>}
      </>}

      {profile && section === "Wardrobe" && <>
        <div className="toolbar">
          <label>Search wardrobe<input type="search" value={search} onChange={e => {setSearch(e.target.value); setPage(0);}}/></label>
          <label>Category<select value={category} onChange={e => {setCategory(e.target.value); setPage(0);}}>
            <option value="">All categories</option>{[...new Set([...categories,...garments.map(g => g.category)])].sort().map(c => <option key={c}>{c}</option>)}
          </select></label>
          <button className="button secondary" aria-pressed={favorites} onClick={() => {setFavorites(!favorites); setPage(0);}}><Heart size={16} fill={favorites ? "currentColor" : "none"}/> Favorites</button>
          <label className="check"><input type="checkbox" checked={archive} onChange={e => {setArchive(e.target.checked); setPage(0);}}/> View archive</label>
          <button className="button primary" onClick={() => edit()}>Add garment</button>
        </div>
        {draft && <form className="panel stack" onSubmit={saveGarment}>
          <h2>{editing ? "Edit garment" : "New garment"}</h2>
          <div className="fields">
            <label>Name<input required maxLength={100} value={draft.name} onChange={e => setDraft({...draft,name:e.target.value})}/></label>
            <label>Category<input required maxLength={100} list="categories" value={draft.category} onChange={e => setDraft({...draft,category:e.target.value})}/></label>
            <datalist id="categories">{categories.map(c => <option key={c} value={c}/>)}</datalist>
            <label>Color<input maxLength={100} placeholder="Leave blank to sample the photo" value={draft.color === "Unknown" ? "" : draft.color} onChange={e => setDraft({...draft,color:e.target.value})}/></label>
            <label>Laundry<select value={draft.laundry} onChange={e => setDraft({...draft,laundry:e.target.value})}>{laundry.map(item => <option key={item}>{item}</option>)}</select></label>
          </div>
          <label>Photo<input type="file" name="photo" accept="image/jpeg,image/png,image/webp"/></label>
          <label>Notes<textarea maxLength={2000} value={draft.notes} onChange={e => setDraft({...draft,notes:e.target.value})}/></label>
          <label className="check"><input type="checkbox" checked={draft.favorite} onChange={e => setDraft({...draft,favorite:e.target.checked})}/> Favorite</label>
          <label className="check"><input type="checkbox" checked={draft.archived} onChange={e => setDraft({...draft,archived:e.target.checked})}/> Archived</label>
          <div className="toolbar"><button className="button primary" disabled={busy}>Save garment</button><button type="button" className="button secondary" disabled={busy} onClick={() => setDraft(null)}>Close</button>
            {editing && <button type="button" className="button danger" disabled={busy} onClick={() => {
              if (confirm("Permanently delete this garment and its photo?")) void perform(async () => {await api("/garments/" + editing,"DELETE"); setDraft(null); await reload();},"Garment deleted.");
            }}>Delete garment</button>}</div>
        </form>}
        {visible.length ? <div className="garments">{visible.map(g => <article key={g.id} className="wardrobe-tile">
          <button className="garment-card" onClick={() => {edit(g); window.scrollTo({top:0,behavior:"instant"});}}><div className="garment-photo"><GarmentPhoto garment={g}/></div>
            <h3>{g.name}</h3><p>{g.category} · {g.color}</p>
          </button>
          <button className="favorite-control" aria-label={`${g.favorite ? "Remove favorite" : "Favorite"}: ${g.name}`} aria-pressed={Boolean(g.favorite)} disabled={busy}
            onClick={() => void perform(async () => {
              await api("/garments/"+g.id,"PUT",{...g,favorite:!g.favorite});
              setVisible(items => items.map(item => item.id === g.id ? {...item,favorite:!g.favorite} : item));
              if (editing === g.id) setDraft(current => current ? {...current,favorite:!g.favorite} : null);
              await reload();
            })}><Heart size={19} fill={g.favorite ? "currentColor" : "none"}/></button>
        </article>)}</div> : <p className="empty">No pieces match this view.</p>}
        {(page > 0 || visible.length === 24) && <div className="toolbar"><button className="button secondary" disabled={!page} onClick={() => setPage(page-1)}>Previous</button><button className="button secondary" disabled={visible.length < 24} onClick={() => setPage(page+1)}>Next</button></div>}
      </>}

      {profile && section === "Stylist" && <>
        <form className="panel stack" onSubmit={event => {
          event.preventDefault();
          const input = new FormData(event.currentTarget);
          void perform(async () => setLooks(await api<Look[]>("/recommendations","POST",{
            occasion: input.get("occasion"), required: input.get("required") ? [input.get("required")] : [],
            temperature: input.get("temperature") === "" ? null : Number(input.get("temperature")),
          })));
        }}>
          <h2>Find an outfit in your wardrobe</h2>
          <div className="fields"><label>Occasion<input name="occasion" defaultValue="Everyday" maxLength={300}/></label>
            <label>Must include<select name="required"><option value="">Any piece</option>{garments.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}</select></label>
            <label>Temperature (°C, optional)<input name="temperature" type="number" min="-70" max="65" step=".1"/></label></div>
          <button className="button primary" disabled={busy}>Find looks</button>
        </form>
        {looks?.length === 0 && <p className="empty">Try a clean top and bottom or a one-piece garment. Check that any required piece can be included.</p>}
        <div className="recommendations">{looks?.map(look => {
          const pieces = look.ids.flatMap(id => { const piece = byId.get(id); return piece ? [piece] : []; });
          const title = pieces.slice(0,2).map(piece => piece.name).join(" + ") || "Styled outfit";
          return <article className="recommendation panel stack" key={look.ids.join(",")}>
            <header><h3>{title}</h3><p>Styling score {look.score}/100</p></header>
            <div className="recommendation-pieces">{pieces.map(piece => <figure key={piece.id}>
              <div className="garment-photo"><GarmentPhoto garment={piece}/></div><figcaption>{piece.name}</figcaption>
            </figure>)}</div>
            <details><summary>Score breakdown</summary><ul>{Object.entries(look.factors).map(([label,value]) => <li key={label}>{label} {Math.round(value*100)}%</li>)}</ul></details>
            <button className="button secondary" disabled={busy || !pieces.length} onClick={() => void perform(async () => {
              await api("/outfits","POST",{title:title.slice(0,100),garment_ids:look.ids,layers:arrange(look.ids)});
              await reload();
            },"Outfit saved to Outfit Studio.")}>Save outfit</button>
          </article>;
        })}</div>
      </>}

      {profile && section === "Outfit Studio" && <>
        <div className="toolbar">
          <label>Saved outfit<select value={studio?.id ?? ""} onChange={e => openOutfit(outfits.find(o => o.id === e.target.value))}>
            <option value="">Select an outfit</option>{outfits.map(o => <option key={o.id} value={o.id}>{o.title}</option>)}</select></label>
          <button className="button primary" onClick={() => {setStudio({id:"",title:"Untitled outfit",garment_ids:[],layers:[]}); setActive(undefined);}}>New outfit</button>
        </div>
        {!studio && <p className="empty">Open a saved outfit or create one to start arranging your wardrobe pieces.</p>}
        {studio && <div className="studio">
          <div className="panel stack"><label>Outfit name<input required value={studio.title} maxLength={100} onChange={e => setStudio({...studio,title:e.target.value})}/></label>
            <h3>Wardrobe pieces</h3>{garments.map(g => <button className="button secondary" key={g.id} disabled={studio.layers.some(layer => layer.garment_id === g.id)} onClick={() => {
              setStudio({...studio,garment_ids:[...new Set([...studio.garment_ids,g.id])],layers:[...studio.layers,{garment_id:g.id,x:50,y:50,angle:0,scale:1}]}); setActive(g.id);
            }}>{g.name}</button>)}</div>
          <div className="canvas" aria-label="Outfit canvas">{studio.layers.map(layer => {
            const g = byId.get(layer.garment_id);
            if (!g) return null;
            return <button key={g.id} className={active === g.id ? "active" : ""} aria-label={g.name} onClick={() => setActive(g.id)}
              style={{left:layer.x+"%",top:layer.y+"%",transform:`translate(-50%,-50%) rotate(${layer.angle}deg) scale(${layer.scale})`}}><GarmentPhoto garment={g}/></button>;
          })}</div>
          <div className="panel stack"><h3>Layer properties</h3>
            {studio.layers.filter(layer => layer.garment_id === active).map(layer => <div className="stack" key={layer.garment_id}>
              {([["x",0,100,1,"Horizontal"],["y",0,100,1,"Vertical"],["scale",.2,2,.05,"Scale"],["angle",-180,180,1,"Rotation"]] as const).map(([key,min,max,step,label]) => <label key={key}>{label}<input type="range" min={min} max={max} step={step} value={layer[key]} onChange={e => setStudio({...studio,layers:studio.layers.map(item => item.garment_id === active ? {...item,[key]:Number(e.target.value)} : item)})}/></label>)}
              <button className="button secondary" onClick={() => {setStudio({...studio,layers:studio.layers.filter(l => l.garment_id !== active),garment_ids:studio.garment_ids.filter(id => id !== active)}); setActive(undefined);}}>Remove piece</button>
            </div>)}
            <button className="button primary" disabled={busy || !studio.garment_ids.length || !studio.title.trim()} onClick={() => void perform(async () => {
              const result = await api<{id:string}>(studio.id ? "/outfits/"+studio.id : "/outfits", studio.id ? "PUT" : "POST", studio);
              setStudio({...studio,id:result.id}); await reload();
            },"Outfit saved.")}>Save outfit</button>
          </div>
        </div>}
      </>}

      {profile && section === "Moodboards" && <CreativeCollection key="moodboards" kind="moodboards"
        assets={garments.map(g => ({id:g.id,name:g.name,photos:g.has_image ? ["/api/v1/garments/"+g.id+"/image"] : []}))}/>}
      {profile && section === "Lookbooks" && <CreativeCollection key="lookbooks" kind="lookbooks"
        assets={outfits.map(o => ({id:o.id,name:o.title,photos:o.garment_ids.filter(id => byId.get(id)?.has_image).map(id => "/api/v1/garments/"+id+"/image")}))}/>}

      {profile && section === "Travel Planner" && <TravelPlanner outfits={outfits}/>}

      {profile && section === "Calendar" && <>
        <form className="panel toolbar" onSubmit={event => {
          event.preventDefault(); const values = new FormData(event.currentTarget);
          void perform(async () => {await api("/calendar","POST",{outfit_id:values.get("outfit"),day:values.get("day")}); await reload();},"Outfit scheduled.");
        }}><label>Outfit<select name="outfit" required><option value="">Select a saved outfit</option>{outfits.map(o => <option value={o.id} key={o.id}>{o.title}</option>)}</select></label>
          <label>Date<input name="day" type="date" defaultValue={today()} required/></label><button className="button primary" disabled={busy || !outfits.length}>Schedule</button></form>
        {events.length === 0 && <p className="empty">Scheduled outfits will appear here.</p>}
        {events.map(e => <article key={e.id} className="panel look"><div><h3>{e.title}</h3><time dateTime={e.day}>{e.day}</time>{e.worn ? <p>Worn</p> : null}</div>
          <div className="toolbar">{!e.worn && e.day <= today() && <button className="button primary" disabled={busy} onClick={() => void perform(async () => {
            await api("/wears","POST",{outfit_id:e.outfit_id,day:e.day}); await reload();
          },"Wear recorded.")}>Mark worn</button>}<button className="button secondary" disabled={busy} onClick={() => void perform(async () => {
            await api("/calendar/"+e.id,"DELETE"); await reload();
          },"Schedule removed.")}>Remove</button></div></article>)}
      </>}

      {profile && section === "Laundry" && <><h2>Garment availability</h2>
        {garments.length === 0 && <p className="empty">Add a garment to manage its laundry status.</p>}
        {garments.map(g => <label className="panel look" key={g.id}>{g.name}<select value={g.laundry} disabled={busy} onChange={e => {
          const value = e.target.value;
          void perform(async () => {await api("/garments/"+g.id,"PUT",{...g,laundry:value}); await reload();},"Laundry status saved.");
        }}>{laundry.map(item => <option key={item}>{item}</option>)}</select></label>)}</>}

      {profile && section === "Analytics" && stats && <><MetricGrid stats={stats}/><section className="panel">
        <h2>Wardrobe utilization</h2><p>{stats.utilized} of {stats.pieces} active garments appear in recorded wear history.</p>
        {stats.utilization !== null && <progress value={stats.utilization} max={100} aria-label="Wardrobe utilization"/>}
        <h3>Wear counts</h3>{garments.length ? <ul>{[...garments].sort((a,b) => b.wear_count-a.wear_count).slice(0,10).map(g => <li key={g.id}>{g.name} · {g.wear_count}</li>)}</ul> : <p>Add pieces and record what you wear to see counts.</p>}
      </section></>}

      {profile && section === "Settings" && <div className="settings-layout"><form key={profile.email} className="settings-form stack" onSubmit={event => {
        event.preventDefault(); const form = new FormData(event.currentTarget);
        const csv = (name:string) => String(form.get(name) ?? "").split(",").map(v => v.trim()).filter(Boolean).slice(0,12);
        void perform(async () => {
          setProfile(await api<Profile>("/me","PUT",{
            theme:currentTheme, colors:csv("colors"), aesthetics:csv("aesthetics"), goals:form.get("goals"), onboarded:true,
          }));
          setPreviewTheme(undefined);
        }, "Preferences saved.");
      }}>
        <section className="panel settings-panel stack">
          <div className="settings-heading"><Palette size={22}/><h2>Appearance</h2></div>
          <p>Choose a theme to preview it across your atelier.</p>
          <fieldset className="theme-options" aria-label="Atelier theme">{themes.map(([id,name]) =>
            <label className="theme-choice" key={id}>
              <span className="theme-sample" data-theme={id} aria-hidden="true"><i/><i/><i/></span>
              <span><input type="radio" name="theme" value={id} checked={currentTheme === id} onChange={() => setPreviewTheme(id)}/> {name}</span>
            </label>)}</fieldset>
        </section>
        <section className="panel settings-panel stack">
          <div className="settings-heading"><Sparkles size={22}/><h2>Style preferences</h2></div>
          <div className="fields">
            <label>Favorite colors<input name="colors" maxLength={300} pattern=".{0,300}" placeholder="Cream, navy, green" defaultValue={profile.colors.join(", ")}/></label>
            <label>Favorite aesthetics<input name="aesthetics" maxLength={300} placeholder="Tailoring, vintage" defaultValue={profile.aesthetics.join(", ")}/></label>
          </div>
          <p className="settings-hint">Separate multiple colors or aesthetics with commas.</p>
          <label>Styling goals<textarea name="goals" maxLength={500} defaultValue={profile.goals}/></label>
        </section>
        <div className="toolbar settings-actions"><button className="button primary" disabled={busy}>Save preferences</button>
        <button type="reset" className="button secondary" disabled={busy} onClick={() => setPreviewTheme(undefined)}>Reset changes</button>
        {!profile.onboarded && <button type="button" className="button secondary" disabled={busy} onClick={() => void perform(async () => {
          setProfile(await api<Profile>("/me","PUT",{...profile,onboarded:true})); navigate("Overview");
        })}>Skip for now</button>}
        </div>
      </form><aside className="panel settings-panel stack settings-account">
        <div className="settings-heading"><UserRound size={22}/><h2>Account</h2></div>
        <div><p className="settings-hint">Signed in as</p><strong>{profile.email}</strong></div>
        <div className="settings-delete"><p>Deleting your account permanently removes your local wardrobe and saved looks.</p>
        <button type="button" className="button danger" disabled={busy} onClick={() => {
          if (confirm("Permanently delete your local account and all of its data?")) void perform(async () => {await api("/me","DELETE"); router.replace("/");});
        }}>Delete local account</button>
        </div>
      </aside></div>}
    </div>
  </main>;
}

function MetricGrid({stats}: {stats: Stats}) {
  const metrics = [["Garments",stats.pieces],["Saved outfits",stats.outfits],["Favorites",stats.favorites],["In laundry or unavailable",stats.laundry]];
  return <div className="metric-grid">{metrics.map(([label,value]) => <article key={label}><strong>{value}</strong><p>{label}</p></article>)}</div>;
}
