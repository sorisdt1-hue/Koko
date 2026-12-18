# 📦 알 도둑: 레어 펫 타이쿤 — Android 출시 가이드

이 폴더는 `알 도둑: 레어 펫 타이쿤` 웹 게임을 **Capacitor 8 Android 앱**으로 감싸
**Google Play 출시 + AdMob 5분/15초 전면광고 + 1,500원 광고 제거 패스(IAP `remove_ads_1500`)** 를
붙일 수 있도록 구성한 출시용 프로젝트 패키지입니다.

---

## 1. 패키지 구성

```text
steal-an-egg-android/
├─ package.json              Capacitor 8 + AdMob + 인앱결제 의존성
├─ capacitor.config.json     appId: com.seungju.stealanegg · appName: 알 도둑: 레어 펫 타이쿤 · webDir: www
├─ www/
│  └─ index.html             출시용 게임 (RELEASE_CONFIG · 광고 타이머 · 광고 제거 패스 포함)
├─ server/
│  ├─ app.py                 거래소 백엔드 (Flask + SQLite + 수동 CORS 헤더)
│  ├─ requirements.txt       Flask · gunicorn
│  ├─ Procfile               Render/Railway/Heroku 형식 시작 명령
│  └─ Dockerfile             Fly.io 등 컨테이너 배포용
├─ .github/
│  └─ workflows/
│     └─ android-build.yml   GitHub Actions 자동 빌드 (APK + AAB → Artifact)
├─ .gitignore
└─ README_출시가이드.md       ← 이 문서
```

> `android/` 폴더는 포함되어 있지 않습니다. PC에서 `npx cap add android` 로 생성하거나, GitHub에 코드를 올리면 **GitHub Actions가 클라우드에서 자동 생성**합니다. (빌드 산출물·키스토어는 용량/보안상 패키지에 넣지 않았습니다.)

### 이 패키지에 미리 구현되어 있는 것

| 항목 | 구현 내용 |
| --- | --- |
| 설정 블록 `RELEASE_CONFIG` | `www/index.html` 상단 `<script>` 의 `RELEASE_CONFIG` 하나만 수정하면 됩니다. (`ADMOB_INTERSTITIAL_ID`, `IAP_REMOVE_ADS_ID`, `API_BASE`) |
| 전면광고 규칙 | 앱이 **포그라운드 + 모달이 닫힌 상태**에서 플레이 시간을 누적해 **300초(5분)마다 1회** 전면광고 대기(`adsDue`)를 적립합니다. 대기 중이면 **안전 시점**(부화 결과 확인 직후, 탭 전환 직후, 약탈/기지 방어 결과 직후, 모달 닫힘 직후)에만 `AdMob.prepareInterstitial` → `AdMob.showInterstitial` 을 호출합니다. 모달·약탈 중·결제 직후 10초 이내·최소 간격 150초 이내에는 띄우지 않습니다. |
| 광고 제거 패스 | 업그레이드 탭 최상단 배너의 **[🚫 광고 제거 패스 · ₩1,500]** 버튼과 **[구매 복원]** 버튼. 네이티브 Capacitor 앱에서는 `CdvPurchase.store`(cordova-plugin-purchase)로 실제 결제/복원, 일반 브라우저 미리보기에서는 안내 토스트만 표시합니다. 보유 시 광고 요청 자체를 하지 않고 영구 스킵합니다. |
| 상태 배지 | 모든 탭 상단의 슬림 바에 `🎬 다음 광고까지 04:32` 남은 타이머 / `광고 준비 완료` / `✅ 광고 제거 패스 적용 중` 을 표시합니다. |
| 거래소 연동 | `RELEASE_CONFIG.API_BASE` 가 있으면 `https://<도메인>/api/...` 로 호출하고, 기기별 고정 `X-User` 식별자를 자동 생성해 보냅니다. `API_BASE` 가 비어 있으면 기존처럼 상대 경로 `api/...` 로 호출합니다. |
| 서버 CORS | `server/app.py` 에서 `OPTIONS` 204 + `Access-Control-Allow-Origin` / `Allow-Headers: Content-Type, X-User` 를 자동 처리합니다. |
| GitHub Actions 자동 빌드 | `.github/workflows/android-build.yml` — `main` push 또는 수동 실행(Run workflow) 시 클라우드에서 APK/AAB를 빌드해 Artifact `steal-an-egg-android-builds` 로 업로드합니다. (7장 참고) |

### 의존성 버전 (2026-12-18 npm 최신 기준)

- `@capacitor/core`, `@capacitor/cli`, `@capacitor/android`: `^8.7.1` (Node.js **22 이상** 필요)
- `@capacitor-community/admob`: `^8.5.1` (Google Mobile Ads SDK 25.4.x, Android API 24+)
- `cordova-plugin-purchase`: `^13.20.1` (Google Play Billing 9.0.0, `CdvPurchase.store` 전역 API)

---

## 2. 준비물

- **PC**: Windows / macOS / Linux (Android Studio 권장)
- **Node.js 22 LTS 이상** + npm
- **JDK 21** (Android Studio 내장 JDK 사용 가능)
- **Android Studio 최신 안정판** (AGP 8.13 / Android SDK 36 지원 버전) + Android SDK Platform 36
- **Google 계정** (AdMob · Google Play Console 공용 가능)
- **신용/체크카드**: Google Play Console 개발자 등록비 **$25 (1회성)**
- **본인 명의 한국 은행 계좌** (정산 등록용. 예: 신한은행, 국민은행, 카카오뱅크 등)
- 테스트용 **Android 휴대폰** (USB 디버깅) 또는 **Android Studio 에뮬레이터** (Google Play 포함)
- **PC 없이 빌드하려는 경우(선택)**: GitHub 계정만 있으면 **폰 브라우저만으로** 클라우드 빌드가 가능합니다. (7장 "PC 없이 폰으로 GitHub Actions 자동 빌드하기" 참고)

---

