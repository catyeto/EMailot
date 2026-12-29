# EMailot English Quick Start

## 1. Requirements

- Windows 10/11
- Chrome or Microsoft Edge
- Python 3.10+ when running from source

## 2. Start EMailot

### Portable Windows release

1. Extract the complete ZIP.
2. Run `双击启动_邮点多.bat`.
3. Open `http://127.0.0.1:3789` if the browser does not open automatically.
4. Close the launcher window to stop the local service.

For a silent launcher, run `无黑框启动_邮点多.vbs`.

For Qichacha or Aiqicha:

1. Choose `纯净登录` beside the target site.
2. Log in through the native Chrome or Edge window.
3. Close the login window to save the browser profile.
4. Start the crawl again.

### Run from source

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python bridge_server.py
```

Install Playwright when browser automation is required:

```bat
python -m pip install playwright
python -m playwright install chromium
```

## 3. Compose Email

1. Open **Write Workspace**.
2. Import or paste the recipient table.
3. Enter subject and HTML body.
4. Switch between visual and source mode.
5. Run format validation.
6. Send a test message.
7. Review delivery before batch sending.

## 4. Research Companies

1. Import a company list or enter target companies.
2. Select strict deduplication, verification, cleanup or expansion mode.
3. Configure the LLM API and model.
4. Log in to target sites before enabling browser tools.
5. Verify websites, emails and phone numbers.
6. Export Excel or CSV.

## 5. Build Packages

```bat
build_all_in_one.bat
```

| Mode | Output |
|---|---|
| 1 | Portable package with Python, dependencies and Playwright |
| 2 | Portable package with bundled offline Chromium |
| 3 | One-file YouDianDuo.exe |

## 6. Responsible Use

- Start with test recipients.
- Never commit API keys or email passwords.
- Confirm consent, unsubscribe procedures and applicable regulations before sending at scale.
- Do not use EMailot for spam, phishing, fraud or unauthorized data collection.
