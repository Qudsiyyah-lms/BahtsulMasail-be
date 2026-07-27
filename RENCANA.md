# Rencana Pembuatan — BahtsulMasail Backend (Django)

> Dokumen ini adalah rencana kerja, bukan kode final. Lihat juga `../BahtsulMasail-fe/RENCANA.md` untuk sisi frontend — kedua dokumen saling merujuk pada kontrak API yang sama.

## 1. Ringkasan Proyek

Backend untuk sistem Bahtsul Masail pesantren yang menyediakan:

- Profil mahad/madrasah (konten statis/jarang berubah)
- Arsip hasil keputusan bahtsul masail (tampil seperti blog: Judul → Soal 1..N → deskripsi soal + jawaban, keduanya bisa sangat panjang)
- Catatan selama pelaksanaan bahtsul masail yang mengarah ke Google Docs
- Event bahtsul masail (akan datang / sudah selesai), dengan form publik untuk mengajukan soal (nama pengirim/delegasi + file PDF)
- Dashboard admin dengan login aman + 2FA (authenticator app) yang bisa diestafetkan ke pengurus/santri berikutnya

## 2. Keputusan yang Sudah Disepakati

| Topik | Keputusan |
|---|---|
| Hosting | Belum ditentukan → lihat rekomendasi §3 |
| Pengaju soal | Tanpa akun — form publik (nama pengirim/delegasi + upload PDF) |
| Jumlah admin | Satu admin aktif + mekanisme handover (super-admin bisa buat/reset akun pengganti) |
| Notifikasi soal masuk | Email via Gmail/Workspace pesantren yang sudah ada (SMTP App Password) — **hanya notifikasi**, bukan pengiriman file |

## 3. Rekomendasi Arsitektur & Hosting (irit memory)

**Rekomendasi utama:**