## 3. 빠른 동작 확인 (브라우저 미리보기)

PC 브라우저에서 `www/index.html` 을 열면 앱을 설치하지 않고도 UI를 확인할 수 있습니다.

- 모든 탭 상단: `🎬 다음 광고까지 05:00` 배지
- 업그레이드 탭 최상단: **광고 제거 패스 · ₩1,500** 배너 + **구매 복원** 버튼
- 배너의 구매/복원 버튼을 누르면 "일반 브라우저 미리보기에서는 결제할 수 없어요…" 안내 토스트가 나옵니다. (실제 결제는 Capacitor Android 앱에서만 동작)
- 5분을 기다리거나, 테스트 빌드에서 `RELEASE_CONFIG.AD_INTERVAL_SEC` 를 잠시 30초로 바꿔 안전 시점에 안내 토스트가 뜨는지 확인할 수 있습니다. **출시 전에는 반드시 300으로 되돌리세요.**

---

## 4. ① AdMob 계정 생성 & 광고 ID 발급 → `RELEASE_CONFIG` 교체

### 4-1. AdMob 계정과 앱 만들기

1. <https://admob.google.com> 접속 → Google 계정으로 로그인 → **계정 만들기** (국가: 대한민국, 통화: KRW 또는 USD — 보고서 통화가 되므로 일관되게 유지)
2. 왼쪽 **앱(App) → 앱 추가**
   - 플랫폼: **Android**
   - 앱을 매장에 등록하셨습니까?: 아직 출시 전이므로 **아니요** (출시 후 Google Play 앱과 연결)
   - 앱 이름: `알 도둑: 레어 펫 타이쿤`
3. 앱을 만든 뒤 **앱 ID**(`ca-app-pub-################~##########`, `~` 포함)를 메모합니다.
4. 왼쪽 **앱 → 앱 선택 → 광고 단위 → 광고 단위 추가**
   - 형식: **전면광고(Interstitial)**
   - 이름: 예) `전면광고_5분` (또는 `interstitial_300s`)
   - 광고 단위 ID(`ca-app-pub-################/##########`, `/` 포함)를 복사합니다.

### 4-2. `www/index.html` 의 `RELEASE_CONFIG` 수정

`www/index.html` 상단의 `<script>` 안 `RELEASE_CONFIG` 만 수정합니다.

```js
var RELEASE_CONFIG = {
  // [AdMob] Android 전면광고 단위 ID — 아래 기본값은 Google 공식 "테스트" ID 입니다.
  //  ↓ 출시 전 본인 AdMob 전면광고 단위 ID로 교체
  ADMOB_INTERSTITIAL_ID: 'ca-app-pub-3940256099942544/1033173712',

  // [IAP] Google Play Console > 일회성 상품 ID (값을 바꾸지 말고 그대로 등록)
  IAP_REMOVE_ADS_ID: 'remove_ads_1500',

  // [API] 거래소 백엔드 배포 주소 (5장 참고). 예: 'https://steal-an-egg.onrender.com'
  API_BASE: '',

  // [내부 규칙] 그대로 두세요
  AD_INTERVAL_SEC: 300,
  AD_MIN_GAP_SEC: 150,
  AD_MIN_DURATION_SEC: 15
};
```

- 기본값 `ca-app-pub-3940256099942544/1033173712` 는 Google이 공개한 **Android 전면광고 테스트 ID** 입니다. 항상 테스트 광고만 나오므로 개발/검증에는 이 값을 그대로 쓰면 됩니다.
- 출시 빌드에서는 위 ID를 **본인 전면광고 단위 ID**로 바꾸고, `isTesting: false`(기본값, 코드에 이미 `false` 고정)로 두면 실제 광고가 나옵니다.

### 4-3. AdMob 앱 ID를 Android 프로젝트에 넣기 (`npx cap add android` 후)

AdMob **앱 ID**(`~` 포함)는 `www/index.html` 이 아니라 Android 네이티브 설정에 넣습니다.
`npx cap add android` 로 `android/` 를 만든 뒤 아래 2가지를 추가하세요. (6장 참고)

`android/app/src/main/res/values/strings.xml` 에 추가:

```xml
<string name="admob_app_id">ca-app-pub-################~##########</string>
```

`android/app/src/main/AndroidManifest.xml` 의 `<application ...>` 안에 추가:

```xml
<meta-data
    android:name="com.google.android.gms.ads.APPLICATION_ID"
    android:value="@string/admob_app_id" />
```

> ⚠️ 개발 중에는 Google 공식 Android 테스트 앱 ID `ca-app-pub-3940256099942544~3347511713` 를 넣으면 됩니다. **출시 전 반드시 본인 앱 ID로 교체하세요.** 앱 ID가 없거나 잘못되면 앱 실행 시 AdMob SDK가 초기화되지 않습니다.
>
> 💡 **GitHub Actions 자동 빌드(7장)를 쓰면 이 작업은 자동으로 처리됩니다.** 워크플로우가 빌드 중에 `admob_app_id` 로 `ca-app-pub-9354496287376511~4053747187` 을 주입하고 `AndroidManifest.xml` 메타데이터도 추가합니다.

### 4-4. AdMob 동의(UMP) · app-ads.txt · 테스트 기기

