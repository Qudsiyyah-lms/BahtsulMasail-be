# BahtsulMasail — Backend (Django)

Lihat [`RENCANA.md`](./RENCANA.md) untuk rencana arsitektur lengkap. README ini hanya quickstart menjalankan proyek secara lokal.

## Quickstart (Windows / PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
# edit .env sesuai kebutuhan (default sudah cukup untuk dev lokal dengan SQLite)

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Quickstart (bash)

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash di Windows; di Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Server jalan di `http://127.0.0.1:8000/`. Django Admin di `/admin/`, health check di `/api/health/`.

## Struktur

```
config/settings/{base,dev,prod}.py   # settings dipisah per environment (lihat RENCANA.md §3)
apps/
  accounts/       # AdminUser, TOTPDevice, AdminAuditLog
  profile_site/   # MahadProfile (singleton)
  events/         # Event (termasuk link_notulensi & banner), QuestionSubmission
  archive/        # Keputusan, SoalJawaban
  core/           # util bersama (kosong untuk sekarang)
```

Environment aktif ditentukan oleh `DJANGO_SETTINGS_MODULE` (default `config.settings.dev` untuk `manage.py`, `config.settings.prod` untuk `wsgi.py`/`asgi.py` — override lewat `.env` kalau perlu).

## Status

Ini masih tahap **skeleton/Fase 0** sesuai RENCANA.md — model data, settings, dan Django Admin sudah jalan. Belum ada: serializer/viewset DRF, alur login 2FA, upload ke R2, notifikasi email. Lihat RENCANA.md §11 untuk urutan fase berikutnya.
