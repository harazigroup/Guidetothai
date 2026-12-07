# Online payments for the airport arrival booking (/vip-booking/)

The booking page sends the details to a small Supabase Edge Function (`functions/gtt-checkout`),
which creates a Stripe Checkout session with the price set on the server (VIP ฿6,000, Standard ฿1,500 per person)
and shows the Stripe payment form inside the page.

## Switch payments on (one time)
1. **Supabase** (project `lmwpilpcuxyzpygylclq`) → Edge Functions → *Deploy a new function* → name it `gtt-checkout`,
   paste `functions/gtt-checkout/index.ts`, and turn **OFF "Verify JWT"**.
2. Supabase → Edge Functions → **Secrets** → add `GTT_STRIPE_SECRET_KEY` = the secret key (`sk_live_…`) of the
   Stripe account that should receive the money.
3. In `site.yml` paste the matching **publishable** key (`pk_live_…`) into `payments.stripe_publishable_key` and commit.

Until step 3 is done, the form still works: it sends the booking details to WhatsApp instead of taking payment.

## Where to see bookings
Stripe → Payments. Each payment shows the booking ref (GTT-VIP-… / GTT-STD-…) and, under Metadata,
name, WhatsApp, flight, date/time, airport, travellers, hotel, bags and notes. Stripe emails the customer a receipt.

## Change prices
Edit `PACKAGES` in `functions/gtt-checkout/index.ts` (and the prices shown in `content/pages/*/vip-booking.html`,
`content/pages/*/vip-airport.html` and `assets/js/vip-checkout.js`), then redeploy the function.


# Driver partners: registration + KYC review (/drivers/ and /admin/drivers/)

Arabic-speaking drivers register at `/drivers/` (EN / AR / TH). The form posts to the `gtt-driver-apply`
Edge Function, which checks the files (type, real file signature, max 5 MB), stores them in the PRIVATE
Storage bucket `driver-kyc` and saves the application in `driver_applications` with status `pending`.
Visitors have no direct access to the table or the bucket. You review at `/admin/drivers/`
(signed-in admins only; not in the sitemap, blocked in robots.txt, `noindex`).

## Switch it on (one time) — use a dedicated Supabase project for guidetothai
1. Create the project (region Singapore is closest to Thailand).
2. SQL editor → run `migrations/001_drivers.sql`.
3. Edge Functions → deploy `functions/gtt-driver-apply/index.ts` with **Verify JWT turned OFF**.
4. Authentication → Users → *Add user* (your email + a strong password). Then in the SQL editor:
   `insert into public.admins (user_id) select id from auth.users where email = 'YOUR-EMAIL';`
   Also turn off public sign-ups: Authentication → Sign In / Providers → disable "Allow new users to sign up".
5. In `site.yml` fill `drivers.apply_url`, `drivers.supabase_url`, `drivers.supabase_anon_key`
   (the anon/publishable key is meant to be public; Row Level Security protects the data) and commit.

## Review workflow
Open `/admin/drivers/` → check each document (opens through a 2-minute signed link) → Approve / Needs info / Reject
(a note is required for the last two). "Delete all data" permanently removes the record and its files
(use it for rejected applicants or when a driver asks for deletion, as promised in the consent text).

## Privacy notes
- Only the documents and the details needed for verification are collected; ID numbers are not copied into columns.
- Consent time and version are saved with each application (`consent_at`, `consent_version`).
- Keep the repo private-data-free: never commit keys. The Edge Function reads the service-role key from its own environment.