- **UMP 동의**: AdMob → **개인정보 보호 및 메시지(Privacy & messaging)** → **GDPR 메시지** (EEA/UK 대상) 와 **미국 주(州) 메시지**를 만들어 게시합니다. 앱 코드가 시작 시 `requestConsentInfo()` → 필요 시 `showConsentForm()` → `initialize()` → `prepareInterstitial()` 순서로 자동 처리합니다.
- **app-ads.txt**: AdMob → **앱 → app-ads.txt** 에서 게시자 ID(`pub-...`)가 적힌 파일을 복사해 개발자 웹사이트(스토어에 등록할 웹사이트 도메인) 루트에 `https://<도메인>/app-ads.txt` 로 게시합니다.
- **테스트 기기 등록**: 실기기에서 실제 광고(ID를 본인 것으로 바꾼 상태)를 안전하게 테스트하려면 AdMob → **앱 → 설정 → 테스트 기기** 에 기기를 추가하고, 앱 시작 시 `AdMob.initialize({ testingDevices: ['기기ID'], initializeForTesting: true })` 로 초기화하세요. 현재 코드는 `initializeForTesting: false` 로 호출합니다. (테스트 ID를 쓰는 동안에는 필요 없음)
- **절대 하지 말 것**: 실제 광고를 본인이 반복 클릭/설치하면 **무효 트래픽 정책 위반**으로 계정이 정지될 수 있습니다. 테스트는 항상 Google 테스트 ID 또는 테스트 기기로만 하세요.

### 4-5. AdMob 정산

1. AdMob → **결제(Payments)** → **결제 정보 확인**: 이름·주소 확인 후 우편으로 **PIN** 을 받아 입력하면 수취인 인증 완료 (**$10** 이상 시 인증 절차가 시작됩니다).
2. **지급 기준**: AdMob 잔액이 지급 기준액(계정 보고 통화 기준, 일반적으로 **$100**)을 넘으면 **매월 21일경** 등록한 은행 계좌로 지급됩니다.
3. **지급 계좌 추가**: **결제 → 지급 설정** 에서 **본인 명의 한국 은행 계좌**(예: 신한은행)의 계좌번호·예금주·SWIFT 코드를 등록합니다.

---

## 5. ② 거래소 백엔드 배포(Render / Railway / Fly.io) → `API_BASE` 입력

`server/app.py` 는 Flask + SQLite 단일 파일 백엔드입니다. `market.db` 는 `DATA_DIR` 폴더에 생성됩니다.

### 5-1. 먼저 로컬에서 테스트 (선택)

```bash
cd server
python3 -m venv .venv
# Windows: .venv\Scripts\activate   /  macOS·Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
# 다른 터미널에서:
curl http://127.0.0.1:5000/api/health
curl http://127.0.0.1:5000/api/market
```

- `GET /api/health` → `{"ok":true,"service":"steal-an-egg-market","time":...}`
- `GET /` → API 안내 JSON
- `DATA_DIR` 환경변수로 DB 폴더를 바꿀 수 있습니다. (기본: `app.py` 가 있는 폴더)
- `CORS_ORIGINS` 기본값은 `*` 입니다. 특정 웹 도메인만 허용하려면 `CORS_ORIGINS=https://example.com,https://www.example.com` 처럼 지정하세요.

### 5-2. Render 배포 (가장 간단)

1. 코드가 있는 GitHub 저장소를 Render에 연결합니다.
2. **New + → Web Service** → 저장소 선택
3. 설정
   - **Root Directory**: `server`
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60`
4. **Environment Variables**: `DATA_DIR=/data` (아래 디스크 마운트 경로와 일치)
5. **Advanced → Add Disk**: Mount Path `/data`, Size 1 GB 이상 (SQLite 파일 보존용. 무료 플랜은 영구 디스크가 없어 재배포 시 데이터가 사라질 수 있습니다.)
6. 배포 완료 후 표시되는 HTTPS 주소(예: `https://steal-an-egg-market.onrender.com`)를 복사 → `RELEASE_CONFIG.API_BASE` 에 입력합니다. (끝에 `/` 없이)
7. 확인: 브라우저/터미널에서 `https://<주소>/api/health` 가 `ok:true` 인지 확인합니다. 무료 인스턴스는 일정 시간 요청이 없으면 잠들었다가 첫 요청 시 30~60초 걸릴 수 있습니다.

### 5-3. Railway 배포

1. Railway → **New Project → Deploy from GitHub repo** → 저장소 선택
2. 서비스 **Settings**:
   - **Root Directory**: `server`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60` (또는 `Procfile` 자동 감지)
3. **Variables**: `DATA_DIR=/data`
4. **Volumes → Add Volume**: Mount path `/data` (SQLite 영구 보존)
5. **Settings → Networking → Generate Domain** 로 HTTPS 주소를 받아 `API_BASE` 에 입력합니다.

### 5-4. Fly.io 배포 (Dockerfile 사용)

```bash
# flyctl 설치 후, server 폴더에서:
cd server
fly launch                       # Dockerfile 자동 감지, 앱 이름/지역(예: nrt 도쿄) 선택
fly volumes create egg_data --size 1
```

`fly.toml` 에 아래를 확인/추가합니다.

```toml
[env]
  DATA_DIR = "/data"

[mounts]
  source = "egg_data"
  destination = "/data"
```

```bash
fly deploy
curl https://<앱이름>.fly.dev/api/health
```

### 5-5. `API_BASE` 입력 및 확인

`www/index.html` 의 `RELEASE_CONFIG.API_BASE` 에 배포한 HTTPS 주소를 입력합니다. (예: `'https://steal-an-egg-market.onrender.com'`)

- 반드시 **HTTPS** 주소여야 합니다. (Android 9+ 기본 정책상 HTTP는 차단됩니다.)
- 서버 확인: `curl https://<주소>/api/market` → `{"ok":true,"listings":[...],...}`
- 앱의 거래소 탭을 열면 매물이 보이고, 판매 등록/구매/취소/대금 수령이 동작합니다. (앱이 보내는 `X-User` 헤더로 기기를 구분합니다.)
- 참고: 현재 `X-User` 는 앱이 만든 기기 식별자(로그인 아님)이므로, 공개 서비스 규모가 커지면 계정·영수증 검증·서버 권위형 저장으로 보강하는 것이 좋습니다. 서버가 꺼져 있어도 게임의 나머지 기능은 오프라인으로 계속 동작합니다.

---

## 6. ③ Capacitor Android 빌드 → 서명된 AAB 만들기

### 6-1. 프로젝트 설치 및 Android 플랫폼 추가

```bash
cd steal-an-egg-android
npm install
npx cap add android
```

