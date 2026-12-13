<div align="center">

# 🎓 University Smart Helpdesk Bot — ربات هوشمند پشتیبانی دانشگاه

**دستیار مستقل پرسش‌وپاسخ و محاسبات اداری برای مؤسسات آموزش عالی**
*Independent salary-information & FAQ assistant for higher-education workflows — Telegram messenger*

[![Python](https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.31-2C5BB4?logo=telegram&logoColor=white)](https://docs.aiogram.dev/)
[![Security](https://img.shields.io/badge/security-scoped%20review-yellow)](security_audit/FINAL_READINESS_REPORT.md)
[![Tests](https://img.shields.io/badge/tests-22%20functions%20listed-blue)](run_tests.py)
[![License](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)
[![Status](https://img.shields.io/badge/status-staging--ready-yellow)](security_audit/FINAL_READINESS_REPORT.md)

</div>

---

## 🇮🇷 فارسی

### معرفی
**University Smart Helpdesk** یک پروژه مستقل و قابل توسعه برای ارائه خدمات پرسش‌وپاسخ و محاسبات اداری در محیط‌های آموزش عالی است که از طریق پیام‌رسان **تلگرام** ارائه می‌شود. این ربات حقوق و مزایای **اعضای غیرهیئت علمی (کارمندان)** و **اعضای هیئت علمی** را بر اساس فرمول مصوب محاسبه می‌کند و به سوالات متداول پاسخ می‌دهد.

> ساخته‌شده با [aiogram 3](https://docs.aiogram.dev/) و سازگار با API تلگرام (`https://api.telegram.org`).

### ✨ امکانات
| امکان | توضیح |
|------|-------|
| 🧮 **محاسبات کارکنان** | جریان محاسباتی قابل پیکربندی با پارامترهای نمونه |
| 🎓 **محاسبه حقوق هیئت علمی** | جریان محاسبه اختصاصی اعضای هیئت علمی |
| 💬 **سوالات متداول (FAQ)** | پاسخ خودکار به پرسش‌های رایج از بانک داده ساختاریافته |
| 📝 **ثبت سوال** | ارسال پرسش به کارشناس با شماره پیگیری |
| ⌨️ **منوی تعاملی** | کیبورد اینلاین با ناوبری ساده و دکمه بازگشت |
| 🛡️ **زیرساخت امن** | رمزنگاری داده، محدودیت نرخ، مخفی‌سازی PII، پشتیبان‌گیری |

### 🚀 راه‌اندازی سریع
```bash
# 1) کلون
git clone https://github.com/kharazmi-mohammadreza/university-telegram-bot.git
cd university-telegram-bot

# 2) محیط مجازی
python -m venv .venv
# ویندوز (PowerShell):
.\.venv\Scripts\Activate.ps1
# ویندوز (Command Prompt):
.venv\Scripts\activate.bat
# لینوکس/مک:
source .venv/bin/activate

# 3) نصب وابستگی‌ها
pip install -r requirements.txt

# 4) تنظیمات محیطی
cp .env.example .env
# فایل .env را ویرایش کن و BOT_TOKEN را قرار بده

# 5) (اختیاری) بارگذاری FAQ
python seed_faq.py

# 6) اجرا
python -m app.main
# یا در ویندوز:
start_bot.bat
```

### ⚙️ تنظیمات محیطی (`.env`)
```env
BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
ADMIN_IDS=                    # شناسه‌های ادمین با کاما جدا شوند (اختیاری)
BOT_API_BASE=https://api.telegram.org   # پیش‌فرض: تلگرام
DB_PATH=data/helpdesk.db
RATE_LIMIT_PER_MINUTE=20
MAX_QUESTION_LENGTH=2000
DATABASE_ENCRYPTION_KEY=      # کلید Fernet برای رمزنگاری دیتابیس
```
> ⚠️ **هرگز فایل `.env` را کامیت نکن.** این فایل در `.gitignore` قرار دارد.

### 🗂 ساختار پروژه
```
university-bot/
├── app/
│   ├── main.py                 # نقطه ورود ربات
│   ├── config.py               # تنظیمات محیطی
│   ├── db/database.py          # لایه دیتابیس SQLite (رمزنگاری Fernet)
│   ├── handlers/               # منو، کارمند، هیئت علمی، FAQ، سوال، ادمین
│   ├── middlewares/            # rate_limit، sqlite_storage
│   ├── services/faq_service.py
│   └── utils/logger.py         # لاگ + PIIRedactionFilter
├── RAG/                        # موتورهای محاسبه + faq_structured.json
├── tests/                      # ۸ فایل تست امنیتی/عملکردی
├── security_audit/             # ۱۳ سند آدیت امنیتی (فاز ۰–۱۷)
├── scripts/backup.py           # پشتیبان‌گیری با پرمیشن ۶۰۰
├── run_tests.py                # اجرای یک‌دستوری همه تست‌ها
├── seed_faq.py · start_bot.bat · requirements.txt · .env.example
```

### 🛡️ امنیت و آدیت (Security Audit)
این مخزن شامل مستندات یک بررسی امنیتی با محدوده مشخص است؛ موارد خارج از محدوده و محدودیت‌های اعتبارسنجی نیز در گزارش ثبت شده‌اند. اسناد در پوشه [`security_audit/`](security_audit/) قرار دارند. **گزارش:** [`SECURITY_REPORT.md`](security_audit/SECURITY_REPORT.md)

- **وضعیت:** ✅ **READY FOR STAGING (open items documented)**
- **تست‌ها:** ۲۲/۲۲ پاس (`python run_tests.py`)
- **Bandit:** ۰ یافته (۱٬۳۵۱ خط کد)
- **OWASP ZAP 2.17.1:** اسکن داینامیک فعال اجرا شد — **۲۱ هشدار، ۰ High/Critical** (هیچ SQLi/CMD/XSS/عبور از احراز هویت)
- **رمزنگاری:** Fernet روی `questions.body` و `feedback.comment` (پیشوند `enc:v1:`)
- **محدودیت‌ها:** Semgrep / pip-audit در محیط لوکال نصب نبودند (Bandit و ZAP اجرا شدند)؛ هندلرهای callback ادمین (SEC-12/13) خارج از scope.

> 📊 **۲۱ هشدار ZAP:** ۳ مورد Medium (هدرهای وب X-Frame-Options/CSP/CSRF — فقط روی هرینس HTTP موقت، ربات تلگرام سرور وب ندارد)، ۵ مورد Low (لو رفتن نسخه در هدر `Server`)، ۱۳ مورد Informational (User-Agent fuzzer + `user_id` در URL). **هیچ آسیب‌پذیری کدی قابل بهره‌برداری یافت نشد.**

| سند | توضیح |
|-----|-------|
| [`SECURITY_REPORT.md`](security_audit/SECURITY_REPORT.md) | **گزارش کامل و یکپارچه امنیتی (این گزارش)** |
| [`MASTER_PLAN.md`](security_audit/MASTER_PLAN.md) | نقشه راه ۱۷ فاز |
| [`FINAL_READINESS_REPORT.md`](security_audit/FINAL_READINESS_REPORT.md) | گزارش آمادگی نهایی |
| [`SECURITY_FINDINGS.md`](security_audit/SECURITY_FINDINGS.md) | یافته‌های فازبه‌فاز (شامل ZAP) |
| [`RISK_REGISTER.md`](security_audit/RISK_REGISTER.md) | ماتریس ریسک |
| [`TEST_REGISTER.md`](security_audit/TEST_REGISTER.md) | ثبت تست‌ها |
| [`CHANGELOG.md`](security_audit/CHANGELOG.md) | تاریخچه تغییرات |
| [`DEPLOYMENT_GUIDE.md`](security_audit/DEPLOYMENT_GUIDE.md) | راهنمای استقرار |
| [`INCIDENT_RUNBOOK.md`](security_audit/INCIDENT_RUNBOOK.md) | رن‌بوک رویداد |
| [`EVIDENCE/`](security_audit/EVIDENCE/) | شواهد ابزارها (Bandit JSON + ZAP HTML/JSON) |

### 🔁 ادامهٔ کار (Checkpoint)
برای ادامهٔ پروژه پس از تغییر مدل یا پایان توکن، فایل [`HANDOFF.md`](HANDOFF.md) را بخوان؛ شامل چک‌پوینت دقیق، نقشه مرحله‌به‌مرحله و اقدامات بعدی (به هر دو زبان) است.

---

## 🇬🇧 English

### Overview
**University Smart Helpdesk** is an intelligent **Telegram** bot for University. It computes salary & benefits for **non-faculty staff** and **faculty members** per the approved formula, and answers common questions.

> Built with [aiogram 3](https://docs.aiogram.dev/), compatible with the Telegram Bot API (`https://api.telegram.org`).

### ✨ Features
| Feature | Description |
|---------|-------------|
| 🧮 **Staff calculations** | Configurable calculation workflow with sample parameters |
| 🎓 **Faculty salary** | Dedicated calculation flow for faculty members |
| 💬 **FAQ** | Auto-answers common questions from structured data |
| 📝 **Submit question** | Send a question to an expert with a tracking ID |
| ⌨️ **Interactive menu** | Inline keyboard with simple navigation & back button |
| 🛡️ **Secure infrastructure** | DB encryption, rate limiting, PII redaction, backups |

### 🚀 Quick Start
```bash
git clone https://github.com/kharazmi-mohammadreza/university-telegram-bot.git
cd university-telegram-bot
python -m venv .venv
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Windows (Command Prompt):
.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                                # set BOT_TOKEN
python seed_faq.py                                  # optional
python -m app.main                                  # or start_bot.bat
```

### ⚙️ Environment (`.env`)
```env
BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN
ADMIN_IDS=
BOT_API_BASE=https://api.telegram.org
DB_PATH=data/helpdesk.db
RATE_LIMIT_PER_MINUTE=20
MAX_QUESTION_LENGTH=2000
DATABASE_ENCRYPTION_KEY=
```
> ⚠️ **Never commit `.env`.** It is listed in `.gitignore`.

### 🛡️ Security Audit (Phases 0–17)
This repository includes documentation of a scoped security review. Out-of-scope components and validation limitations are disclosed in [`security_audit/`](security_audit/). **Report:** [`SECURITY_REPORT.md`](security_audit/SECURITY_REPORT.md)
- **Status:** ✅ **READY FOR STAGING (open items documented)**
- **Tests:** 22 test functions are present in the repository; the latest run result should be verified with `python run_tests.py` before relying on a passing claim.
- **Bandit:** 0 findings (1,351 LOC scanned)
- **OWASP ZAP 2.17.1:** active dynamic scan executed — **21 alerts, 0 High/Critical** (no SQLi/CMD/XSS/auth bypass)
- **Encryption:** Fernet on `questions.body` & `feedback.comment` (`enc:v1:` prefix)
- **Local limitations:** Semgrep / pip-audit were not installed (Bandit & ZAP were executed); admin callback handlers (SEC-12/13) out of scope.

> 📊 **21 ZAP alerts:** 3 Medium (web headers X-Frame-Options/CSP/CSRF — only on the synthetic HTTP harness; the Telegram bot has no web server), 5 Low (version leak in `Server` header), 13 Informational (User-Agent fuzzer + `user_id` in URL). **No exploitable code vulnerability was found.**

See [`SECURITY_REPORT.md`](security_audit/SECURITY_REPORT.md), [`FINAL_READINESS_REPORT.md`](security_audit/FINAL_READINESS_REPORT.md) and [`HANDOFF.md`](HANDOFF.md) for the full state & continuation plan.

---

## 🧮 Salary Calculation / محاسبه حقوق
The configurable calculation engine uses figures and parameters drawn from publicly issued government laws, resolutions, and circulars. Each value should be traceable to its source, effective date, and scope, and checked against the latest applicable official publication before operational use.

موتور محاسباتی قابل پیکربندی پروژه از ارقام و پارامترهای مندرج در قوانین، تصویب‌نامه‌ها و بخشنامه‌های عمومیِ منتشرشده از سوی مراجع دولتی استفاده می‌کند. برای هر مقدار باید مرجع، تاریخ اجرا و دامنه شمول مشخص باشد و پیش از استفاده عملی با آخرین ابلاغیه‌های معتبر تطبیق داده شود.

## ⚠️ Disclaimer / سلب مسئولیت
خروجی محاسبات بر اساس داده‌ها و مقررات عمومیِ درج‌شده در نسخه مورد استفاده است و ممکن است به‌دلیل تفاوت شرایط فردی، تغییر مقررات یا ابلاغیه‌های جدید با حکم نهایی متفاوت باشد. مرجع نهایی، آخرین مقررات لازم‌الاجرا و مرجع اداری/مالی ذی‌صلاح است.
*Results depend on the public rules and parameter version in use. Individual circumstances and later amendments may change the result; consult the applicable authority for a definitive determination.*


## Project Independence / استقلال پروژه

**English:** An independent higher-education helpdesk project developed under **XWORAZMI**. It is not affiliated with, sponsored by, or officially endorsed by any specific university.

**فارسی:** یک پروژه مستقل میز خدمت و دستیار هوشمند برای محیط‌های آموزش عالی، توسعه‌یافته تحت برند **XWORAZMI**؛ بدون وابستگی، حمایت یا تأیید رسمی از سوی دانشگاه مشخص.

## 📄 License
Distributed under the **MIT** License — see [`LICENSE`](LICENSE).

<div align="center">

**Made with 🛡️ — Security-audited · Test-verified · Staging-ready**

</div>


---

<p align="center">
  <sub>Built by <b>Mohammadreza Kharazmi</b> — <a href="https://github.com/kharazmi-mohammadreza">XWORAZMI</a> · AI-Assisted Software Development · Python · AI Systems · Security Learning</sub>
</p>