- **Frontend** di-deploy ke **Vercel (free tier)** — tidak makan RAM di sisi kita, cocok untuk Next.js App Router, SSR/ISR gratis di skala trafik pesantren.
- **Backend** di **VPS kecil (1 vCPU / 1 GB RAM)**, misalnya DigitalOcean/Vultr/Niagahoster/IDCloudHost (~Rp70–90rb/bulan). Alasan pilih VPS dibanding PaaS gratis (Railway/Render free tier): PaaS gratis punya disk *ephemeral* (file yang diupload hilang saat redeploy) dan sering "sleep", sehingga tetap butuh object storage terpisah — sementara VPS kecil sudah cukup untuk beban 1 admin + trafik publik yang tidak masif.
- **Database: SQLite** (mode WAL), bukan PostgreSQL terpisah. Karena penulis data cuma 1 admin (jarang, low-concurrency) dan pembaca (publik) jauh lebih sering di-cache lewat ISR frontend, SQLite menghemat ~100–200MB RAM yang biasanya dipakai proses Postgres. Django ORM membuat migrasi ke Postgres nanti (kalau butuh) tinggal ganti `DATABASES` config — tidak perlu ubah kode aplikasi.
- **Penyimpanan file PDF: Cloudflare R2** (S3-compatible, free tier 10GB storage + **tanpa biaya egress**) via `django-storages`. PDF **tidak** disimpan di disk VPS — ini penting karena: (a) disk VPS kecil tetap ramping, (b) backup PDF terpisah dari backup DB, (c) kalau nanti pindah VPS, file tidak ikut hilang/perlu dipindah manual.
- **Web server**: Gunicorn (2 workers, sync) di belakang Nginx sebagai reverse proxy + TLS terminator (Let's Encrypt/Certbot). Untuk RAM 1GB, 2 worker Gunicorn + Nginx + SQLite masih nyaman.

**Alternatif kalau ingin coba dulu tanpa biaya (MVP validation):** Railway/Render free tier untuk backend + Neon/Supabase free Postgres + tetap pakai Cloudflare R2 untuk file. Cocok untuk demo ke pengurus pesantren sebelum commit ke VPS berbayar. Migrasi dari setup ini ke VPS relatif mudah karena struktur kode sama.

**Kenapa bukan Django default filesystem storage + admin bawaan saja untuk semuanya?** Supaya development lebih cepat, halaman **Profil Mahad** (konten yang jarang berubah) direkomendasikan diedit lewat **Django Admin bawaan** (`/admin/`) saja, bukan dashboard custom — menghemat waktu build UI untuk sesuatu yang jarang disentuh. Dashboard custom difokuskan untuk hal yang sering dipakai: kelola event, review soal masuk, upload hasil keputusan.

## 4. Struktur Aplikasi Django

```
config/                  # project settings (base/prod/dev split), urls, wsgi
apps/
  accounts/               # User admin, TOTP 2FA, recovery codes, audit log
  profile_site/            # Profil mahad/madrasah (singleton model)
  events/                  # Event (termasuk link catatan notulensi), QuestionSubmission
  archive/                 # Keputusan, SoalJawaban
  core/                    # util bersama: permissions, pagination, storage backends
```

Tidak ada app `notes` terpisah — "Catatan" bukan model sendiri, melainkan satu field pada `Event` (lihat §5), karena tiap event maksimal punya satu link notulensi yang ditempel sekali saat event dibuat.

## 5. Model Data (ringkas)

### `accounts`
- `AdminUser` (extend `AbstractUser`): `is_superadmin` (boolean — boleh kelola admin lain), `must_change_password`, `created_by` (FK self, nullable)
- `TOTPDevice`: `user` FK OneToOne, `secret` (encrypted at rest), `confirmed_at`, `recovery_codes` (hashed, JSON list)
- `AdminAuditLog`: `user` FK, `action`, `target_repr`, `timestamp` — jejak siapa membuat/edit event, upload putusan, dsb. Penting untuk institusi dengan pergantian pengurus.

### `profile_site`
- `MahadProfile` (singleton, enforce hanya 1 row): `nama`, `sejarah` (markdown), `visi_misi` (markdown), `logo`, `alamat`, `kontak`, `updated_at`
- Tidak ada field status/statistik tersimpan di sini — keduanya **dihitung on-the-fly** saat serve `GET /api/profile/` (lihat §5a).

### `events`
- `Event`: `judul`, `banner` (ImageField → R2, ditampilkan di card), `deskripsi`, `tanggal_mulai`, `tanggal_selesai`, `batas_pengajuan_soal` (datetime), `status` (`akan_datang` / `berlangsung` / `selesai`, auto-derivable dari tanggal tapi bisa override manual), `link_notulensi` (URLField, **opsional, ditempel manual oleh admin saat membuat/edit event** — link Google Docs atau Microsoft Word Online yang di-share *view only/read only* oleh admin di sisi Google/Microsoft sendiri; sistem tidak memvalidasi domain tertentu supaya kedua jenis link didukung, hanya validasi format URL), `created_by`
- `QuestionSubmission`: `event` FK, `nama_pengirim`, `delegasi_asal`, `file_pdf` (→ R2), `status` (`baru`/`direview`/`diterima`/`ditolak`), `catatan_admin`, `submitted_at`, `ip_address` (untuk rate-limit/anti-spam)

**Tentang "Catatan":** karena tiap event maksimal punya **satu** link notulensi, "Catatan" bukan model/tabel terpisah — cukup field `link_notulensi` di atas. Laman publik "Catatan" (list) adalah **query atas `Event`** yang `link_notulensi` tidak kosong, bukan tabel baru. Status aktif/nonaktif tombol menuju link ini **diturunkan dari `event.status`**: nonaktif (read-only, tombol tidak bisa diklik) begitu `event.status == selesai`. Serializer event menambahkan field computed `catatan_is_active` (boolean) supaya FE tidak perlu duplikasi logika ini.

### `archive`
- `Keputusan`: `judul`, `slug` (unique, auto dari judul), `event` FK (nullable — bisa dibuat tanpa event acuan), `status` (`draft`/`published`), `published_at`, `created_by`
- `SoalJawaban`: `keputusan` FK, `nomor_soal` (integer, urut 1..N), `deskripsi_soal` (TextField, markdown, bisa sangat panjang — label UI "Deskripsi dan Soal"), `jawaban_dan_tabir` (TextField, markdown, bisa sangat panjang — label UI "Jawaban dan Ta'bir", satu field gabungan jawaban + rujukan/ta'bir sesuai form)

### 5a. Statistik & Status Turunan pada Profil

`GET /api/profile/` mengembalikan, selain field `MahadProfile`, dua nilai yang dihitung real-time (tidak disimpan sebagai kolom, supaya tidak ada risiko data basi):

| Field | Cara hitung |
|---|---|
| `total_arsip_keputusan` | `Keputusan.objects.filter(status='published').count()` |
| `status_kegiatan` | Diturunkan dari `Event` yang masih aktif, dengan urutan prioritas: **1) `berlangsung`** → `sedang_berlangsung`, **2) `akan_datang`** (dan `batas_pengajuan_soal` belum lewat) → `sedang_mengadakan`, **3) tidak ada keduanya** → `tidak_sedang_mengadakan` |

Catatan: kalau suatu saat ada lebih dari satu event aktif bersamaan (jarang tapi mungkin), prioritas di atas menentukan status mana yang ditampilkan di profil (event yang "berlangsung" selalu menang).

