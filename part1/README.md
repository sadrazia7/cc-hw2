# آزمایش‌های Docker

از پوشهٔ `part1` با Docker Desktop در حالت Linux containers و PowerShell کار کنید. `hostname` نام واقعی میزبان را نشان می‌دهد.

```powershell
hostname
docker version
docker pull gosonic/sonic:latest
docker image ls gosonic/sonic
docker image history gosonic/sonic:latest
docker image inspect gosonic/sonic:latest --format '{{json .Config.ExposedPorts}}'
docker image inspect gosonic/sonic:latest --format '{{len .RootFS.Layers}}'
docker run -d --name cc-hello -p 8080:8080 gosonic/sonic:latest
Start-Process http://localhost:8080
docker logs cc-hello
docker run -d --name cc-hello-2 -p 8081:8080 gosonic/sonic:latest
docker ps
Invoke-WebRequest http://localhost:8080 | Select-Object StatusCode
Invoke-WebRequest http://localhost:8081 | Select-Object StatusCode
docker stop cc-hello cc-hello-2
docker rm cc-hello cc-hello-2
docker ps -a
docker image ls gosonic/sonic
```

## Full، Slim و Cache

```powershell
docker build --progress=plain -t full .
docker run --rm full
docker build --progress=plain -f Dockerfile.slim -t slim .
docker image ls full
docker image ls slim

# با حساب خودتان وارد شوید. توکن را در فرمان، تصویر یا فایل ذخیره نکنید.
docker login ghcr.io -u YOUR_GITHUB_USERNAME
$repo = 'ghcr.io/YOUR_LOWERCASE_GITHUB_USERNAME/cc-hello:slim'
docker tag slim $repo
docker push $repo
docker image rm $repo slim
docker pull $repo
docker run --rm $repo

$source = Get-Content app.py -Raw
try {
    docker build --no-cache --progress=plain -t full .
    Add-Content app.py '# Cache experiment'
    docker build --progress=plain -t full .
} finally {
    Set-Content app.py $source -NoNewline -Encoding utf8
}
```

پس از push در تنظیمات package `cc-hello` دسترسی را Public کنید. در build دوم باید مرحلهٔ نصب وابستگی `CACHED` باشد. مقدار `$repo` را با نام واقعی حساب جایگزین کنید.

## ممیزی رمز ساختگی

```powershell
Set-Location secrets
docker build -f Dockerfile.leaky -t secret-leaky .
docker run --rm secret-leaky
docker save -o leaky.tar secret-leaky
python inspect_layers.py leaky.tar --expect present
docker build --no-cache -f Dockerfile.secret --secret 'id=demo,src=secret.txt' -t secret-safe .
docker run --rm secret-safe
docker save -o safe.tar secret-safe
docker image inspect secret-safe
docker image history --no-trunc secret-safe
python inspect_layers.py safe.tar --expect absent
```

فایل `secret.txt` همراه تمرین یک مقدار ساختگی دارد. آرشیوهای image و فایل‌های حجیم تولیدشده را داخل ZIP قرار ندهید.
