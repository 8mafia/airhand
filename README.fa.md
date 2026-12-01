<p align="center"><img src="assets/icon.svg" width="96" alt="AirHand"></p>
<h1 align="center">AirHand</h1>
<p align="center"><b>ریموت دسکتاپ خودمیزبان با مدیریت متمرکز دستگاه‌ها</b><br>QUIC · Windows · Linux · Android · Web</p>
<p align="center"><a href="README.md">English</a> | <b>فارسی</b> | <a href="README.zh-CN.md">中文 (Upstream)</a></p>

---

> **نسخه آزمایشی v0.4.2-rc.2**: این فورک شامل مدیریت دستگاه‌ها و کدها توسط ادمین، دامنه و SSL، فهرست IP مجاز و مسیر اختصاصی پنل است. تغییرات در [PR شماره ۲](https://github.com/8mafia/airhand/pull/2) و شاخه توسعه قرار دارند. نسخه قدیمی دارای تنظیم کد توسط کاربر منسوخ است. سرویس فعال ارتقا داده نشده و انتشار رسمی تا تأیید نهایی مسدود است. Hermes صرفاً Hostname سِرور است و نام محصول AirHand باقی می‌ماند.

## معرفی

AirHand یک نرم‌افزار ریموت دسکتاپ با مجوز MIT، مبتنی بر پروژه [sqlpxc/airhand](https://github.com/sqlpxc/airhand) است. دستگاه کنترل‌شونده و کنترل‌کننده از طریق QUIC به Relay اختصاصی متصل می‌شوند و در صورت امکان شبکه، مسیر مستقیم نیز برقرار می‌شود. در نسخه مدیریتی، پنل مدیریت از Web Console جداست و کلاینت‌ها به Relay تعیین‌شده محدود هستند. یک Installer مشترک روی دستگاه‌های مجاز مختلف نصب می‌شود، بدون آنکه کلید هویت یا Pairing Code مشترک در آن قرار گیرد.

## امکانات و تغییرات

| بخش | قابلیت نسخه مدیریتی |
|---|---|
| فهرست دستگاه‌ها | Enrollment ID ثابت، نام گزارش‌شده، نام مدیریتی، OS، IP، آخرین اتصال، نسخه سیاست و وضعیت مبتنی بر Heartbeat |
| ثبت دستگاه | تا تطبیق شناسه و تأیید ادمین، دستگاه Pending باقی می‌ماند |
| Control Code | کد شش‌رقمی 100000 تا 999999، یکتا و تحت اختیار ادمین؛ کد بازنشسته قابل استفاده مجدد نیست |
| Pairing Code | کد شش‌رقمی اختصاصی ادمین؛ تغییر کد، مجوز Pairing قبلی را لغو می‌کند |
| کلاینت | عدم امکان تعیین یا تولید مجدد کد و تغییر Relay از تنظیمات برنامه |
| Relay | جلوگیری از ثبت Host قدیمی و درخواست Release توسط کلاینت در Managed Mode؛ تأیید دریافت سیاست پیش از فعال‌شدن کد |
| دستگاه آفلاین | دریافت آخرین سیاست پس از اتصال مجدد؛ قطع ثبت قدیمی یا لغوشده با بررسی دوره‌ای |
| پنل ادمین | احراز هویت با رمز، CSRF، کنترل نسخه تنظیمات، Audit History، مدیریت دستگاه |
| دامنه و SSL | تعیین دامنه از پنل، صدور و تمدید Let's Encrypt توسط Caddy، نمایش اعتبار و انقضا |
| IP Whitelist | IPv4 و IPv6، CIDR و بازه IP؛ پیش‌فرض Deny All |
| آدرس ادمین | مسیر دلخواه URL و اعمال آن روی تمام مسیرهای مدیریتی عمومی |
| بازیابی | دسترسی محلی احراز هویت‌شده با SSH Tunnel و TCP 8081 |
| Docker | حذف وابستگی Runtime سِرور و Web به GCR Distroless؛ Debian Slim و Overlayهای مدیریت و HTTPS |
| Build | Windows x64، Linux x64/ARM64 و Android؛ Relay برای Windows x64 و Linux x64/ARM64 |
| آپدیت | تنظیم Repo اختصاصی برای آپدیت؛ انتشار رسمی همچنان مشروط به پذیرش نهایی |

## دانلود نسخه آزمایشی و وضعیت تست

هر هفت هدف ساخت در [اجرای CI شماره 46742215567](https://github.com/8mafia/airhand/actions/runs/46742215567) مربوط به نسخه دارای SSL موفق شده‌اند. خروجی‌ها Artifact آزمایشی GitHub هستند، نه Release نهایی. برای دانلود وارد حساب GitHub شوید.

| فایل v0.4.2-rc.2 | معماری | دانلود |
|---|---|---|
| نصب‌کننده Windows | x64 | [EXE](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15537409238) |
| پکیج Linux | x64 | [DEB](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15536829929) |
| پکیج Linux | ARM64 | [DEB](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15537993076) |
| برنامه Android | دستگاه‌های سازگار | [APK](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15539955217) |
| Relay Windows | x64 | [Archive](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15539322975) |
| Relay Linux | x64 | [Archive](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15537278620) |
| Relay Linux | ARM64 | [Archive](https://github.com/8mafia/airhand/actions/runs/46742215567/artifacts/15539367780) |

در [اجرای بعدی CI برای Whitelist و مسیر ادمین](https://github.com/8mafia/airhand/actions/runs/46744170700)، Job تست مدیریت، پروتکل و Web موفق شد: ۹ تست Python شامل مسیر عمومی، بازیابی، اعتبارسنجی IP و بازه، ماندگاری، جلوگیری از Lockout، CSRF و دامنه؛ تست یکپارچه QUIC و تست‌های Rust نیز موفق بودند. سه Build باینری Relay در همین اجرا موفق شدند. در زمان ثبت این مستندات، نتیجه تمام Buildهای کلاینت در اجرای جدید هنوز تأیید نشده بود. برای آخرین وضعیت به نتیجه واقعی Jobها و Artifactها در همان لینک مراجعه کنید. Artifactها تاریخ انقضا دارند و مقصد انتشار دائمی پس از تأیید، بخش [Releases](https://github.com/8mafia/airhand/releases) خواهد بود.

APK آزمایشی بدون Keystore دائمی انتشار ساخته شده است؛ کلید موقت برای ارتقای مطمئن نسخه‌های بعدی مناسب نیست. نسخه‌های Managed را با Relay قدیمی و کلاینت‌های منسوخ برای محیط عملیاتی ترکیب نکنید.

## معماری

```mermaid
flowchart LR
    H["Managed Host"] <-->|"QUIC UDP 4433"| R["Relay"]
    C["Controller"] <-->|"QUIC UDP 4433"| R
    H -. "Direct path" .- C
    R <--> D[("SQLite Policy & Bindings")]
    A["Admin Browser"] -->|"HTTPS 443"| P["Caddy"]
    P -->|"Private Unix socket"| M["Device Management"]
    S["SSH Tunnel"] -->|"Loopback 8081"| M
    M <--> D
    W["Optional Web Console"] <-->|"QUIC"| R
```

پنل مدیریت دستگاه‌ها با Web Console کنترل ریموت متفاوت است. Enrollment به معنی رضایت برای کنترل صفحه نیست. مجوزهای اشتراک‌گذاری سیستم‌عامل، احراز هویت سرتاسری نشست، نمایش اتصال‌های فعال و امکان قطع اتصال باقی می‌مانند. مدیر کدهای Pairing تعیین‌شده را می‌داند؛ این کدها از طریق TLS پین‌شده منتقل می‌شوند. برخلاف نسخه اصلی Unmanaged، در نسخه مدیریتی نمی‌توان گفت Pairing Code هرگز به سِرور نمی‌رسد.

## سیستم‌عامل‌ها و محدودیت‌ها

| پلتفرم | Host | Controller | وضعیت |
|---|---|---|---|
| Windows 10/11 x64 | بله | بله | Installer ساخته شده؛ نصب All Users امکان سرویس سیستمی دارد |
| Linux x64/ARM64 | X11 | بله | DEB ساخته شده؛ Host با Encoding نرم‌افزاری، Wayland Host پشتیبانی نمی‌شود |
| Android 7+ | با مجوز Screen Sharing | بله | APK ساخته شده؛ کنترل ورودی نیازمند Accessibility است |
| مرورگر | خیر | بله | Web Console جداگانه با Docker |
| macOS / iOS / iPadOS / Android TV | امکانات پروژه اصلی | امکانات پروژه اصلی | پذیرش مستقل برای انتشار مدیریتی انجام نشده است |

باینری Relay لینوکس با Toolchain جدید Debian 12 به glibc 2.36 یا جدیدتر نیاز دارد و با Ubuntu 24.04 سازگار است. امکانات پروژه اصلی شامل AV1/HEVC/H.264، شتاب‌دهی سخت‌افزاری، تا 120fps، صدا، Clipboard و چند مانیتور بسته به سخت‌افزار و پلتفرم هستند؛ Benchmark مستقل این امکانات در فورک انجام نشده است. [محدودیت‌های پلتفرم‌ها](docs/limitations.md).

## نصب اولیه — فقط روی محیط تست ایزوله

پیش‌نیازها: Docker Engine روی Linux، Docker Compose v2، git، openssl، دسترسی SSH مجاز و دسترسی UDP به Relay. برای HTTPS عمومی، DNS مستقیم و TCP 80/443 آزاد نیز لازم است. پیش از ارتقای سرویس فعال باید Backup و Rollback تست شوند.

دستورات زیر برای Checkout جدید روی **سِرور تست جداگانه** هستند. Compose فعلی نام کانتینر و پورت ثابت دارد؛ بدون ایجاد ایزولاسیون مناسب آن را هم‌زمان در کنار سرویس Production روی همان Host اجرا نکنید.

```bash
git clone --branch custom/hermes-client https://github.com/8mafia/airhand.git airhand-test
cd airhand-test
umask 077
touch .env
chmod 600 .env
grep -q '^AIRHAND_ADMIN_PASSWORD=' .env || printf 'AIRHAND_ADMIN_PASSWORD=%s\n' "$(openssl rand -hex 24)" >> .env
install -d -m 700 data/managed data/tls-config
docker compose -f docker-compose.yml -f compose.managed.yml config --quiet
docker compose -f docker-compose.yml -f compose.managed.yml up -d --build
docker compose -f docker-compose.yml -f compose.managed.yml ps
docker compose logs airhand | grep -i fingerprint
```

نام کاربری پنل **admin** است و رمز در فایل محافظت‌شده .env ریشه پروژه قرار دارد. رمز را خصوصی روی Host دریافت کنید. فایل .env یا خروجی Compose حاوی مقادیر Secret را منتشر نکنید. برای تست، کلاینت را با آدرس Relay تست و Fingerprint واقعی آن Build کنید. در ارتقای بعدی، گواهی و کلید خصوصی Relay موجود را حفظ کنید؛ تعویض گواهی باعث قطع اتصال کلاینت‌های دارای Pin قبلی می‌شود.

### ورود به پنل محلی

```bash
ssh -N -L 8081:127.0.0.1:8081 'SSH_USER@SERVER_ADDRESS'
```

در مرورگر سیستم مدیریتی، http://127.0.0.1:8081/ را باز و با رمز ادمین وارد شوید. پورت 8081 برای بازیابی محلی روی Loopback است و نباید مستقیم روی اینترنت یا Reverse Proxy عمومی منتشر شود.

### ثبت و مدیریت دستگاه

1. کلاینت Managed سازگار با Relay و Fingerprint صحیح را نصب کنید.
2. Host را به شکل عادی فعال کنید؛ در Android مجوز اشتراک صفحه سیستم‌عامل را هنگام شروع Sharing بدهید.
3. Enrollment ID کامل را از Tray دسکتاپ یا بخش Share اندروید با رکورد Pending در پنل تطبیق دهید.
4. برای هر دستگاه یک Control Code یکتا، Pairing Code غیرقابل‌حدس و اختصاصی، و نام مدیریتی تعیین کنید؛ سپس دستگاه را تأیید و فعال کنید.
5. تأیید نسخه سیاست و قابل دسترس شدن Host را بررسی کنید. اولین اتصال همچنان به Pairing و احراز هویت عادی نیاز دارد.
6. برای تغییر کد یا غیرفعال‌سازی دستگاه از پنل استفاده کنید. دستگاه آفلاین در اتصال بعدی سیاست جدید را می‌گیرد. تغییر Pairing Code مجوزهای قبلی را لغو می‌کند و اتصال مجدد با همان کد Lockout را پاک نمی‌کند.

کاربر از داخل برنامه نمی‌تواند کدها را انتخاب یا تولید مجدد کند یا Relay تعیین‌شده را تغییر دهد. امکان توقف Sharing، قطع نشست و لغو مجوز کنترل‌کنندگان باقی است. کاربر دارای Administrator/Root سیستم‌عامل همچنان می‌تواند نرم‌افزار را حذف یا دستکاری کند؛ این محصول ابزار ضد دستکاری کامل Endpoint نیست.

### دامنه و صدور SSL خودکار

```bash
docker compose -f docker-compose.yml -f compose.managed.yml -f compose.https.yml config --quiet
docker compose -f docker-compose.yml -f compose.managed.yml -f compose.https.yml up -d --build
```

- رکورد A/AAAA دامنه را به Host اشاره دهید؛ AAAA نامعتبر را حذف کنید و از DNS Only به‌جای Proxy CDN استفاده کنید.
- TCP 80 و 443 را برای ACME و HTTPS آزاد و قابل دسترس کنید؛ تداخل Reverse Proxy موجود را بررسی کنید.
- ابتدا در پنل محلی، بخش **Admin access** را باز و IPهای مجاز و مسیر موردنظر را تعریف کنید. دسترسی عمومی به‌صورت پیش‌فرض بسته است.
- در **Domain & SSL** فقط Hostname مانند airhand.example.com را وارد و **Save domain & issue SSL** را بزنید.
- Caddy درخواست گواهی Let's Encrypt را ثبت و تمدید را مدیریت می‌کند. صفحه را Refresh کنید تا وضعیت گواهی معتبر و تاریخ انقضا نمایش داده شود. صدور واقعی نیازمند بررسی DNS و ACME است.
- آدرس عمومی پیش‌فرض https://airhand.example.com/admin است؛ با تغییر مسیر، URL جدید اعمال می‌شود.

گواهی HTTPS پنل مستقل از گواهی و Fingerprint مربوط به Relay UDP 4433 است.

### IP Whitelist و آدرس اختصاصی ادمین

در بخش **Admin access** مسیر اختصاصی و IPهای مجاز را وارد کنید. نمونه زیر صرفاً IP مستنداتی است؛ با IP واقعی مجاز جایگزین کنید:

```text
192.0.2.10
198.51.100.0/24
192.0.2.20-192.0.2.50
2001:db8::1
2001:db8::/48
```

IPv4/IPv6، CIDR و بازه ابتدا تا انتها پشتیبانی می‌شوند. جداکننده می‌تواند خط جدید، کاما، فاصله یا Semicolon باشد. حداکثر ۲۵۶ شبکه نرمال‌شده پذیرفته می‌شود؛ /0 و ترکیبی که کل فضای آدرس را باز کند رد می‌شود. لیست خالی تمام دسترسی عمومی را مسدود می‌کند.

مسیر غیرریشه دلخواه مانند /noc/private-admin قابل تنظیم است و تمام فرم‌های مدیریتی عمومی از آن پیروی می‌کنند. تغییرات در SQLite ذخیره شده و بدون Restart اعمال می‌شوند. ادمین از طریق پنل عمومی نمی‌تواند IP فعلی خود را حذف کند؛ برای این کار از SSH Recovery استفاده کنید.

| شرایط | نتیجه |
|---|---|
| IP غیرمجاز | 403 |
| IP مجاز، مسیر اشتباه یا قدیمی | 404 |
| IP مجاز، مسیر صحیح، بدون احراز هویت | 401 |
| IP مجاز، مسیر صحیح، احراز هویت موفق | دسترسی |
| درخواست تغییر با CSRF نامعتبر | 403 |

Caddy هدر اختصاصی IP را بازنویسی کرده و از Unix Socket خصوصی استفاده می‌کند؛ X-Forwarded-For دلخواه قابل اعتماد نیست. DNS مستقیم لازم است و حفظ IP واقعی در Docker، خصوصاً IPv6، باید در محیط عملیاتی بررسی شود. IPهای مشترک CDN را Whitelist نکنید. مسیر اختصاصی جایگزین رمز نیست. شبکه مدیریتی Docker و Listener بازیابی باید تحت اعتماد مدیر Host باشند. Whitelist فقط روی پنل ادمین اعمال می‌شود و روی Relay یا Web Console جداگانه اثری ندارد.

### راه‌اندازی Web Console اختیاری

```bash
cd web
umask 077
touch .env
chmod 600 .env
grep -q '^AIRHAND_WEB_PASSWORD=' .env || printf 'AIRHAND_WEB_PASSWORD=%s\n' "$(openssl rand -hex 24)" >> .env
# AIRHAND_SERVER و AIRHAND_SERVER_FP را در web/.env مطابق Relay تنظیم کنید.
docker compose up -d --build
```

Web Console به‌صورت پیش‌فرض روی TCP 8080 است و رمز و گواهی جداگانه دارد. بدون احراز هویت و حفاظت شبکه آن را منتشر نکنید. دامنه، SSL، مسیر و Whitelist پنل ادمین به‌صورت خودکار برای این سرویس اعمال نمی‌شوند.

## تنظیمات و اطلاعات پایدار

| متغیر یا مسیر | کاربرد |
|---|---|
| AIRHAND_SERVER / AIRHAND_SERVER_FP | آدرس UDP Relay و SHA-256 Certificate Pin در Build |
| AIRHAND_UPDATE_REPO | Repo اختصاصی آپدیت (8mafia/airhand) |
| AIRHAND_ADMIN_PASSWORD | رمز ادمین حداقل ۱۶ کاراکتر در .env ریشه |
| AIRHAND_MANAGED_DB | دیتابیس مدیریتی داخل کانتینر |
| AIRHAND_DB | دیتابیس Binding مربوط به Relay |
| AIRHAND_TLS_DIR / AIRHAND_PUBLIC_SOCKET | پوشه تنظیم SSL / Unix Socket داخلی |
| AIRHAND_WEB_PASSWORD | رمز مستقل Web Console |
| data/cert.pem, data/key.pem, data/airhand.db | گواهی، کلید و Binding قدیمی Relay؛ حفظ شوند |
| data/managed/devices.db | دستگاه‌ها، سیاست Pairing، سیاست دسترسی و Audit؛ حساس |
| data/managed/relay-codes.db | Binding و مالکیت Managed Relay |
| data/tls-config/ | دامنه درخواستی و وضعیت Proxy |
| airhand-acme / airhand-caddy-config | Volumeهای پایدار گواهی، کلید و تنظیمات Caddy |

آدرس و Pin پیش‌فرض در سورس و Workflow فورک تنظیم شده‌اند. در تست ایزوله مقادیر Build را با آدرس و Pin تست جایگزین کنید. رمز، توکن، کلید خصوصی و Keystore نباید در Git قرار گیرند. از کل اطلاعات پایدار، از جمله Volumeهای Caddy، Backup امن و سازگار تهیه کنید؛ کپی فایل SQLite در حال اجرا ممکن است تراکنش‌های WAL را جا بیندازد.

| پورت | کاربرد |
|---|---|
| UDP 4433 | QUIC Relay |
| TCP 80/443 | Caddy، ACME و HTTPS اختیاری |
| TCP 8081 | بازیابی پنل، فقط Loopback Host |
| TCP 8080 | Web Console اختیاری با حفاظت مستقل |

## Build از سورس و انتشار

پیش‌نیازهای Rust، Node.js و وابستگی‌های پلتفرم را طبق [راهنمای Build](docs/building.md) نصب کنید. مثال Linux:

```bash
cd client
npm ci
export AIRHAND_SERVER=relay.example.com:4433
export AIRHAND_SERVER_FP='REPLACE_WITH_ACTUAL_64_HEX_FINGERPRINT'
export AIRHAND_UPDATE_REPO=8mafia/airhand
npm run tauri build
```

در PowerShell به‌جای export از $env:AIRHAND_SERVER، $env:AIRHAND_SERVER_FP و $env:AIRHAND_UPDATE_REPO استفاده کنید. خروجی Desktop در client/src-tauri/target/release/bundle/ قرار می‌گیرد. برای Android از [راهنمای APK](docs/building.md#android-apk) استفاده کنید. Relay، Host، Controller و Web Console باید از Revision سازگار و بررسی‌شده ساخته شوند؛ یکسان بودن شماره پروتکل به معنی سازگاری Host قدیمی با Managed Relay نیست.

Workflow ساخت در [.github/workflows/release.yml](.github/workflows/release.yml) قرار دارد. برای امضای دائمی Android باید چهار Secret زیر در GitHub Actions تنظیم شوند:

- ANDROID_KEYSTORE_BASE64
- ANDROID_KEYSTORE_PASSWORD
- ANDROID_KEY_ALIAS
- ANDROID_KEY_PASSWORD

Keystore و رمزها را در محل امن نگه دارید و Backup آفلاین تهیه کنید. انتشار رسمی عمداً تا تکمیل پذیرش امنیتی و عملیاتی غیرفعال است.

## امنیت و بهره‌برداری

- TLS 1.3/QUIC و Certificate Pinning؛ رمزنگاری سرتاسری نشست، مجوز Sharing و نمایش اتصال فعال حفظ شده‌اند. در حالت Browser، Web Console نقطه پایان رمزنگاری سرتاسری است.
- Enrollment Credential با شناسه عمومی و Control Code متفاوت است. شناسه دستگاه را از مسیر مستقل تطبیق دهید و دستگاه ناشناس را تأیید نکنید.
- Pairing Code متمرکز در دیتابیس مدیریت نگهداری می‌شود؛ حفاظت آن بر اساس مجوز فایل و TLS است، نه رمزنگاری مستقل داده در حالت سکون. Backup نیز باید محافظت شود.
- Managed Relay ثبت قدیمی و درخواست تغییر کد توسط کاربر را رد می‌کند؛ تأیید نسخه سیاست و بررسی دوره‌ای برای کنترل دسترسی اعمال می‌شوند. کد بازنشسته مجدداً اختصاص نمی‌یابد.
- رمز ادمین، IP Whitelist، CSRF، تطبیق مسیر، کنترل نسخه تنظیمات و Audit History از عملیات مدیریتی محافظت می‌کنند. Docker Socket و Caddy Admin API عمومی نیستند.
- رمزهای قوی و متفاوت برای Admin/Web و Pairing Code غیرقابل‌حدس برای هر دستگاه استفاده کنید. مسیر مخفی به‌تنهایی معیار امنیت نیست.
- قبل از Production، انتقال IP واقعی، صدور و تمدید ACME، بازیابی محلی، کلاینت‌های سه پلتفرم، Reconnect، Disable/Enable، Lockout، پایان نشست و Rollback را عملاً بررسی کنید. خاتمه نشست مستقیم پس از لغو دسترسی را نیز آزمایش کنید؛ تست CI جایگزین تمام سناریوهای دستگاه واقعی نیست.
- گواهی و دیتابیس Binding اصلی را حفظ کنید. Managed Mode دیتابیس Binding جدا دارد و دستگاه‌ها باید ثبت و تأیید شوند. دو Relay را روی داده قابل‌نوشتن مشترک اجرا نکنید.

## تاریخچه تغییرات

| مرحله | تغییرات |
|---|---|
| v0.4.2-rc.1 (منسوخ) | پیش‌فرض Relay/Pin، Docker Debian، CI ساخت کلاینت؛ طرح تعیین کد محلی کنار گذاشته شد |
| v0.4.2-rc.2 — مدیریت | پنل و DB، Enrollment، سیاست کد فقط ادمین، محدودیت کلاینت، تست QUIC |
| v0.4.2-rc.2 — HTTPS | دامنه، SSL خودکار، Volume پایدار Caddy، Toolchain لینوکس Relay بر پایه Debian 12 |
| v0.4.2-rc.2 — کنترل دسترسی | Whitelist پیش‌فرض Deny All، مسیر اختصاصی، جداسازی Proxy و Recovery، جلوگیری از Lockout، Audit و تست HTTP |

## مستندات و ساختار سورس

- [راهنمای استقرار مدیریتی](docs/managed.md)
- [استفاده](docs/usage.md)، [استقرار](docs/deploy.md)، [اندروید](docs/android.md)، [معماری](docs/architecture.md)، [امنیت](docs/security.md)، [توسعه](docs/development.md)
- [PR شماره ۲](https://github.com/8mafia/airhand/pull/2)، [Actions](https://github.com/8mafia/airhand/actions)، [Releases](https://github.com/8mafia/airhand/releases)

مستندات Upstream درباره رفتار Unmanaged نوشته شده‌اند. در صورت تضاد، README فعلی و مستندات Managed برای این فورک ملاک هستند.

| پوشه | کاربرد |
|---|---|
| management/ | پنل ادمین، Access Policy، دامنه و SSL، تست و Proxy |
| server/ | Relay، مدیریت سیاست و SQLite |
| crates/ | پروتکل، Link و Mobile Core |
| client/ | کلاینت Desktop با Tauri/Rust و React |
| android/ | Kotlin/Compose و JNI |
| web/ | Web Console کنترل ریموت |
| ios/ | سورس پروژه اصلی؛ خارج از اهداف انتشار Managed |

## مجوز

[MIT](LICENSE) — پروژه اصلی [sqlpxc/airhand](https://github.com/sqlpxc/airhand).