> `npx cap add android` 는 `android/` 폴더를 새로 만듭니다. 이때 `www/index.html` 과 `capacitor.config.json` 이 반영됩니다.

### 6-2. AdMob 앱 ID 설정 (필수)

`android/app/src/main/res/values/strings.xml` 에 추가:

```xml
<string name="admob_app_id">ca-app-pub-################~##########</string>
```

`android/app/src/main/AndroidManifest.xml` 의 `<application ...>` 안에 추가:

```xml
<meta-data
    android:name="com.google.android.gms.ads.APPLICATION_ID"
    android:value="@string/admob_app_id" />
```

- 같은 매니페스트에 `<uses-permission android:name="android.permission.INTERNET" />` 가 있는지 확인합니다. (Capacitor 템플릿에 기본 포함)
- `cordova-plugin-purchase` 의 `com.android.vending.BILLING` 권한은 `npx cap sync android` 시 병합됩니다.
- 💡 **GitHub Actions 자동 빌드(7장)를 쓰면 이 단계도 자동입니다.** 워크플로우가 `ca-app-pub-9354496287376511~4053747187` 를 `strings.xml` 에 주입하고 `AndroidManifest.xml` 에 메타데이터를 추가합니다. (PC에서 직접 빌드할 때만 위 설정을 수동으로 넣으세요.)

### 6-3. 웹 자산·플러그인 동기화

```bash
npx cap sync android
```

동기화 로그에서 아래가 보여야 정상입니다.

- `Found 1 Capacitor plugin for android`: `@capacitor-community/admob`
- `Found 1 Cordova plugin for android`: `cordova-plugin-purchase`
- `www/cordova.js`, `www/cordova_plugins.js`, `www/plugins/cordova-plugin-purchase/www/store.js` 가 생성됩니다. (이 파일들은 sync 시 자동 생성되므로 zip에는 포함하지 않았습니다.)

> `www/index.html` 이나 `RELEASE_CONFIG` 를 수정한 뒤에는 항상 `npx cap sync android` (또는 `npx cap copy android`)를 다시 실행하고 Android Studio에서 빌드/실행하세요.

### 6-4. Android Studio에서 열기 · 앱 정보/아이콘 설정

```bash
npx cap open android
```

Android Studio에서:

1. **앱 이름**: `android/app/src/main/res/values/strings.xml` 의 `app_name` (기본값 `알 도둑: 레어 펫 타이쿤`). 스토어 표시명은 30자 이내 권장.
2. **앱 ID**: `android/app/build.gradle` 의 `applicationId "com.seungju.stealanegg"` (출시 후 변경 불가)
3. **버전**: `versionCode 1`, `versionName "1.0.0"` — 업데이트할 때마다 `versionCode` 를 반드시 올립니다.
4. **최소/대상 SDK**: Capacitor 8 템플릿 기본값(minSdk 24, targetSdk 36)을 유지합니다. (AdMob 플러그인 8.5.1 요구: Android API 24+)
5. **아이콘·스플래시**: Android Studio → **New → Image Asset** 로 512×512 PNG 아이콘과 적응형 아이콘을 만듭니다. `@capacitor/assets` 를 쓰려면 `resources/icon.png`(1024×1024), `resources/splash.png`(2732×2732)를 둔 뒤 `npx @capacitor/assets generate --android` 를 실행합니다.
6. **실행 확인**: 에뮬레이터(Google Play 포함 이미지) 또는 USB 디버깅을 켠 실기기에서 ▶ Run. 앱 시작 시 상단에 `🎬 다음 광고까지 05:00` 배지가 보여야 합니다.

### 6-5. 서명 키(키스토어) 만들기 — 반드시 안전하게 보관

Android Studio에서:

1. **Build → Generate Signed Bundle / APK…** → **Android App Bundle** 선택 → **Next**
2. **Create new…** 로 키스토어 생성
   - Key store path: 예) `C:\keys\steal-an-egg-release.jks` (프로젝트 폴더 밖 권장)
   - Password / Key alias / Key password 를 정하고 **별도 비밀번호 관리자에 백업**
3. **Next** → Build Variant: **release** → **Finish**
4. 생성된 파일: `android/app/build/outputs/bundle/release/app-release.aab` (또는 Android Studio가 표시한 경로)

> ⚠️ 키스토어 파일과 비밀번호를 잃어버리면 같은 앱의 새 버전을 올릴 수 없습니다. Google Play 앱 서명(App Signing)을 사용하더라도 업로드 키는 필요합니다. **2곳 이상 백업**하고 zip/저장소에는 절대 커밋하지 마세요.

CLI로 빌드하려면 서명 설정를 `android/app/build.gradle` 에 추가한 뒤:

```bash
cd android
./gradlew bundleRelease      # Windows: gradlew.bat bundleRelease
```

> 💡 **GitHub Actions 자동 빌드(7장)에서는** GitHub Secrets 에 키스토어 값 4개를 등록하기만 하면 워크플로우가 `build.gradle` 서명 설정을 자동으로 주입해 서명된 AAB를 만들어 줍니다. PC에서 직접 서명 설정을 추가할 필요가 없습니다.

### 6-6. 테스트 빌드에서 광고·결제 확인 (출시 전 필수)

1. **전면광고**: 기본 `RELEASE_CONFIG.ADMOB_INTERSTITIAL_ID` 는 Google 테스트 ID이므로, 앱 실행 후 5분(300초) 이상 플레이하고 부화 결과 확인/탭 전환/약탈 결과 같은 안전 시점에 테스트 전면광고가 뜨는지 확인합니다.
   - 빨리 확인하려면 테스트 빌드에서만 `RELEASE_CONFIG.AD_INTERVAL_SEC` 를 30 정도로 낮췄가, 확인 후 **반드시 300으로 되돌리고 `npx cap sync android`** 하세요.
   - 모달이 열려 있거나 약탈 버튼을 누르는 중에는 뜨지 않아야 정상입니다.
