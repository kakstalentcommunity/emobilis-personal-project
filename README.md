# TableTap

TableTap is a small QR ordering app for a restaurant. Guests scan a table card, browse the menu and send an order. Kitchen staff update each order; waiters serve dishes and record cash or manually confirmed M-Pesa payments. Owners manage the menu and tables and view sales insights.

## Run locally

Requirements: Python 3.10+ and Node.js 20+.

1. In a terminal, create and activate a virtual environment, then install the backend packages:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r backend\requirements.txt
   ```

2. Install the frontend packages once:

   ```powershell
   cd frontend
   npm install
   cd ..
   ```

3. Terminal 1 builds the one React file and rebuilds it as you make changes:

   ```powershell
   cd frontend
   npm run watch
   ```

4. Terminal 2 prepares a demo restaurant and runs Django:

   ```powershell
   cd backend
   python manage.py migrate
   python manage.py seed_demo
   python manage.py runserver 0.0.0.0:8000
   ```

   Staff sign in at `/staff/login/`. Demo usernames are `owner`, `kitchen`, and `waiter`; each password is `demo1234`. Open `/owner/tables/` to find table QR links. The Django admin is at `/admin/`.

For a phone on the same Wi-Fi, add the laptop's local IP address to `ALLOWED_HOSTS` and start the server on `0.0.0.0`. Set `SITE_BASE_URL=http://LAPTOP-IP:8000` before running Django so printed QR codes point to the laptop.

## How it works

- `backend/config/` contains settings, the main URL list and the WSGI entry point.
- Each feature folder (`accounts`, `menu`, `tables`, `orders`, `analytics`) has its own models, views, URL patterns and admin setup. Django models store the relational data in SQLite locally, or PostgreSQL when `DATABASE_URL` is set.
- `backend/templates/` contains Django HTML pages. Django renders ordinary forms and manager pages; it places JSON menu data into the diner page with `json_script`.
- `backend/static/` holds the shared black-and-white CSS, small browser scripts and SVG images.
- `frontend/src/` contains four small React islands. Vite bundles them together into `backend/static/js/react/app.js`; Django includes that bundle only on the diner, kitchen, waiter and dashboard pages. The React screens call plain Django JSON views under `/api/`.
- Orders are checked and priced again on the server. Waiters update order stages after checking with the kitchen; the kitchen board is read-only, and both staff screens poll the server at short intervals.

## Deploy with Vercel and Render

The Django app and its frontend are hosted on Vercel. Render provides the PostgreSQL database.

### 1. Create the Render database

1. In Render, create a PostgreSQL database. Choose a region close to your Vercel deployment if available.
2. Copy its **External Database URL**. Vercel is outside Render's private network, so it cannot use Render's internal URL.

### 2. Import the repository into Vercel

1. In Vercel, import this GitHub repository and set the project Root Directory to the repository root (the folder containing `vercel.json`).
2. Keep the build command from `vercel.json`. It builds the React bundle and copies `backend/static/` into Vercel's `public/static/` directory.
3. Set these environment variables for **Production**:

   | Variable | Value |
   | --- | --- |
   | `DATABASE_URL` | Render's External Database URL |
   | `SECRET_KEY` | A new, long random secret |
   | `DEBUG` | `0` |
   | `ALLOWED_HOSTS` | `.vercel.app` (and your custom domain, if you add one) |
   | `CSRF_TRUSTED_ORIGINS` | `https://*.vercel.app` (and `https://your-domain.example` if used) |
   | `SITE_BASE_URL` | The production URL, such as `https://your-project.vercel.app` |

   Use the Vercel production URL as `SITE_BASE_URL` so table QR codes lead to the live site. Keep the database URL and secret in Vercel's environment settings; do not commit them into the repository.

4. Deploy. Vercel detects the Django app under `backend/`; the root `requirements.txt` installs its Python dependencies. The frontend build writes the React bundle into Django's static directory, then the build copies all app assets into `public/static/` for Vercel's CDN.

