"use client";

import Image from "next/image";
import {useState} from "react";

const looks = [
  {title:"Workday", description:"A silk blouse, tailored trousers and loafers make a polished base for the office.",
    pieces:[["06","Silk blouse"],["03","Tailored trousers"],["11","Leather loafers"]]},
  {title:"City weekend", description:"A patterned kurti and a sand trench are easy layers for a day out, with canvas trainers for walking.",
    pieces:[["08","Block-print kurti"],["02","Sand trench coat"],["12","Canvas trainers"]]},
  {title:"Occasion", description:"Choose a burgundy slip dress for dinner or a dusty rose pleated dress for a celebration. The trench works with either.",
    pieces:[["14","Burgundy satin slip dress"],["17","Dusty rose pleated dress"],["02","Sand trench coat"]]},
];

export default function LookGallery() {
  const [selected,setSelected] = useState(0);
  const look = looks[selected];
  return <section className="editorial-section landing-gallery" id="outfit-gallery">
    <div className="gallery-copy">
      <h2>Three ways to get dressed</h2>
      <p>Explore examples from the STYLEOS sample wardrobe.</p>
      <div className="toolbar gallery-switch" role="group" aria-label="Choose an occasion">
        {looks.map((option,index) => <button className="button secondary" key={option.title} aria-pressed={selected === index}
          onClick={() => setSelected(index)}>{option.title}</button>)}
      </div>
      <p aria-live="polite">{look.description}</p>
    </div>
    <div className="gallery-pieces">{look.pieces.map(([image,name]) =>
      <figure key={image}>
        <div><Image src={`/catalog/garment-${image}.webp`} alt={name} fill sizes="(max-width: 760px) 30vw, 18vw"/></div>
        <figcaption>{name}</figcaption>
      </figure>
    )}</div>
  </section>;
}