2. **결제(테스트)**: Google Play Console **설정 → 라이선스 테스트(License testing)** 에 테스터 Google 계정을 추가하고, 내부 테스트 트랙에 빌드를 올린 뒤, 그 계정으로 앱을 설치해 **[🚫 광고 제거 패스 · ₩1,500]** 을 눌러 테스트 결제(실제 청구 없음)를 진행합니다. 결제 후 배지가 `✅ 광고 제거 패스 적용 중` 으로 바뀌고 광고가 더 이상 나오지 않는지 확인합니다.
3. **구매 복원**: 앱 데이터 삭제/재설치 후 **[구매 복원]** 을 눌러 광고 제거가 복원되는지 확인합니다.
4. **일반 브라우저 미리보기**에서는 결제/복원 버튼이 안내 토스트만 띄우는지 확인합니다.

---

## 7. 📱 PC 없이 폰으로 GitHub Actions 자동 빌드하기

PC에 Android Studio를 설치하지 않아도, GitHub에 코드를 올리면 **GitHub Actions 클라우드 서버**가 대신 APK(테스트 설치용)와 AAB(Play Console 업로드용)를 만들어 줍니다. 패키지에 포함된 `.github/workflows/android-build.yml` 워크플로우가 이 역할을 합니다.

### 7-1. 워크플로우가 하는 일

`main` 브랜치에 push 하거나 Actions 탭에서 **[Run workflow]** 를 누르면 `ubuntu-latest` 클라우드 머신에서 아래 순서로 자동 실행됩니다.

| 단계 | 내용 |
| --- | --- |
| 1 | 저장소 코드 체크아웃, Node.js **22**, Java **21**(Temurin), Android SDK(**API 36** / Build-Tools 36.0.0) 설치 |
| 2 | `npm install` |
| 3 | `android/` 폴더가 없으면 `npx cap add android` 로 생성 → `npx cap sync android` |
| 4 | `strings.xml` 에 `<string name="admob_app_id">ca-app-pub-9354496287376511~4053747187</string>` 자동 주입, `AndroidManifest.xml` `<application>` 안에 `com.google.android.gms.ads.APPLICATION_ID` 메타데이터 자동 추가 (이미 있으면 건너뜀) |
| 5 | `./gradlew assembleDebug` → 폰에 바로 설치해 테스트할 수 있는 **`app-debug.apk`** 생성 |
| 6 | `./gradlew bundleRelease` → **`.aab`** 생성 (키스토어 시크릿 4개가 모두 있으면 서명된 `app-release.aab`, 없으면 비서명 `app-release-unsigned.aab`) |
| 7 | APK와 AAB를 **Artifact `steal-an-egg-android-builds`** 로 업로드 (폰 브라우저에서 다운로드 가능, 30일 보관) |

> ⚠️ 비서명 AAB는 Play Console에 업로드할 수 없습니다. Play Console 업로드용으로는 7-4의 서명 키스토어 시크릿을 등록하세요.

### 7-2. ① GitHub에 저장소 만들고 코드 올리기

1. 폰 브라우저에서 <https://github.com> → 로그인 → 오른쪽 위 **+ → New repository**
   - Repository name: 예) `steal-an-egg-android`
   - **Private** 선택 (코드를 공개하고 싶지 않으면 Private 권장)
   - **Create a repository**
2. `steal-an-egg-android-release.zip` 을 폰에 내려받아 **압축을 풉니다.**
3. 만든 저장소 페이지에서 **Add file → Upload files** 로 압축을 푼 `steal-an-egg-android/` **안의 내용물**을 올립니다.
   - **꼭 포함해야 할 파일**: `package.json`, `capacitor.config.json`, `README_출시가이드.md`, `.gitignore`, `www/index.html`, `server/` 폴더(4개 파일), 그리고 **`.github/workflows/android-build.yml`**
   - ⚠️ `.github` 폴더는 이름이 점(.)으로 시작하는 숨김 폴더라 PC 파일 탐색기에서 안 보일 수 있습니다. 위 경로 그대로 유지해야 GitHub이 워크플로우를 인식합니다.
   - 폰 브라우저에서는 폴더째 끌어다 놓는 업로드가 안 되므로, 폴더 구조를 유지하려면 아래 중 편한 방법을 쓰세요.
     - **(A) GitHub 웹 편집기로 경로 지정해 만들기**: 저장소 → **Add file → Create new file** → 파일 이름 칸에 `www/index.html` 처럼 **`/` 를 포함한 경로**를 입력하면 폴더가 자동으로 만들어집니다. 파일 내용은 zip 안의 해당 파일을 열어 복사·붙여넣기.
     - **(B) 휴대폰 Termux (선택)**:
       ```bash
       pkg install -y git
       git clone https://github.com/<내아이디>/steal-an-egg-android.git
       cd steal-an-egg-android
       unzip -o ~/storage/downloads/steal-an-egg-android-release.zip -d /tmp/egg
       cp -r /tmp/egg/steal-an-egg-android/. .
       git add -A && git commit -m "Initial release project + GitHub Actions build" && git push
       ```
     - **(C) GitHub Codespaces (폰 브라우저로 가능)**: 저장소 → **Code → Codespaces → Create codespace on main** → 브라우저 VS Code에서 파일 업로드 후 터미널에서 압축 해제 → Source Control 탭에서 Commit & Push.
   - 업로드 후 저장소 첫 화면에 `.github/workflows/android-build.yml` 이 보이면 성공입니다.

> 💡 휴대폰 브라우저에서 `github.com` 을 **데스크톱 사이트로 보기** 로 바꾸면 [Add file] 등 UI가 더 편합니다.

### 7-3. ② Actions 탭에서 빌드 실행 → Artifact 다운로드