### 3. Initialize the production database

Run these commands from the repository root in PowerShell after setting up your local virtual environment. Use the Render **External Database URL** for this one-time setup:

```powershell
$env:DATABASE_URL = "paste-the-render-external-database-url-here"
python -m pip install -r requirements.txt
python backend\manage.py migrate
python backend\manage.py seed_demo
Remove-Item Env:DATABASE_URL
```

The demo staff accounts are `owner`, `kitchen`, and `waiter`, each with password `demo1234`. Change those passwords before using the site with real staff. To apply future model migrations, run `python backend\manage.py migrate` against the same production `DATABASE_URL` before relying on the new schema.

For a custom domain, add it in Vercel and include it in `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `SITE_BASE_URL` as appropriate. Uploaded files are not used; menu photos are stored as image URLs.

## Restaurant setup, M-Pesa and operations

- Existing data is assigned to a `TableTap Demo` restaurant by the new migrations. Use Django admin to create additional Restaurant records and assign the first owner account to each one in Staff Profiles. Each restaurant's owner can use **Staff** to add owner, kitchen, and waiter accounts; those accounts only see their restaurant's menus, tables, orders, and reports.
- Set `DEBUG=0` and a private random `SECRET_KEY` in production. The app enables secure cookies, HTTPS redirects, HSTS, password validation, console logging, and a database-backed `/health/` endpoint when production settings are active.
- Inventory is optional per menu item. A blank stock value means manually managed availability; a number is decremented as orders are accepted. Set the value to zero to show the item as sold out. Menu items also accept dietary and allergen notes.
- Guests can add a phone number to associate an order with a restaurant-local loyalty account. Paid bills award one point per KSh 100. Phone is optional; dietary/allergen notes are displayed on the guest menu.
- After payment is confirmed and every non-cancelled order is marked served, guests receive a signed online receipt link with a print/save-as-PDF option.
- Customer, kitchen and waiter order screens show a live elapsed clock from order placement. Guests can privately send the restaurant owner comments, complaints, or praise for a staff member; owners review and mark messages from **Guest feedback**.

### Daraja STK Push setup

Create and approve a Daraja app in the [Safaricom Daraja portal](https://developer.safaricom.co.ke/). Each restaurant needs the shortcode and passkey for its own M-Pesa merchant account. In Django admin, set that restaurant's slug and choose `sandbox` or `production`. Add these environment variables to the deployment secret store for each restaurant (replace `CAFE_SLUG` with its uppercase slug, replacing hyphens with underscores):

| Variable | Value |
| --- | --- |
| `DARAJA_CAFE_SLUG_CONSUMER_KEY` | Consumer key from the Daraja app |
| `DARAJA_CAFE_SLUG_CONSUMER_SECRET` | Consumer secret from the Daraja app |
| `DARAJA_CAFE_SLUG_SHORTCODE` | Restaurant's PayBill shortcode |
| `DARAJA_CAFE_SLUG_PASSKEY` | STK Push passkey for that shortcode |

Choose PayBill or Buy Goods in the restaurant's Django admin settings. The guest bill page sends an STK Push request and waits for the asynchronous callback before marking the payment paid or closing the table. `SITE_BASE_URL` must be the public HTTPS application URL so Safaricom can reach `/api/payments/daraja/callback/<restaurant-slug>/`. Test in Daraja sandbox before changing that restaurant to production. Keep all credentials out of source control. A missing callback leaves the payment pending and requires checking the Daraja transaction before taking any manual action.

### Backups

The production database is PostgreSQL. Take regular provider snapshots and keep a separate encrypted export for recovery. A manual export can be made from a trusted PowerShell admin machine with `pg_dump --format=custom --no-owner $env:DATABASE_URL --file tabletap-backup.dump`; store the dump outside the web host and periodically verify restoration in a separate database. The app does not upload menu images, so its persistent business data is in PostgreSQL.
