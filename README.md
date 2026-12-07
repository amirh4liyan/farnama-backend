# فرنما — سرور (farnama-backend)

کد سمت سرور فرنما، سامانه معاونت فرهنگی دانشگاه. این مخزن API مورد استفاده اپلیکیشن اندروید و پنل مدیریت کارشناسان را فراهم می‌کند.

- **فناوری‌ها:** Python 3.13 ،Django 5.2 ،Django REST Framework و PostgreSQL 17
- **اجرا:** کل سرور با Docker Compose اجرا می‌شود
- **مخزن اصلی پروژه و مستندات:** [farnama-docs](https://github.com/amirh4liyan/farnama-docs)
- **اپلیکیشن اندروید:** [farnama-android](https://github.com/amirh4liyan/farnama-android)

## پیش‌نیازها

- **داکر:** Docker Engine به‌همراه افزونه Docker Compose
- **ابزار uv (اختیاری):** فقط برای افزودن وابستگی‌ها و شناخت کد توسط IDE لازم است؛ برای اجرای سرور لازم نیست

## راه‌اندازی اولیه (یک بار)

۱. مخزن را clone کنید و وارد پوشهٔ آن شوید:

```bash
git clone https://github.com/amirh4liyan/farnama-backend.git
cd farnama-backend
```

۲. فایل تنظیمات محلی (`env.`) را از روی نمونه (`env.example.`) بسازید:

```bash
cp .env.example .env
```

۳. در فایل `env.`، باید مقدار `DJANGO_SECRET_KEY` و `POSTGRES_PASSWORD` را عوض کنید. مقدار `POSTGRES_PASSWORD` را می‌توانید به صورت دلخواه تعیین کنید اما برای مقدار `DJANGO_SECRET_KEY` بهتر است با دستور زیر یک کلید مخفی امن بسازید:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```

۴. شناسه کاربری خود را بررسی کنید:

```bash
id -u
id -g
```

اگر خروجی هر دو `1000` است، کاری لازم نیست. در غیر این صورت، به مسئول یکپارچه‌سازی (امیرحسین عالیان) اطلاع دهید.

۵. سرور را اجرا کنید:

```bash
docker compose up --build
```

در اولین اجرا، ایمیج‌ها دانلود و جدول‌های پایگاه داده ساخته می‌شوند. سرور روی `http://localhost:8000` در دسترس است.

۶. در یک ترمینال دیگر، با دستور زیر حساب مدیر بسازید:

```bash
docker compose exec web python manage.py createsuperuser
```

۷. با همین حساب در `http://localhost:8000/admin/` وارد شوید.

## کار روزانه

برای شروع کار، و همچنین بعد از هر `git pull`:

```bash
docker compose up --build
```

این دستور در صورت تغییر وابستگی‌ها ایمیج را به‌روز می‌کند، migrationهای جدید را اجرا می‌کند و سرور را بالا می‌آورد. سرور توسعه با هر تغییر در کد، خودکار دوباره بارگذاری می‌شود.

برای متوقف کردن:

```bash
docker compose down
```

داده‌های پایگاه داده با این دستور حفظ می‌شوند. افزودن گزینه `-v` به این دستور **همه داده‌ها را پاک می‌کند**.

## دستورهای پرکاربرد

| کار                               | دستور                                                         |
| --------------------------------- | ------------------------------------------------------------- |
| ساخت migration پس از تغییر مدل‌ها | `docker compose run --rm web python manage.py makemigrations` |
| ساخت اپ جدید                      | `docker compose run --rm web python manage.py startapp <نام>` |
| پوسته تعاملی Django               | `docker compose exec web python manage.py shell`              |
| مشاهده گزارش‌های سرور             | `docker compose logs -f web`                                  |

## افزودن وابستگی

وابستگی‌ها با uv و روی سیستم خودتان اضافه می‌شوند:

```bash
uv add <نام-بسته>
```

این دستور `pyproject.toml` و `uv.lock` را به‌روز می‌کند. هر دو فایل را commit کنید. سایر اعضا با اجرای بعدی `docker compose up --build` بسته جدید را دریافت می‌کنند.

## روند کار با Git

- **شاخه‌ها:** هر تغییر روی یک شاخه جداگانه انجام می‌شود و از طریق Pull Request وارد `main` می‌شود.
- **بازبینی:** هر Pull Request پیش از ادغام به تأیید نیاز دارد.
- **فایل‌های migration:** فایل‌های migration را همان کسی که مدل را تغییر داده می‌سازد و همراه همان تغییر commit می‌کند.
- **فایل `env.`:** هرگز commit نمی‌شود؛ تنظیمات نمونه در `env.example.` نگه‌داری می‌شود.

## ساختار پوشه‌ها

```
farnama-backend/
├── config/          تنظیمات کل پروژه و نقشه آدرس‌ها
├── accounts/        کاربران و پروفایل دانشجو
├── associations/    تشکل‌ها، رشته‌ها و عضویت‌ها
├── elections/       انتخابات، نامزدها و برگه‌های رأی
├── Dockerfile       دستورالعمل ساخت ایمیج سرور
├── compose.yaml     تعریف سرویس‌های سرور و پایگاه داده
└── .env.example     نمونه متغیرهای محیطی
```

## مدل‌های داده

پایگاه داده به سه اپ تقسیم شده و در مجموع ۱۰ مدل دارد:

| اپ | مدل‌ها | مسئولیت |
| --- | --- | --- |
| `accounts` | `User`, `StudentProfile` | هویت، احراز هویت و پروفایل دانشجو |
| `associations` | `Association`, `Major`, `AssociationMembership` | تشکل‌ها، رشته‌ها و عضویت |
| `elections` | `Election`, `Candidate`, `ElectionParticipation`, `Ballot`, `BallotSelection` | انتخابات، نامزدها، مشارکت و برگه‌های رأی |

**روابط و محدودیت‌ها:**

- `User` مدل کاربر سفارشی با کلید اصلی `UUID` و فیلد `role` است؛ `student_number` در `StudentProfile` قرار دارد.
- `User ↔ StudentProfile` یک‌به‌یک، `Major → Association` و `StudentProfile → Major` از نوع `ForeignKey`.
- `AssociationMembership → User/Association`، `Election → Association`، `Candidate/ElectionParticipation/Ballot → Election`، `Candidate/ElectionParticipation → StudentProfile` و `BallotSelection → Ballot/Candidate`.
- یکتایی: `(user, association)` در عضویت، `(election, student)` در نامزدی و مشارکت، و `(ballot, candidate)` در انتخاب برگه.
- `CheckConstraint` برای معتبر بودن بازه‌های ثبت‌نام و رأی‌گیری.
- برای شکستن وابستگی حلقه‌ای مهاجرت‌ها، ساخت `StudentProfile` در `accounts.0001` و افزودن کلیدهای خارجی آن در `accounts.0002` انجام می‌شود.

اجرای تست‌های مدل، روابط، محدودیت‌ها و صفحات ادمین:

```bash
docker compose exec web python manage.py test
```

## API

احراز هویت با **JWT** (پکیج `djangorestframework-simplejwt`) انجام می‌شود. توکن را در هدر زیر بفرستید:

```text
Authorization: Bearer <access_token>
```

پاسخ‌های فهرستی صفحه‌بندی می‌شوند (`?page=2`، ۲۰ آیتم در هر صفحه). پارامترهای `?search=` و `?ordering=` نیز در ویو‌ست‌ها فعال هستند.

### بررسی سلامت و ریشه

| متد | مسیر | دسترسی | توضیح |
| --- | --- | --- | --- |
| `GET` | `/` | عمومی | ایندکس API و فهرست مسیرهای اصلی |
| `GET` | `/api/` | عمومی | همان ایندکس برای تست سریع API |
| `GET/POST` | `/api/health/` | عمومی | بررسی سلامت سرویس |

### احراز هویت

| متد | مسیر | دسترسی | توضیح |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register/` | عمومی | ثبت‌نام دانشجو + ساخت `StudentProfile` + برگرداندن `access`/`refresh` |
| `POST` | `/api/auth/login/` | عمومی | ورود با `username`/`password` و دریافت توکن‌ها + اطلاعات کاربر |
| `POST` | `/api/auth/refresh/` | عمومی | دریافت `access` جدید با `refresh` |
| `POST` | `/api/auth/verify/` | عمومی | بررسی معتبر بودن توکن |
| `GET/PATCH` | `/api/auth/me/` | کاربر واردشده | خواندن/ویرایش نام کاربری خود |
| `POST` | `/api/auth/change-password/` | کاربر واردشده | تغییر رمز با `old_password` و `new_password` |

### کاربران و پروفایل دانشجویی

| متد | مسیر | دسترسی | توضیح |
| --- | --- | --- | --- |
| `GET/POST` | `/api/users/` | فقط staff | فهرست/ساخت کاربر |
| `GET/PATCH/DELETE` | `/api/users/{id}/` | staff یا خود کاربر | کاربر عادی فقط نام کاربری خود را می‌تواند تغییر دهد |
| `GET/POST` | `/api/student-profiles/` | فقط staff | فهرست/ساخت پروفایل |
| `GET/PATCH/DELETE` | `/api/student-profiles/{id}/` | staff یا صاحب پروفایل | دانشجو فقط `national_id` را می‌تواند تغییر دهد |

### انجمن‌ها، رشته‌ها و عضویت

| متد | مسیر | دسترسی | توضیح |
| --- | --- | --- | --- |
| `GET/POST` | `/api/associations/` | خواندن: کاربر واردشده، نوشتن: staff | فیلتر `?is_active=` |
| `GET/POST` | `/api/majors/` | خواندن: کاربر واردشده، نوشتن: staff | فیلتر `?association=`، `?faculty_code=`، `?major_code=` |
| `GET/POST` | `/api/memberships/` | خواندن: کاربر واردشده، نوشتن: staff | فیلتر `?association=`، `?user=`، `?role=`، `?is_active=` |

### انتخابات و نامزدها

| متد | مسیر | دسترسی | توضیح |
| --- | --- | --- | --- |
| `GET/POST` | `/api/elections/` | خواندن: کاربر واردشده، نوشتن: staff | فیلتر `?association=`، `?status=`، `?search=` |
| `GET/POST` | `/api/candidates/` | خواندن: کاربر واردشده، نوشتن: staff | فیلتر `?election=`، `?status=`، `?student=` |
| `POST` | `/api/elections/{id}/nominate/` | دانشجو | ثبت نامزدی خودش در بازهٔ ثبت‌نام و انجمن رشتهٔ خودش |
| `POST` | `/api/elections/{id}/vote/` | دانشجو | بدنه: `{"candidate_ids": [1, 2]}` |
| `GET` | `/api/elections/{id}/results/` | staff همیشه؛ دانشجو بعد از `Finished` | شمارش آرا به تفکیک نامزد |

### قواعد ثبت رأی

- وضعیت انتخابات باید `Voting` باشد و زمان درخواست داخل بازهٔ `voting_start` تا `voting_end` قرار گیرد.
- کاربر باید `StudentProfile` داشته باشد و رشتهٔ او متعلق به همان انجمنِ انتخابات باشد.
- تعداد انتخاب‌ها باید بین ۱ و `max_votes` باشد و شناسه‌ها تکراری نباشند.
- فقط نامزدهای `Approved` همان انتخابات قابل انتخاب هستند.
- رأی تکراری هم با بررسی اولیه و هم با محدودیت یکتایی دیتابیس رد می‌شود و پاسخ `409 Conflict` می‌گیرد.
- `ElectionParticipation`، `Ballot` و `BallotSelection` در یک تراکنش ثبت می‌شوند تا رأی ناقص باقی نماند.

### نمونهٔ فراخوانی

```bash
# ورود و دریافت توکن
curl -s -X POST http://localhost:8000/api/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"student","password":"your-password"}'

# درخواست احراز هویت‌شده
curl -s http://localhost:8000/api/elections/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

## نکته‌ها

- **شبکه ساخت ایمیج:** در `compose.yaml`، تنظیم `network: host` برای ساخت ایمیج عمدی است. روی شبکه‌هایی که از VPN یا تونل استفاده می‌کنند، دانلود بسته‌ها از شبکه مجازی Docker ناتمام می‌ماند و ساخت ایمیج شکست می‌خورد.
- **شناسه کاربری:** تنظیم `user` در `compose.yaml` باعث می‌شود فایل‌هایی که کانتینر می‌سازد (مانند migrationها) متعلق به کاربر سیستم باشند، نه root.
- **کلید مخفی:** اگر در کاراکترهای کلید مخفی علامت `'` وجود داشته باشد، باید مقدار آن را در `env.` بدون تک‌کوتیشن بنویسید.