1. 저장소 상단 **Actions** 탭 → 왼쪽 목록에서 **Android Build (APK + AAB)** 선택
2. **Run workflow** 버튼 → Branch: `main` → 초록색 **Run workflow** 누르기 (또는 `main` 에 push 하면 자동 실행)
3. 몇 분(첫 실행은 Gradle 의존성 다운로드로 약 5~10분) 기다리면 실행 항목에 초록 체크가 붙습니다.
4. 실행 결과를 눌러 아래 **Artifacts** 섹션으로 스크롤 → **`steal-an-egg-android-builds`** 를 눌러 다운로드합니다. (GitHub 로그인 상태에서 폰 브라우저로 바로 받아집니다. zip 파일로 받아지면 폰의 파일 앱에서 압축을 풀면 안에 `.apk`/`.aab` 가 들어 있습니다.)
   - `android/app/build/outputs/apk/debug/app-debug.apk` → 폰에 바로 설치해 테스트 (출처를 알 수 없는 앱 설치 허용 필요)
   - `android/app/build/outputs/bundle/release/app-release.aab`(서명 완료) 또는 `app-release-unsigned.aab`(서명 없음) → Play Console 업로드용
5. 빌드 로그는 실행 항목 → **Build APK & AAB** 잡을 눌러 단계별로 볼 수 있습니다. 실패하면 어느 단계에서 멈췄는지 확인하세요.

> ⚠️ Artifact는 기본 **30일** 보관 후 삭제됩니다. 필요하면 그 전에 폰이나 Google Drive에 저장하세요.
> ⚠️ `app-debug.apk` 는 테스트용(디버그 서명)이라 Play Console 에는 **업로드하지 마세요.** 스토어 업로드는 반드시 release `.aab` 를 사용합니다.
> 참고: `www/index.html` 을 수정한 뒤 새 빌드를 하려면 변경 내용을 저장소에 push 하거나 GitHub 웹에서 파일을 다시 업로드한 뒤 Actions → Run workflow 를 실행하면 됩니다.

### 7-4. ③ 서명된 AAB용 키스토어 GitHub Secrets 등록

비서명 AAB로도 빌드는 되지만 **Play Console 에는 서명된 AAB만 업로드**할 수 있습니다.

**키스토어가 아직 없다면**: PC의 Android Studio(6-5)에서 만들거나, JDK가 있는 환경(PC 또는 Termux 등)에서 아래 명령으로 만들 수 있습니다. 이미 키스토어(`.jks`)가 있으면 이 단계는 건너뜁니다.

```bash
keytool -genkeypair -v -keystore steal-an-egg-release.jks -alias stealanegg -keyalg RSA -keysize 2048 -validity 10000
```

> 💡 키스토어는 본인만 보관하는 비밀입니다. **저장소에 올리지 말고** GitHub Secrets 에만 등록하세요. 잃어버리면 같은 앱의 새 버전을 올릴 수 없으니 비밀번호와 함께 2곳 이상 백업하세요.

1. **키스토어 파일을 base64 문자열로 바꾸기**
   - PC(터미널): `base64 -w 0 steal-an-egg-release.jks > keystore.txt` (macOS: `base64 -i steal-an-egg-release.jks -o keystore.txt`) → 텍스트를 복사
   - Termux(안드로이드 폰): `base64 -w 0 /sdcard/Download/steal-an-egg-release.jks > keystore.txt` → 텍스트를 복사
   - 또는 온라인 base64 변환기는 **키스토어를 남에게 보내는 것과 같으므로 사용하지 마세요.**
2. GitHub 저장소 → **Settings** → 왼쪽 **Secrets and variables → Actions** → **New repository secret** 로 아래 4개를 하나씩 등록합니다.

   | Secret 이름 | 값 |
   | --- | --- |
   | `ANDROID_KEYSTORE_BASE64` | 1에서 만든 키스토어 base64 문자열 (줄바꿈 없이 전체) |
   | `KEYSTORE_PASS` | 키스토어 비밀번호 |
   | `KEY_ALIAS` | 키 별칭 (Key alias) |
   | `KEY_PASS` | 키 비밀번호 |

3. 4개가 모두 등록되면 다음 빌드부터 자동으로 서명됩니다. Actions 탭에서 **Run workflow** 로 다시 실행한 뒤 Artifact를 받으면 `app-release.aab` (파일 이름에 `unsigned` 없음)가 나옵니다.
   - 로그의 "Keystore secrets found -> SIGNED release AAB will be built." 메시지로 서명 여부를 확인할 수 있습니다.
   - 4개 중 하나라도 없으면 비서명 `app-release-unsigned.aab` 가 생성됩니다.
   - 등록한 시크릿 값은 다시 볼 수 없고 로그에도 마스킹(`***`)되어 표시됩니다. 변경하려면 같은 이름으로 **Update** 하면 됩니다.

> ⚠️ Play App Signing을 쓰는 경우 Play Console **앱 → 앱 무결성 → 앱 서명** 에서 Google의 앱 서명 키 인증서와 업로드 키 인증서를 확인할 수 있습니다. 처음 출시하는 앱이면 업로드 키(이 키스토어)로 서명한 AAB를 올리면 됩니다.

---

## 8. ④ Google Play Console 등록 · 인앱 상품 · 정산 체크리스트

### 8-1. 개발자 계정 가입 ($25)

1. <https://play.google.com/console> → Google 계정 로그인 → **개발자 계정 만들기**
2. **$25 (1회성)** 결제 → 개발자 이름·주소·연락처 입력 → **신원 확인**(신분증/여권 등 업로드, 개인 개발자 필수)
3. 개발자 계정 승인까지 보통 1~3일 소요될 수 있습니다.

### 8-2. 앱 만들기

1. Play Console → **앱 만들기**
   - 앱 이름: `알 도둑: 레어 펫 타이쿤`
   - 기본 언어: **한국어**
   - 앱 또는 게임: **게임**
   - 무료/유료: **무료**