> **Format teks panjang**: disimpan sebagai **Markdown**, bukan HTML mentah — lebih aman dari XSS dan lebih ringan daripada rich-text editor WYSIWYG penuh. Frontend yang render ke HTML saat ditampilkan (lihat dokumen FE §6).

## 6. Autentikasi Admin & 2FA (dengan mekanisme handover)

Alur login:
1. `POST /api/auth/login/` — username + password. Kalau valid dan TOTP sudah dikonfirmasi → server minta step 2 (jangan langsung buat session penuh).
2. `POST /api/auth/verify-otp/` — kode 6 digit dari authenticator app. Kalau cocok → session cookie (`httpOnly`, `Secure`, `SameSite=Lax` atau `None` tergantung setup domain — lihat §9) diterbitkan.
3. Rate limiting percobaan login (per IP + per username) pakai `django-axes` atau throttle DRF custom, untuk cegah brute force di kedua step.

Setup 2FA:
- Saat akun admin baru dibuat oleh super-admin, sistem generate `secret` TOTP acak + **10 recovery code** sekali pakai (di-hash di DB, ditampilkan sekali ke admin baru untuk disimpan).
- Admin baru login pertama kali → wajib scan QR code (`otpauth://` URI dari `secret`) dengan Google Authenticator/Authy, lalu masukkan kode konfirmasi sebelum akun aktif penuh.

**Mekanisme handover (poin penting sesuai kebutuhan Anda):**
- Super-admin (Anda, saat ini) bisa: membuat akun admin baru, **reset 2FA** admin lain (generate secret baru + recovery code baru — dipakai kalau HP/app authenticator santri pengganti berbeda dari pendahulunya), menonaktifkan akun admin lama saat lulus/purna tugas.
- Direkomendasikan ada **minimal 2 baris pertahanan**: 1 super-admin "cadangan" (Anda tetap pegang akses meski sudah lulus, atau serahkan ke pembina/asatidz) supaya kalau admin aktif kehilangan akses (HP hilang, lupa recovery code), masih ada jalan masuk tanpa harus akses server manual.

## 7. Alur Pengajuan Soal (Dashboard, bukan Email langsung)

**Rekomendasi (sesuai permintaan Anda untuk direkomendasikan):** simpan submission di **dashboard event**, bukan kirim file lewat email. Alasan:
- File tidak tercecer di inbox / tidak hilang saat ganti admin (email pribadi vs institusi sering jadi masalah suksesi).
- Bisa diberi status (baru/direview/diterima/ditolak) dan dicari kembali per event.
- Auditable — cocok untuk konteks lembaga, bukan komunikasi personal.

**Tapi tetap pakai email** — bukan untuk kirim filenya, melainkan **notifikasi** "ada soal baru masuk, cek dashboard" (link langsung ke submission-nya) via Gmail/Workspace pesantren yang sudah tersedia (SMTP + App Password). Ini best-of-both: data tetap terpusat di dashboard, tapi admin tetap dapat alert real-time tanpa harus buka dashboard tiap saat.

Validasi form publik:
- Wajib: `nama_pengirim`, `delegasi_asal`, `file_pdf`
- File PDF: cek `content-type` + magic bytes (bukan cuma ekstensi), maks ukuran (rekomendasi 10MB, via env var), disimpan ke R2 dengan nama file di-randomize (hindari path traversal / overwrite).
- Rate limit per IP (mis. maks 5 submission/jam) untuk cegah spam.
- Submission hanya diterima jika `event.status == akan_datang` dan sebelum `batas_pengajuan_soal`.

## 8. API Endpoints (ringkas)

**Publik:**
| Method | Endpoint | Keterangan |
|---|---|---|
| GET | `/api/profile/` | Profil mahad + `total_arsip_keputusan` + `status_kegiatan` (lihat §5a) |
| GET | `/api/keputusan/?search=&tahun=&ordering=` | List arsip (pagination, search judul/isi, filter tahun) |
| GET | `/api/keputusan/{slug}/` | Detail + soal-jawaban |
| GET | `/api/events/?search=&status=akan_datang\|berlangsung\|selesai&ordering=` | List event (untuk card: `banner`, `judul`, `tanggal_mulai` ikut di response) |
| GET | `/api/events/{id}/` | Detail event — termasuk `link_notulensi` + `catatan_is_active` kalau ada |
| GET | `/api/catatan/?search=&status=&ordering=` | List catatan untuk laman publik "Catatan" — query `Event` yang `link_notulensi` terisi, tiap item bawa `judul`, `link_notulensi`, `catatan_is_active` |
| POST | `/api/events/{id}/submit-soal/` | Ajukan soal (multipart) — ditolak (400) kalau event bukan `akan_datang` atau lewat deadline |

