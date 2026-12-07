// guidetothai — "gtt-driver-apply" Edge Function (Supabase). Turn OFF "Verify JWT" for this function.
// POST multipart/form-data from /drivers/ : text fields + document files.
//   → validates, stores documents in the PRIVATE bucket "driver-kyc", inserts a row in driver_applications
//   → { ok: true, ref }   or   { ok: false, error: "<code>" }
// Uses SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (provided automatically to Edge Functions).
// Optional secret GTT_ALLOWED_ORIGINS = comma-separated list (default: guidetothai.co + www + localhost).

import { createClient } from "jsr:@supabase/supabase-js@2";

const SB = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, {
  auth: { persistSession: false },
});
const ORIGINS = (Deno.env.get("GTT_ALLOWED_ORIGINS") ||
  "https://guidetothai.co,https://www.guidetothai.co,http://localhost:8000").split(",").map((s) => s.trim());
const CONSENT_VERSION = "2026-12";
const MAX_FILE = 5 * 1024 * 1024; // 5 MB per file
const MIME_EXT: Record<string, string> = {
  "image/jpeg": "jpg", "image/png": "png", "image/webp": "webp", "application/pdf": "pdf",
};
// field name → required?
const DOCS: Record<string, boolean> = {
  id_doc: true,          // passport / national ID
  license: true,         // Thai driving licence
  vehicle_reg: true,     // vehicle registration (blue book)
  selfie: true,          // selfie holding the ID
  permit: false,         // tourist transport permit / commercial plate evidence
  insurance: false,      // passenger insurance
  vehicle_photo: false,  // photo of the vehicle
};

function cors(req: Request) {
  const o = req.headers.get("origin") || "";
  return {
    "Access-Control-Allow-Origin": ORIGINS.includes(o) ? o : ORIGINS[0],
    "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
    "Access-Control-Allow-Methods": "POST, OPTIONS",
    "Vary": "Origin",
  };
}
const json = (req: Request, b: unknown, status = 200) =>
  new Response(JSON.stringify(b), { status, headers: { ...cors(req), "Content-Type": "application/json" } });

const clean = (v: unknown, n = 200) => String(v ?? "").replace(/[\u0000-\u001f]/g, " ").trim().slice(0, n);

// Check real file signature, not just the declared type.
function sniff(b: Uint8Array): string | null {
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "image/jpeg";
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return "image/png";
  if (b[0] === 0x52 && b[1] === 0x49 && b[2] === 0x46 && b[3] === 0x46 && b[8] === 0x57 && b[9] === 0x45) return "image/webp";
  if (b[0] === 0x25 && b[1] === 0x50 && b[2] === 0x44 && b[3] === 0x46) return "application/pdf";
  return null;
}

function newRef() {
  const ymd = new Date().toISOString().slice(2, 10).replace(/-/g, "");
  return `DRV-${ymd}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors(req) });
  if (req.method !== "POST") return json(req, { ok: false, error: "method" }, 405);
  if (!ORIGINS.includes(req.headers.get("origin") || "")) return json(req, { ok: false, error: "origin" }, 403);

  let form: FormData;
  try { form = await req.formData(); } catch { return json(req, { ok: false, error: "bad_form" }, 400); }

  // honeypot: real people leave this empty
  if (clean(form.get("website"))) return json(req, { ok: true, ref: newRef() });

  const f = (k: string, n = 200) => clean(form.get(k), n);
  const full_name = f("full_name", 100), phone = f("phone", 30).replace(/[^\d+]/g, "");
  const email = f("email", 120);
  if (full_name.length < 3) return json(req, { ok: false, error: "name" }, 400);
  if (phone.replace(/\D/g, "").length < 8) return json(req, { ok: false, error: "phone" }, 400);
  if (email && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return json(req, { ok: false, error: "email" }, 400);
  if (f("consent") !== "yes") return json(req, { ok: false, error: "consent" }, 400);

  // light abuse control: max 3 applications per phone per day
  const since = new Date(Date.now() - 24 * 3600e3).toISOString();
  const { count } = await SB.from("driver_applications").select("id", { count: "exact", head: true })
    .eq("phone", phone).gte("created_at", since);
  if ((count ?? 0) >= 3) return json(req, { ok: false, error: "too_many" }, 429);

  // validate files before storing anything
  const files: Record<string, { bytes: Uint8Array; mime: string }> = {};
  for (const [field, required] of Object.entries(DOCS)) {
    const v = form.get(field);
    if (!(v instanceof File) || v.size === 0) {
      if (required) return json(req, { ok: false, error: "missing_" + field }, 400);
      continue;
    }
    if (v.size > MAX_FILE) return json(req, { ok: false, error: "too_big_" + field }, 400);
    const bytes = new Uint8Array(await v.arrayBuffer());
    const mime = sniff(bytes);
    if (!mime) return json(req, { ok: false, error: "type_" + field }, 400);
    files[field] = { bytes, mime };
  }

  const id = crypto.randomUUID();
  const ref = newRef();
  const docs: Record<string, string> = {};
  for (const [field, { bytes, mime }] of Object.entries(files)) {
    const path = `${id}/${field}.${MIME_EXT[mime]}`;
    const { error } = await SB.storage.from("driver-kyc").upload(path, bytes, { contentType: mime, upsert: false });
    if (error) {
      await SB.storage.from("driver-kyc").remove(Object.values(docs));
      return json(req, { ok: false, error: "upload" }, 500);
    }
    docs[field] = path;
  }

  const num = (k: string, max: number) => {
    const n = parseInt(f(k, 4), 10);
    return Number.isFinite(n) && n >= 0 && n <= max ? n : null;
  };
  const langs = form.getAll("languages").map((x) => clean(x, 20)).filter(Boolean).slice(0, 8);

  const { error } = await SB.from("driver_applications").insert({
    id, ref,
    lang: f("lang", 2) || null,
    full_name, phone, email: email || null,
    nationality: f("nationality", 60) || null,
    city: f("city", 80) || null,
    languages: langs,
    experience_years: num("experience_years", 60),
    vehicle_type: f("vehicle_type", 60) || null,
    vehicle_plate: f("vehicle_plate", 20) || null,
    seats: num("seats", 60),
    has_tourist_permit: f("has_permit") === "yes",
    notes: f("notes", 600) || null,
    docs,
    consent_at: new Date().toISOString(),
    consent_version: CONSENT_VERSION,
  });
  if (error) {
    await SB.storage.from("driver-kyc").remove(Object.values(docs));
    return json(req, { ok: false, error: "save" }, 500);
  }
  return json(req, { ok: true, ref });
});