2. **앱 설정 → 추가 정보**:
   - **광고 포함**: **예, 광고가 포함되어 있습니다** (AdMob 전면광고)
   - **앱 액세스 권한**: 모든 기능에 제한 없이 사용 가능
   - **콘텐츠 등급 설문(IARC)**: 게임 → 설문 완료 → 등급 결과 이메일 수신
   - **타깃 사용자층**: 청소년 이상(성인 포함). **아동(만 13세 미만) 대상으로 설정하지 마세요.** (광고·인앱결제 포함)
   - **데이터 안전(Data safety)**: 수집 항목 예시 — 기기 ID/광고 ID(AdMob), 구매 내역(인앱결제), 앱 내 활동(거래소 판매자명·매물), 충돌 로그. 전송 암호화(HTTPS) 예, 삭제 요청 가능 등 실제 처리에 맞게 작성. 거래소 서버에 `X-User`(기기 식별자)·매물·판매자명이 저장됩니다.
   - **개인정보처리방침 URL**: 필수. 앱의 게임 데이터·광고 ID·거래소 데이터 처리 내용을 적은 정책 페이지를 GitHub Pages/Notion 등에 게시하고 URL을 입력합니다.
3. **확률형 아이템**: 알 등급·초희귀 전설 확률이 게임 도감에 안내되어 있으니, 스토어 설명과 게임 내에 확률표를 유지/고지합니다.

### 8-3. 결제 프로필 · 정산 계좌(본인 명의 한국 은행 계좌)

1. Play Console → **설정 → 지급 설정(Payments profile)** → **판매자 계정 만들기**
2. **세금 정보**: 개인 개발자는 미국 세금 정보 입력(세금 양식)을 완료합니다. (한국은 조약에 따라 일부 원천징수 가능성 — 콘솔 안내 확인)
3. **은행 계좌 등록**: **본인 명의**의 한국 은행 계좌(예: **신한은행**) — 은행명, 계좌번호, 예금주(본인 영문/한글), SWIFT 코드를 입력합니다. 본인 명의가 아니면 정산이 거부됩니다.
4. 지급 시점: Google Play 수익은 앱 수익이 확정된 뒤 **월 1회(전월 수익을 약 15일경)** 등록 계좌로 지급됩니다. 지급 기준·보류 기간은 콘솔의 지급 내역에서 확인합니다.
5. **수수료**: Play 서비스 수수료는 기본 30%, 연 $1M 매출까지 **15% 프로그램**이 적용됩니다. (결제 프로필에서 수수료 프로그램 등록 여부 확인)

### 8-4. 인앱 상품 `remove_ads_1500` 등록 (₩1,500)

결제 프로필이 만들어져 있어야 합니다.

1. Play Console → 앱 선택 → **수익 창출(Monetize with Play) → 제품 → 일회성 상품(One-time products) → 제품 만들기**
2. 입력
   - **제품 ID**: `remove_ads_1500` (**정확히 이 문자열**, 등록 후 변경 불가)
   - **이름**: `광고 제거 패스` (최대 55자)
   - **설명**: `5분마다 나오는 15초 전면 광고를 영구적으로 제거합니다. 한 번 구매하면 평생 적용됩니다.` (최대 200자)
   - **가격**: ₩1,500 (한국 기준. 다른 국가 가격은 자동 환산 — 필요하면 국가별 가격 조정)
3. **저장 → 활성화(Activate)**. 비소모성(1회 구매 영구 보유) 상품이므로 consume(소비) 하지 않습니다. (앱 코드가 `NON_CONSUMABLE` 로 등록하고 결제 승인 시 `finish()` 로 acknowledge 합니다.)

### 8-5. 빌드 업로드 · 테스트 트랙 · 프로덕션

1. Play Console → **테스트 → 내부 테스트(Internal testing)** → **새 버전 만들기** → 서명된 `app-release.aab` 업로드
2. 테스터 목록에 본인/테스터 Google 계정 이메일 추가 → 테스트 링크로 설치
3. **라이선스 테스트 계정** 등록(8-6) → 구매·복원 테스트
4. **비공개(클로즈드) 테스트**: 신규 개인 개발자 계정은 프로덕션 출시 전 **클로즈드 테스트 12명 이상 · 14일 연속 참여** 요건이 있습니다. (정책은 변경될 수 있으니 콘솔의 "프로덕션 권한 신청" 안내를 확인하세요.)
5. **프로덕션 → 새 버전 만들기** → AAB 업로드 → 출시 노트 작성 → **출시 검토 제출**
6. 출시 후: **앱 → 앱 설정 → 고급 설정**에서 AdMob 앱 연결(게시 후 AdMob 콘솔 → 앱 → 설정 → 앱 연결), `app-ads.txt` 게시 확인, Android vitals(충돌/ANR) 확인.

### 8-6. 테스트 · 출시 전 최종 체크리스트

- [ ] `RELEASE_CONFIG.ADMOB_INTERSTITIAL_ID` 를 **본인 전면광고 단위 ID**로 교체
- [ ] `strings.xml` `admob_app_id` / `AndroidManifest.xml` 메타데이터를 **본인 AdMob 앱 ID**로 교체
- [ ] `RELEASE_CONFIG.API_BASE` 에 배포한 **HTTPS** 거래소 주소 입력, `/api/health` 확인
- [ ] `RELEASE_CONFIG.AD_INTERVAL_SEC` = 300 (테스트용으로 낮췄다면 반드시 복구)
- [ ] 전면광고: 300초 누적 후에만, 안전 시점에 뜸 / 모달·약탈 중 안 뜸 / 닫힌 후 게임 정상 진행
- [ ] 광고 제거 패스 보유 시: 광고 요청/노출 0회, 배지 `✅ 광고 제거 패스 적용 중`, 구매 버튼 `✅ 광고 제거 완료`
- [ ] 인앱결제: `remove_ads_1500` 구매 → 즉시 광고 중단 / 앱 재설치 후 [구매 복원] → 복원 / 결제 취소 시 적절한 안내
- [ ] Play Console: 광고 포함 = 예, 데이터 안전, 콘텐츠 등급, 타깃 연령(아동 아님), 개인정보처리방침 URL
- [ ] AdMob: 결제 정보·PIN 인증, 은행 계좌 등록, app-ads.txt 게시
- [ ] Play: 결제 프로필·세금 정보·본인 명의 한국 은행 계좌(신한은행 등) 등록, `remove_ads_1500` 활성화
- [ ] 키스토어(.jks)·비밀번호 2곳 이상 백업 (zip/저장소에 포함하지 않음)
- [ ] GitHub Actions로 빌드한 경우: Artifact `steal-an-egg-android-builds` 안에 서명된 `app-release.aab`(파일명에 `unsigned` 없음)가 들어 있는지 확인
- [ ] 테스트 트랙(내부 → 클로즈드 → 프로덕션) 요건 확인 후 출시 제출

