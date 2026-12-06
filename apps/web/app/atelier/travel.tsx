"use client";

import { useEffect, useState, type FormEvent } from "react";
import { api } from "../api";
import type { Outfit } from "./models";

type PackingItem = {id: string; name: string; category: string; packed: boolean; available: boolean};
type Trip = {id: string; destination: string; starts: string; ends: string; items: PackingItem[]};

export default function TravelPlanner({outfits}: {outfits: Outfit[]}) {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [selected, setSelected] = useState("");
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const trip = trips.find(item => item.id === selected);

  useEffect(() => {
    let active = true;
    api<Trip[]>("/trips").then(items => {
      if (active) {setTrips(items); setSelected(items[0]?.id ?? "");}
    }).catch(problem => {
      if (active) setError(problem.message);
    }).finally(() => {if (active) setLoading(false);});
    return () => {active = false;};
  }, []);

  async function update(action: () => Promise<void>) {
    setError(""); setBusy(true);
    try {
      await action();
      setTrips(await api<Trip[]>("/trips"));
    } catch (problem) {
      setError((problem as Error).message);
    } finally {
      setBusy(false);
    }
  }

  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    void update(async () => {
      const created = await api<{id: string}>("/trips", "POST", {
        destination: data.get("destination"), starts: data.get("starts"),
        ends: data.get("ends"), outfit_ids: data.getAll("outfits"),
      });
      form.reset();
      setSelected(created.id);
    });
  }

  const packed = trip?.items.filter(item => item.packed).length ?? 0;
  return <>
    <p>Plan a trip with your saved looks. Pieces used in several outfits appear once on the packing list.</p>
    {error && <p className="error" role="alert">{error}</p>}
    {loading && <p role="status">Loading trips…</p>}
    <form className="panel stack" onSubmit={create}>
      <h2>Plan a trip</h2>
      <div className="fields">
        <label>Destination<input name="destination" required maxLength={100}/></label>
        <label>Departure<input name="starts" type="date" required/></label>
        <label>Return<input name="ends" type="date" required/></label>
      </div>
      {outfits.length > 0 ? <fieldset className="travel-outfits"><legend>Outfits to pack</legend>
        {outfits.map(outfit => <label className="check" key={outfit.id}>
          <input type="checkbox" name="outfits" value={outfit.id}/> {outfit.title}
        </label>)}
      </fieldset> : <p>Save a look in Outfit Studio to use it on a trip. You can also make a checklist by hand.</p>}
      <button className="button primary" disabled={busy || loading}>Create packing list</button>
    </form>
    {trips.length > 0 && <label>Saved trips<select value={selected} disabled={busy} onChange={e => setSelected(e.target.value)}>
      <option value="">Choose a trip</option>
      {trips.map(item => <option key={item.id} value={item.id}>{item.destination} · {item.starts}</option>)}
    </select></label>}
    {trip && <section className="panel stack">
      <h2>{trip.destination}</h2><p>{trip.starts} to {trip.ends}</p>
      <p role="status">{packed} of {trip.items.length} packed</p>
      {trip.items.length > 0 && <progress value={packed} max={trip.items.length} aria-label="Packing progress"/>}
      {trip.items.map(item => <label className="check" key={item.id}>
        <input type="checkbox" checked={Boolean(item.packed)} disabled={busy} onChange={event => {
          const checked = event.target.checked;
          void update(async () => {await api(`/trips/${trip.id}/items/${item.id}`, "PATCH", {packed:checked});});
        }}/>
        <span>{item.name} · {item.category}{!item.available && " · Unavailable when planned"}</span>
      </label>)}
      <form className="toolbar" onSubmit={event => {
        event.preventDefault();
        const form = event.currentTarget;
        const name = new FormData(form).get("name");
        void update(async () => {await api(`/trips/${trip.id}/items`, "POST", {name}); form.reset();});
      }}>
        <label>Extra item<input name="name" placeholder="Charger, passport, toiletries…" maxLength={100} required/></label>
        <button className="button secondary" disabled={busy}>Add item</button>
      </form>
      <button className="button danger" type="button" disabled={busy} onClick={() => {
        if (confirm("Delete this trip and its packing list?")) {
          void update(async () => {await api(`/trips/${trip.id}`, "DELETE"); setSelected("");});
        }
      }}>Delete trip</button>
    </section>}
  </>;
}
