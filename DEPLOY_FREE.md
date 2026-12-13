# Deploy alalAI Online (Free)

Gabay ito para maipalabas ang app online nang libre gamit ang **Render** (web app) at **Neon** (database).

Ang project ay may `Dockerfile` at `render.yaml` na, kaya halos automatic na ang build.

---

## Ano ang kailangan

| Item | Cost | Link |
|---|---|---|
| GitHub account (`acevedodexter1/FixWise-AI`) | Libre | https://github.com |
| Render account (web service, free plan) | Libre | https://render.com |
| Neon account (Postgres database, free) | Libre | https://neon.com |

> **Bakit Neon at hindi Render Postgres?** Ang free Postgres ng Render ay may limitadong buhay (30 days) at pagkatapos ay mawawala ang data. Ang Neon free tier ay walang expiry para sa normal na paggamit. Kung okay lang sa iyo ang 30-day database, puwede rin ang Render Postgres.

---

## Step 1 — I-push ang pinakabagong code sa GitHub

Sa project folder:

```powershell
git add .
git commit -m "Prepare free deployment"
git push origin main
```

## Step 2 — Gumawa ng free Postgres sa Neon

1. Mag-sign up sa https://neon.com (puwedeng gamitin ang GitHub account).
2. Create Project → pangalanan mo, hal. `alalai`.
3. Pagkatapos, hanapin ang **Connection string** (Connection details) at kopyahin ang buong string. Mukha itong:
   ```
   postgresql://neondb_owner:xxxx@ep-xxx.ap-southeast-1.aws.neon.tech/neondb?sslmode=require
   ```
4. Itago ito muna — ito ang ididikit mo sa Render bilang `DATABASE_URL`.

Hindi mo kailangang gumawa ng tables: gagawin ito ng app mismo sa unang boot (`db.create_all()`).

## Step 3 — I-deploy sa Render

1. Mag-sign up / log in sa https://render.com (puwedeng gamitin ang GitHub).
2. Click **New +** → **Blueprint**.
3. I-connect ang GitHub account mo at piliin ang repo na **FixWise-AI** (branch `main`).
4. Ibigay ang pangalan ng blueprint kung hihingin, tapos **Apply / Create**.
5. Kapag hiningi ang **`DATABASE_URL`**, idikit ang Neon connection string mula sa Step 2.
6. Hintayin ang build (mga 5–10 minuto sa unang beses). Sa **Logs** mo makikita ang progreso.

Kapag tapos na, makikita sa dashboard ang URL mo, hal.:

```
https://alalai.onrender.com
```

> Hindi ko mabigay nang eksakto ang link mo kasi ang Render ang magtatalaga niyan kapag ikaw na ang gumawa ng service. Kung nakuha na ang subdomain na `alalai`, may random na suffix itong idadagdag (hal. `alalai-ab12.onrender.com`).

## Step 4 — Itakda ang `PUBLIC_BASE_URL`

1. Sa Render dashboard → service mo → **Environment**.
2. Ilagay ang `PUBLIC_BASE_URL` = ang HTTPS URL mong nakuha (walang trailing slash), hal. `https://alalai.onrender.com`.
3. **Save changes** (mag-redeploy ito automatically).

Mahalaga ito para sa Google sign-in at sa tamang mga link sa loob ng app.

## Step 5 — Gumawa ng admin account

1. Buksan ang online URL at mag-register gamit ang `@gmail.com` o `@nemsu.edu.ph` email (ang `WORKSPACE_DOMAINS` ay puwedeng baguhin sa Environment).
2. Sa Render dashboard → service → **Shell**, i-type:
   ```bash
   python make_admin.py ang-email-mo@gmail.com
   ```
3. Mag-login ulit at makikita mo na ang `/admin`.

---

## Optional na settings (kapag kailangan)

Ilagay lahat sa **Environment** sa Render dashboard (huwag sa `.env`; hindi ginagamit ang `.env` sa server):

| Env var | Para saan |
|---|---|
| `AI_API_KEY` | Optional AI assistance (keyword matching pa rin ang gagana kahit wala ito) |
| `AI_BASE_URL`, `AI_MODEL`, `AI_VISION_MODEL` | Kung ibang OpenAI-compatible provider |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Google sign-in |
| `WORKSPACE_DOMAINS` | Karagdagang email domains, hal. `nemsu.edu.ph` |
| `SMTP_*` | Pagpapadala ng password reset email |
| `LOCAL_LOGIN_ENABLED` | `0` kapag gumagana na ang Google sign-in |

Para sa Google sign-in, irehistro sa Google Cloud Console ang callback:
```
<PUBLIC_BASE_URL>/auth/google/callback
```

---

## Mga dapat mong malaman tungkol sa free tier

- **Naghihibernate ang app** kapag walang bisita nang 15 minuto. Ang unang pag-bukas ay puwedeng abutin ng ~50 segundo. Normal iyon — mag-refresh lang kung maputol.
- **512 MB RAM** lang ang free instance. Sapat ito sa app na ito.
- **Walang permanenteng disk** sa free web service: huwag umasa na mananatili ang mga file na isinasave sa lokal na filesystem. Ang database (Neon) ang permanenteng imbakan.
- **Automatic HTTPS** na ang binibigay ng Render, kaya tama ang `SESSION_COOKIE_SECURE=1`.
- Kung gusto mong laging naka-on (walang hibernate), nag-uumpisa sa maliit na buwanang bayad ang Render paid plan.

## Troubleshooting

| Problema | Solusyon |
|---|---|
| Build fails sa `npm ci` | Siguraduhing naka-commit ang `package-lock.json` |
| `SECRET_KEY is missing` | Automatic itong ginagawa ng `render.yaml` (`generateValue: true`) |
| App crashes sa boot | Titingnan ang **Logs**; madalas ito ay maling `DATABASE_URL` |
| `SSL required` sa Postgres | Siguraduhing kasama ang `?sslmode=require` sa Neon URL |
| Login hindi gumagana | I-check na `PUBLIC_BASE_URL` ay eksaktong HTTPS origin |
| Sobrang tagal mag-load | Free instance na galing sa hibernate; hintayin lang |

---

## Alternative free hosts

- **Vercel / Netlify** — hindi angkop para sa Flask na may database at sessions nang walang dagdag na setup.
- **PythonAnywhere** (free) — puwede rin, pero mas maraming manual setup kaysa sa Docker setup na meron na.
- **Fly.io / Railway / Koyeb** — may free allowance pero kailangan ng card o mas mabilis maubos ang credit.

Ang Render + Neon ang pinakamadali para sa project na ito dahil handa na ang `render.yaml` at `Dockerfile`.
