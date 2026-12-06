# STYLEOS architecture

The Next.js application renders the editorial site and personal workspace. The local workspace sends same-origin requests through a Next.js rewrite to FastAPI. FastAPI owns authentication, validation, image decoding and wardrobe business logic. SQLite persists local accounts and wardrobe records. Images are served from authenticated routes. The initial Supabase migration defines the ownership model for the production data layer.

```mermaid
flowchart LR
  Browser --> Next
  Next --> FastAPI
  FastAPI --> SQLite
  FastAPI --> Pillow
```

Production integration should replace the local repository and identity system with Supabase adapters while retaining the versioned API contracts. Hosted inference belongs behind provider interfaces and requires separate consent for sending personal photographs.
