import Image from "next/image";
import Link from "next/link";
import { Shirt, Sparkles, CalendarDays, Layers3, ArrowUpRight, Luggage, WashingMachine } from "lucide-react";
import LookGallery from "./look-gallery";

const features = [
  { icon: Shirt, title: "The Wardrobe", body: "Collect the pieces you own in one searchable place. Find them again by color, category or the details you remember." },
  { icon: Sparkles, title: "The Stylist", body: "Find combinations in your own closet, with recommendations that consider the occasion and what’s ready to wear." },
  { icon: Layers3, title: "The Studio", body: "Arrange your pieces on a canvas and save each look for another day." },
  { icon: CalendarDays, title: "The Calendar", body: "Plan looks in advance, record what you wore and discover which pieces you reach for most." },
  { icon: Luggage, title: "Travel Planner", body: "Turn saved outfits into a packing checklist, add essentials and check items off as you pack." },
  { icon: WashingMachine, title: "Laundry", body: "Track what’s clean, washing or unavailable so the Stylist can suggest clothes you can wear." },
];

const questions = [
  ["What do I need to get started?", "Add a few garments by name and category. Photos are optional. Try a clean top and bottom or a dress for your first recommendation."],
  ["How does the Stylist choose outfits?", "It ranks combinations from your available garments using the occasion, colors, preferences and recent wear. Open the score breakdown to see the factors."],
  ["Can I build a packing list by hand?", "Yes. In Travel Planner, create a trip and add your essentials. You can also select saved outfits to add their garments automatically."],
  ["Where are my photos and outfit plans stored?", "This local edition stores them with your account on this computer. Sign in again to open your wardrobe, calendar and packing lists."],
];

export default function Home() {
  return <div className="landing">
    <header className="topbar"><Link className="wordmark" href="/">STYLE<span>OS</span></Link><nav aria-label="Main">
      <Link href="#atelier">The Atelier</Link><Link href="#outfit-gallery">Outfit gallery</Link><Link href="#faq">FAQ</Link></nav><Link className="plain" href="/login">Sign in <ArrowUpRight size={15}/></Link></header>
    <main>
      <section className="hero">
        <div className="hero-copy"><p className="eyebrow"><span/> THE INTELLIGENT FASHION OPERATING SYSTEM</p>
          <h1>A better way <br/>to wear <em>what<br className="desktop"/> you own.</em></h1>
          <p className="intro">Discover new possibilities within your wardrobe through intelligent styling, personal fashion insights and creative outfit planning.</p>
          <div className="hero-actions"><Link className="button primary" href="/register">Build Your Wardrobe</Link><Link className="button secondary" href="#atelier">Explore STYLEOS</Link></div>
        </div>
        <figure className="hero-photo"><Image fill priority sizes="(max-width: 760px) 100vw, 56vw" src="/atelier.webp" alt="A woman in a sand-colored trench coat in a sunlit atelier" /><figcaption>THE MODERN ATELIER</figcaption></figure>
      </section>
      <section id="atelier" className="editorial-section">
        <p className="eyebrow">THE ATELIER</p><h2>Get more out of your wardrobe.</h2>
        <div className="feature-grid">{features.map(({icon: Icon,title,body}) => <article key={title}><Icon size={24} strokeWidth={1.4}/><h3>{title}</h3><p>{body}</p></article>)}</div>
      </section>
      <LookGallery/>
      <section id="process" className="process editorial-section"><h2>Start with what you own.</h2>
        <ol><li>Add photos and details for a few favorite pieces.</li><li>Ask for a look for a specific occasion or arrange one in the studio.</li><li>Save it, plan a day to wear it and record when you do.</li></ol>
        <Link className="button primary" href="/register">Create a Local Account</Link>
      </section>
      <section className="editorial-section landing-faq" id="faq">
        <h2>Frequently asked questions</h2>
        <div>{questions.map(([question,answer]) => <details key={question}>
          <summary>{question}</summary><p>{answer}</p>
        </details>)}</div>
      </section>
    </main>
    <footer><Link className="wordmark" href="/">STYLE<span>OS</span></Link><nav aria-label="Footer"><Link href="#process">How it works</Link> <Link href="#faq">FAQ</Link> <Link href="/login">Sign in</Link></nav></footer>
  </div>;
}
