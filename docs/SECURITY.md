# Security

The local account system uses salted scrypt password hashes and hashed opaque session tokens with expiry. Private APIs enforce ownership, reject mismatched browser origins and set no-store caching. Photo handling checks format against MIME, limits file size and dimensions, then re-encodes valid still images. Next.js emits clickjacking and MIME-sniffing defenses.

Keep both local processes on loopback. Hosted use requires Supabase Auth integration, verification and password recovery, enforceable upload limits at the edge, rate limiting, auditing, an approved privacy policy and a deployment-specific Content Security Policy. Before pulling Supabase into the application, test row-level and storage policies with two accounts and build deletion for both database records and object storage.
