# صف نوبت آزمایشگاه

محمدصدرالدین ضیاالدینی · 40231420

## اجرای نسخهٔ اصلی

از پوشهٔ `part2` در PowerShell یا ترمینال Linux کار کنید. در Windows، Docker Desktop را روی Linux containers بگذارید. فایل `.env.example` را به `.env` کپی کنید و در صورت نیاز `APP_PORT` را عوض کنید.

```powershell
Copy-Item .env.example .env
docker compose up -d --build --scale app=3
docker compose ps
docker compose logs --tail 30 proxy
```

- `GET /health` → `200 ok`
- `POST /join` با بدنهٔ `{"name":"Ali"}` → `200` با طول جدید صف
- `POST /next` → `200` با نام نفر اول یا `404 empty`

برای مرحلهٔ تک‌نمونه‌ای، با پروژهٔ جدا اجرا کنید تا پورت یا داده با آزمایش سه‌نمونه‌ای تداخل پیدا نکند. ابتدا هر سرویس دیگری را که از همان پورت استفاده می‌کند متوقف کنید.

```powershell
docker compose -p hw2-single -f compose.single.yaml up -d --build
docker compose -p hw2-single -f compose.single.yaml exec app cat /data/queue.txt
docker compose -p hw2-single -f compose.single.yaml rm -s -f app
docker compose -p hw2-single -f compose.single.yaml up -d app
docker compose -p hw2-single -f compose.single.yaml exec app cat /data/queue.txt
docker compose -p hw2-single -f compose.single.yaml down
```

Collection پوشهٔ `postman` را Import کنید. درصورت تغییر پورت، `baseUrl` را تغییر دهید. پیش از اجرای دو دستور خواندن فایل، چند نام ثبت کنید و یک نوبت بردارید. گزینهٔ `down -v` دادهٔ آزمایشی را پاک می‌کند.

## تست و همزمانی

```bash
cd part2
python -m pip install -r requirements-dev.txt
pytest
```

تست فایلی را در Linux، WSL یا محیط Linux-based CI اجرا کنید. قفل `fcntl` روی Python بومی Windows وجود ندارد. اسکریپت‌های HTTP را می‌توان از Python بومی Windows هم اجرا کرد، چون سرویس داخل Docker است.

```powershell
python tools/concurrent_join.py --url http://localhost:8000 --drain
python tools/concurrent_next.py --url http://localhost:8000
docker compose logs --tail 30 proxy
```

برای نسخهٔ بدون قفل، از **ریشهٔ مخزن** روی یک شاخهٔ آزمایشی جدا `git apply part2/tools/unlocked.patch` را اجرا کنید. نسخهٔ بدون قفل را روی شاخهٔ اصلی منتشر نکنید. برای هر دو آزمایش از ابتدا صف خالی و یک Compose project اختصاصی استفاده کنید. هنگام سنجش `join`، درخواست دیگری به `next` نفرستید. در baseline، تأخیر ۲۰ میلی‌ثانیه‌ای عمداً بین شمارش و نوشتن است.

## نسخهٔ Redis و Prometheus

```powershell
docker compose down
docker compose -p hw2-bonus -f compose.yaml -f compose.bonus.yaml up -d --build --scale app=3
docker compose -p hw2-bonus -f compose.yaml -f compose.bonus.yaml ps
python tools/concurrent_join.py --url http://localhost:8000 --drain
python tools/concurrent_next.py --url http://localhost:8000
```

برای آزمایش ماندگاری، دو نام اضافه کنید، حداقل یک ثانیه صبر کنید، سپس این دو دستور را بزنید و دوباره `/next` را صدا کنید.

```powershell
docker compose -p hw2-bonus -f compose.yaml -f compose.bonus.yaml rm -s -f db
docker compose -p hw2-bonus -f compose.yaml -f compose.bonus.yaml up -d db
```

Prometheus روی `http://localhost:9090` است. در صفحهٔ Targets سه app و یک exporter را بررسی کنید. چند بار batch دویست‌تایی را با `--drain` اجرا کنید و بین آن‌ها یک نام خالی بفرستید. برای آزمایش قطعی، Redis را با `stop db` متوقف و با `start db` دوباره آغاز کنید. `/health` سلامت خود فرایند HTTP را می‌دهد. درخواست معتبر تغییردهنده هنگام قطع Redis باید ۵۰۳ بدهد. `up{job="db"}` وضعیت scrape کردن exporter و `redis_up` وضعیت دسترسی آن به Redis را نشان می‌دهد.

```promql
sum(rate(http_requests_total{job="app",route!="/metrics"}[1m]))
sum by (status) (rate(http_errors_total{job="app"}[1m]))
sum(rate(http_request_duration_seconds_sum{job="app",route!="/metrics"}[1m])) / sum(rate(http_request_duration_seconds_count{job="app",route!="/metrics"}[1m]))
histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{job="app",route!="/metrics"}[1m])))
max(queue_depth{job="app"})
redis_up
redis_memory_used_bytes
redis_commands_processed_total
```

## انتشار واقعی و تکمیل تصاویر

1. در GitHub یک مخزن عمومی با شاخهٔ `main` بسازید. محتوای پوشهٔ `code` باید ریشهٔ مخزن باشد. در Settings → Pages، منبع را GitHub Actions انتخاب کنید.
2. در اولین commit جملهٔ عنصر `sentence` را «صف نوبت آزمایشگاه آمادهٔ ثبت نوبت است.» بگذارید. مقدار `__VERSION__` دست‌نخورده بماند. اولین push شاخهٔ `main` را انجام دهید و صبر کنید هر شش job اجرا شود. پس از ساخت package `lab-queue`، از Package settings دسترسی آن را Public کنید.
3. شاخه‌ای مانند `release-sentence` بسازید و جمله را به «صف نوبت آزمایشگاه با سه نمونهٔ سرویس اجرا می‌شود.» تغییر دهید. شاخه را push کنید و PR بسازید. از اجرای PR برای تصویر ۱۰ عکس بگیرید. PR را merge کنید و از اجرای `main`، Git tags و GHCR برای تصویر ۱۱ عکس بگیرید.
4. از Pages با نسخهٔ دوم عکس بگیرید. در Actions، workflow دستی را روی شاخهٔ `main` اجرا کنید و tag نسخهٔ اول را وارد کنید. از فرم اجرا و همان URL بعد از انتشار دوباره عکس بگیرید. این‌ها تصویر ۱۲ هستند.
5. شواهد محلی داخل بسته با پسوند `-local` مشخص‌اند. برای تحویل مطابق صورت تمرین، تصاویر اجرای واقعی Docker/Postman/GitHub را در `screenshots` با نام‌های مقرر بگذارید و سه آدرس واقعی را در گزارش وارد کنید.
