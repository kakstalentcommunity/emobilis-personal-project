# TableTap

## M-Pesa STK Push setup

The guest checkout uses Safaricom Daraja STK Push. Store credentials as deployment environment variables; never commit consumer secrets or passkeys. Shared sandbox credentials can be set as `DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`, `DARAJA_SHORTCODE`, and `DARAJA_PASSKEY`; alternatively, set tenant-specific variables such as `DARAJA_KATENA_LIQUOR_STORE_CONSUMER_KEY`, `DARAJA_KATENA_LIQUOR_STORE_CONSUMER_SECRET`, `DARAJA_KATENA_LIQUOR_STORE_SHORTCODE`, and `DARAJA_KATENA_LIQUOR_STORE_PASSKEY`. Tenant-specific values take precedence.

Replace the normalized slug prefix for each venue. Set `DARAJA_ENVIRONMENT=sandbox` to select the shared sandbox app (the shared environment defaults to each venue's existing setting if omitted). Set `SITE_BASE_URL` to the site's public HTTPS origin, such as `https://table-tap-serve.vercel.app`; Daraja must be able to reach the generated `/api/payments/daraja/callback/<venue-slug>/` URL. Use sandbox credentials and test numbers while in sandbox, then switch to production credentials and environment after Safaricom has approved the merchant setup. STK Push requires a whole-shilling bill; fractional totals are rejected before a prompt is sent.

TableTap supports restaurants, pubs and bars, liquor clubs, hotels, and mixed venues. Guests scan a table card, browse the configured menu, and send an order. Kitchen and service staff use the same order flow for food, drinks, or other venue offerings. Owners manage venue services, menu items, tables, and sales reports.

## Venue types and services

Each tenant can configure its venue type and available services in **Staff → Venue**. Create menu sections as Food, Drinks, or Other, then choose which service types guests can order. The guest QR menu and checkout use the same steps for every venue; the visible menu and welcome wording follow the venue configuration. Existing venues with no service types selected continue to show all their current categories until an owner saves a selection.

### Platform administration

Create the single platform operator as a Django superuser. In production, set `PLATFORM_ADMIN_USERNAME` in the deployment environment to exactly that account's username. Only that account can access `/platform/` or `/admin/`; use `/platform/businesses/new/` to create a venue and its first owner login. Update a business's plan, status, expiry, or access from its platform account page. Suspended, cancelled, past-due, disabled, or expired accounts cannot use staff or QR ordering pages and receive an inactive-account message. A website cannot read a visitor's device MAC address; protect the control panel with this dedicated login and strong password instead.
