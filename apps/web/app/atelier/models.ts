export type Profile = {email: string; theme: string; colors: string[]; aesthetics: string[]; goals: string; onboarded: boolean};
export type GarmentInput = {name: string; category: string; color: string; laundry: string; notes: string; favorite: boolean; archived: boolean};
export type Garment = GarmentInput & {id: string; has_image: boolean; wear_count: number};
export type Layer = {garment_id: string; x: number; y: number; scale: number; angle: number};
export type Outfit = {id: string; title: string; garment_ids: string[]; layers: Layer[]};
export type Look = {ids: string[]; score: number; factors: Record<string, number>};
export type Event = {id: string; outfit_id: string; title: string; day: string; worn: boolean};
export type Stats = {pieces: number; favorites: number; outfits: number; laundry: number; utilized: number; utilization: number | null};

export const blankGarment: GarmentInput = {name: "", category: "Tops", color: "", notes: "", laundry: "clean", favorite: false, archived: false};
export const categories = ["Tops", "Shirts", "T-shirts", "Blouses", "Sweaters", "Hoodies", "Jackets", "Blazers", "Trousers", "Jeans", "Shorts", "Skirts", "Dresses", "Activewear", "Sleepwear", "Footwear", "Bags", "Jewelry", "Watches", "Sunglasses", "Accessories", "Sarees", "Kurtis", "Salwar suits", "Lehengas", "Dupattas", "Sherwanis", "Traditional wear", "Indo-Western wear"];
export const laundry = ["clean", "ready to wear", "dirty", "washing", "drying", "at dry cleaner", "unavailable"];
export const themes = [["atelier","Modern Atelier"],["midnight","Midnight Couture"],["rose","Rose Élysée"],["monochrome","Monochrome Studio"],["sage","Sage Society"]];