---

## 9. 문제 해결 (Troubleshooting)

| 증상 | 원인/해결 |
| --- | --- |
| `npx cap sync android` 에서 `cordova-plugin-purchase` 가 안 보임 | `npm install` 을 먼저 실행했는지, `package.json` 의 `dependencies` 에 `cordova-plugin-purchase` 가 있는지 확인. `npx cap ls android` 로 플러그인 목록 확인. 그래도 안 되면 `node_modules` 삭제 후 `npm install` → `npx cap sync android`. |
| 앱에서 `CdvPurchase` 가 `undefined` | 반드시 **Android 앱(네이티브 빌드)** 에서 실행해야 합니다. 브라우저 미리보기에는 Cordova 플러그인이 없습니다. `www/cordova_plugins.js` 와 `www/plugins/cordova-plugin-purchase/www/store.js` 가 sync 후 생성됐는지 확인하고, 생성 후 Android Studio에서 **Rebuild → Run**. |
| 전면광고가 안 나옴 | ① AdMob 앱 ID(`strings.xml`/Manifest) 누락·오타 ② `ADMOB_INTERSTITIAL_ID` 오타 ③ 동의(UMP)에서 `canRequestAds=false` ④ 준비된 광고가 만료(약 1시간) ⑤ 실제 ID로 바꾼 뒤 테스트 기기 미등록(실제 광고는 테스트 기기에서만 안전하게 확인 가능). Logcat `Ads` 태그와 `[AdMob]` 콘솔 로그를 확인하세요. 광고 로딩 실패는 게임을 막지 않으며 다음 안전 시점에 재시도합니다. |
| 결제 버튼을 눌러도 "상품 정보를 아직 불러오지 못했어요" | Play Console에서 `remove_ads_1500` 이 **활성화** 상태이고, 빌드가 **내부 테스트 트랙**에 업로드되어 있으며, 기기의 Google 계정이 **라이선스 테스터**로 등록되어 있고, `applicationId` 가 `com.seungju.stealanegg` 인지 확인. 상품 반영에 몇 시간이 걸릴 수 있습니다. |
| 결제 후에도 광고가 나옴 | `approved` 이벤트에서 광고 제거가 적용됩니다. Play 결제가 **보류(pending)** 상태면 승인 후 자동 적용됩니다. 앱을 다시 켜면 `store.initialize()` 가 보유 상태를 다시 확인합니다. 테스트는 라이선스 테스트 계정의 테스트 결제로 진행하세요. |
| 거래소에 "지금은 보기 전용 화면이에요" 가 뜸 | `RELEASE_CONFIG.API_BASE` 가 비어 있거나 서버 주소가 틀린 경우입니다. HTTPS 주소 입력 후 `npx cap sync android` → 재빌드. 서버 `/api/health` 가 `ok:true` 인지 확인하고, Render 무료 인스턴스라면 첫 요청이 잠들어 30~60초 걸릴 수 있습니다(잠시 후 새로고침). |
| 거래소에서 CORS 오류 | 서버는 기본 `Access-Control-Allow-Origin: *` 로 동작합니다. `CORS_ORIGINS` 를 제한했다면 `https://localhost` 등 앱 오리진이 포함되도록 `*` 또는 허용 목록을 조정하세요. |
| Android Studio 빌드 오류(Java/Gradle) | JDK **21**, Android SDK **36**, 최신 Android Studio(AGP 8.13 지원)인지 확인. `File → Invalidate Caches / Restart` 후 `./gradlew clean` → 다시 빌드. |
| 서명 키를 잃어버림 | 업로드 키를 잃으면 새 버전을 올릴 수 없습니다. Play App Signing의 키 업그레이드 절차를 콘솔 도움말에서 확인하세요. 예방이 최선입니다(백업). |
| GitHub Actions 빌드가 실패 | Actions 탭 → 실패한 실행 → **Build APK & AAB** 잡의 빨간 단계 로그를 확인하세요. ① `package.json` 이 저장소 루트에 없는 경우 → 7-2처럼 폴더 구조를 유지해 다시 업로드 ② 첫 실행이 오래 걸려 실패 → **Run workflow** 로 다시 실행 ③ 서명 관련 오류 → 7-4의 Secrets 4개 이름(`ANDROID_KEYSTORE_BASE64`, `KEYSTORE_PASS`, `KEY_ALIAS`, `KEY_PASS`)과 base64 값 확인 |

---

## 10. 참고

- 기존 미니앱(`mini-apps/steal-an-egg/index.html`, `app.py`)은 수정하지 않았습니다. 이 패키지의 `www/index.html` 과 `server/app.py` 를 별도로 사용합니다.
- `www/index.html` 은 외부 폰트·이미지 없이 인라인 SVG/CSS/JS 로만 동작하므로 오프라인에서도 게임 플레이가 가능합니다. (거래소만 네트워크 필요)
- 광고·결제 정책과 수수료·정산 기준(AdMob $10 인증/$100 지급 기준, Play $25 등록비/수수료/클로즈드 테스트 요건)은 2026-12-18 기준 공개 자료를 바탕으로 작성했습니다. **출시 시점에 각 콘솔의 최신 안내를 다시 확인하세요.**