**Admin (butuh session + 2FA):**
| Method | Endpoint | Keterangan |
|---|---|---|
| POST | `/api/auth/login/`, `/api/auth/verify-otp/`, `/api/auth/logout/` | Alur login 2 langkah |
| CRUD | `/api/admin/events/` | Kelola event, termasuk upload `banner` dan isi `link_notulensi` (multipart) — **catatan diisi di sini, bukan endpoint terpisah** |
| GET/PATCH | `/api/admin/events/{id}/submissions/?search=&status=` | Review soal masuk |
| CRUD | `/api/admin/keputusan/?search=&status=` | Termasuk nested `soal_jawaban[]` saat create/update |
| POST/GET/PATCH | `/api/admin/accounts/` | **Superadmin only** — kelola admin lain |
| POST | `/api/admin/accounts/{id}/reset-2fa/` | **Superadmin only** — handover 2FA |

**Search & filter:** semua endpoint list di atas (publik maupun admin) dibangun dengan `django-filter` + DRF `SearchFilter`/`OrderingFilter`, supaya tiap laman FE yang menampilkan daftar (arsip, event, submission, catatan) konsisten punya kapabilitas cari & filter dari backend — bukan filter di sisi client saja (penting begitu jumlah data mulai banyak).

## 9. Keamanan (checklist)

- Session cookie `httpOnly` + `Secure` + `SameSite` — kalau memungkinkan, taruh FE di subdomain sama (`app.domain.com`) dan BE di (`api.domain.com`) supaya bisa pakai `SameSite=Lax` (lebih aman & sederhana daripada cross-site penuh dengan `SameSite=None`).
- CSRF protection aktif untuk endpoint yang pakai cookie session (Django default + `CSRF_TRUSTED_ORIGINS` diset ke domain frontend).
- `django-axes` / throttle untuk brute-force login.
- Validasi upload PDF ketat (magic bytes, size limit, random filename).
- HTTPS wajib di semua environment (Let's Encrypt di VPS).
- Backup otomatis: dump SQLite + snapshot bucket R2 terjadwal (cron harian, retensi mis. 14 hari).
- `SECRET_KEY`, kredensial SMTP, kredensial R2 semua lewat environment variable, tidak hardcode.

## 10. Environment Variables (draft)

```
DJANGO_SECRET_KEY=
DJANGO_DEBUG=False
ALLOWED_HOSTS=
CORS_ALLOWED_ORIGINS=
DATABASE_URL=sqlite:///db.sqlite3   # atau postgres:// kalau upgrade nanti
R2_ACCESS_KEY_ID=
R2_SECRET_ACCESS_KEY=
R2_BUCKET_NAME=
R2_ENDPOINT_URL=
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=          # App Password Gmail/Workspace
ADMIN_NOTIFICATION_EMAIL=
MAX_PDF_SIZE_MB=10
```

## 11. Fase Pengembangan

| Fase | Cakupan |
|---|---|
| 0 | Setup project Django + apps skeleton, konfigurasi R2 & SMTP, deployment dasar (VPS/PaaS) |
| 1 | `accounts`: model, TOTP setup + login 2 langkah, manajemen admin & reset 2FA (superadmin) |
| 2 | `profile_site`: model + expose read-only API (edit lewat Django Admin) |
| 3 | `events`: CRUD event (termasuk `banner` & `link_notulensi`), form submit soal publik, upload ke R2, notifikasi email |
| 4 | Endpoint publik `/api/catatan/` (query atas `Event`) + `catatan_is_active` |
| 5 | `archive`: CRUD keputusan + nested soal-jawaban, API publik dengan search/filter |
| 6 | Hardening: rate limiting, audit log, backup otomatis, review keamanan sebelum go-live |

## 12. Asumsi & Hal yang Masih Bisa Didiskusikan

- Profil mahad diasumsikan **satu** entitas (bukan multi-cabang). Kalau ternyata ada beberapa mahad/madrasah dalam satu yayasan, model `MahadProfile` perlu jadi non-singleton.
- Link notulensi (Google Docs/Microsoft Word Online) ditempel manual oleh admin saat membuat/edit event (bukan dibuat otomatis via API Google/Microsoft) — jauh lebih sederhana dan cukup untuk kebutuhan saat ini. Mengatur permission "view only" pada link tersebut adalah tanggung jawab admin di sisi Google/Microsoft, sistem hanya menyimpan URL-nya.
- Status event (`akan_datang`/`berlangsung`/`selesai`) direkomendasikan auto-derive dari tanggal tapi dengan override manual admin (misal perlu perpanjang batas pengajuan mendadak).
- Domain untuk pesantren (untuk setup cookie subdomain di §9) — perlu dikonfirmasi apakah sudah ada domain sendiri, karena ini memengaruhi kemudahan setup auth cross-domain.
